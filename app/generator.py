"""确定性数据集生成器。

生成口径（与订单一致）：
会所 2、员工账号 12（覆盖全部岗位）、会员企业 80、联系人 200、线索 60、
招商商机 30、活动 10、供需条目 50、租约 40。

确定性保证：
1. 全部随机取值来自 random.Random(hash(seed, 用途))，不依赖调用顺序；
2. 主键来自 uuid5(seed, 业务键)；
3. 时间字段来自固定基准时刻加确定性偏移，不用 now()；
4. 密码盐来自 hash(seed, 用户名)，PBKDF2 结果稳定。
因此同一种子两次生成，逐表行数与摘要哈希完全一致。
"""

from __future__ import annotations

import hashlib
import hmac
from dataclasses import dataclass, field
from datetime import datetime, timedelta

from sqlalchemy.orm import Session

from app import naming
from app.models import (
    Club,
    Contact,
    EventActivity,
    Lead,
    Lease,
    MemberCompany,
    Opportunity,
    StaffAccount,
    SupplyDemand,
    stable_uuid,
)
from app.roles import POSITIONS

# 生成口径常量
COUNT_CLUBS = 2
COUNT_COMPANIES = 80
COUNT_CONTACTS = 200
COUNT_LEADS = 60
COUNT_OPPORTUNITIES = 30
COUNT_EVENTS = 10
COUNT_SUPPLY_DEMAND = 50
COUNT_LEASES = 40

# 生命周期分布（合计 80）
LIFECYCLE_PLAN: tuple[tuple[str, int], ...] = (
    ("prospect", 16),
    ("signed", 24),
    ("growing", 20),
    ("at_risk", 12),
    ("churned", 8),
)

# 商机阶段分布（合计 30）
STAGE_PLAN: tuple[tuple[str, int], ...] = (
    ("初步接触", 6),
    ("需求确认", 6),
    ("方案报价", 5),
    ("商务谈判", 5),
    ("已签约", 4),
    ("已输单", 4),
)

BASE_TIME = datetime(2026, 1, 5, 9, 0, 0)
PBKDF2_ITERATIONS = 60_000


@dataclass
class SeedOutcome:
    """一次生成的产出摘要。"""

    seed: int
    counts: dict[str, int] = field(default_factory=dict)
    table_digests: dict[str, str] = field(default_factory=dict)
    dataset_digest: str = ""
    staff_by_position: dict[str, list[str]] = field(default_factory=dict)
    password_from_env: bool = False
    account_listing: str = ""


def hash_password(password: str, salt: str) -> str:
    """PBKDF2-HMAC-SHA256 密码散列，格式 pbkdf2_sha256$迭代次数$盐$散列值。"""

    digest = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), salt.encode("utf-8"), PBKDF2_ITERATIONS
    )
    return "pbkdf2_sha256$%d$%s$%s" % (PBKDF2_ITERATIONS, salt, digest.hex())


def _salt_for(seed: int, key: str) -> str:
    return hashlib.sha256(f"{seed}:salt:{key}".encode("utf-8")).hexdigest()[:16]


def _offset(index: int, minutes: int = 37) -> datetime:
    return BASE_TIME + timedelta(minutes=index * minutes)


def _audit_fields(seed: int, key: str, org_id: str, site_id: str, created_by: str, index: int):
    """组装公共审计字段。"""

    stamp = _offset(index)
    return {
        "id": stable_uuid(seed, key),
        "org_id": org_id,
        "site_id": site_id,
        "created_at": stamp,
        "created_by": created_by,
        "updated_at": stamp,
        "deleted_at": None,
    }


def generate(session: Session, seed: int, org_id: str, password: str) -> SeedOutcome:
    """生成全部数据并写入当前事务。"""

    outcome = SeedOutcome(seed=seed)

    # ---------- 会所 2 ----------
    club_rng = naming.rng_for(seed, "club")
    clubs: list[Club] = []
    for idx in range(COUNT_CLUBS):
        code = "UAT-CLUB-%03d" % (idx + 1)
        club = Club(
            **_audit_fields(seed, "club:" + code, org_id, "site-%03d" % (idx + 1), "uat-seed", idx),
            code=code,
            name="虚构会所%s%s" % (chr(ord("甲") + idx), naming.COMPANY_NAME_MARKER),
            city="虚构市",
            address="虚构市示范路 %d 号（虚构地址）" % (100 + idx),
            building_area_sqm=club_rng.randint(1200, 8600),
            meeting_room_count=club_rng.randint(3, 12),
            monthly_rent_cents=club_rng.randrange(180_00, 520_00) * 100,
            status="运营中",
        )
        clubs.append(club)
        session.add(club)
    session.flush()
    site_ids = [c.site_id for c in clubs]

    # ---------- 员工账号 12（覆盖全部岗位）----------
    staff_rng = naming.rng_for(seed, "staff")
    staff: list[StaffAccount] = []
    staff_by_position: dict[str, list[str]] = {p.code: [] for p in POSITIONS}
    serial = 0
    for position in POSITIONS:
        for slot in range(position.account_count):
            serial += 1
            username = "uat_%s_%d" % (position.code, slot + 1)
            display = "%s%s" % (naming.PERSON_NAME_MARKER, position.name + chr(ord("甲") + slot))
            account = StaffAccount(
                **_audit_fields(seed, "staff:" + username, org_id, site_ids[serial % len(site_ids)], "uat-seed", serial),
                username=username,
                display_name=display,
                position_code=position.code,
                position_name=position.name,
                email=naming.email_for(username),
                mobile=naming.phone_for_serial(serial),
                password_hash=hash_password(password, _salt_for(seed, username)),
                status="在职",
                is_superuser=(position.code == "platform_admin" and slot == 0),
                last_login_at=_offset(serial, 61),
            )
            staff.append(account)
            staff_by_position[position.code].append(username)
            session.add(account)
    session.flush()
    staff_lists: dict[str, list[StaffAccount]] = {}
    for account in staff:
        staff_lists.setdefault(account.position_code, []).append(account)
    service_staff = staff_lists["member_service"]
    bd_staff = staff_lists["bd_specialist"]
    operation_staff = staff_lists["operation"][0]
    front_desk_staff = staff_lists["front_desk"][0]
    finance_staff = staff_lists["finance"][0]

    # ---------- 会员企业 80 ----------
    company_rng = naming.rng_for(seed, "company")
    lifecycle_sequence: list[str] = []
    for stage, count in LIFECYCLE_PLAN:
        lifecycle_sequence.extend([stage] * count)
    companies: list[MemberCompany] = []
    for idx in range(COUNT_COMPANIES):
        code = "UAT-MC-%03d" % (idx + 1)
        stage = lifecycle_sequence[idx]
        health = company_rng.randrange(32, 99)
        owner = service_staff[idx % len(service_staff)]
        joined = BASE_TIME - timedelta(days=company_rng.randint(20, 900))
        churned = joined + timedelta(days=company_rng.randint(30, 400)) if stage == "churned" else None
        company = MemberCompany(
            **_audit_fields(seed, "company:" + code, org_id, site_ids[idx % len(site_ids)], owner.username, idx),
            code=code,
            name=naming.company_name(company_rng),
            industry=company_rng.choice(naming.INDUSTRY_TERMS),
            scale=company_rng.choice(("微型", "小型", "中型", "大型")),
            credit_code=naming.credit_code_for(idx + 1),
            lifecycle_stage=stage,
            health_score=health,
            health_band=naming.health_band(health),
            annual_fee_cents=company_rng.randrange(60_00, 360_00) * 100,
            owner_staff_id=owner.id,
            joined_at=joined,
            churned_at=churned,
        )
        companies.append(company)
        session.add(company)
    session.flush()

    # ---------- 联系人 200（每家企业至少 2 人）----------
    contact_rng = naming.rng_for(seed, "contact")
    contacts: list[Contact] = []
    contact_serial = 100
    for idx in range(COUNT_CONTACTS):
        company = companies[idx % COUNT_COMPANIES]
        same_company_index = idx // COUNT_COMPANIES
        role = naming.DECISION_ROLES[min(same_company_index, len(naming.DECISION_ROLES) - 1)]
        contact_serial += 1
        contact = Contact(
            **_audit_fields(seed, "contact:%03d" % (idx + 1), org_id, company.site_id, company.created_by, idx),
            company_id=company.id,
            name=naming.person_name(contact_rng),
            job_title=contact_rng.choice(naming.JOB_TITLES),
            decision_role=role,
            mobile=naming.phone_for_serial(contact_serial),
            email=naming.email_for("contact_%03d" % (idx + 1)),
            is_primary=(same_company_index == 0),
        )
        contacts.append(contact)
        session.add(contact)
    session.flush()

    # ---------- 线索 60 ----------
    lead_rng = naming.rng_for(seed, "lead")
    leads: list[Lead] = []
    for idx in range(COUNT_LEADS):
        code = "UAT-LD-%03d" % (idx + 1)
        owner = bd_staff[idx % len(bd_staff)]
        status = naming.LEAD_STATUSES[min(idx % len(naming.LEAD_STATUSES), len(naming.LEAD_STATUSES) - 1)]
        lead = Lead(
            **_audit_fields(seed, "lead:" + code, org_id, site_ids[idx % len(site_ids)], owner.username, idx),
            code=code,
            name="虚构线索%s" % (chr(ord("甲") + idx % 26) + str(idx % 10)),
            company_name=naming.company_name(lead_rng),
            source=lead_rng.choice(naming.LEAD_SOURCES),
            intent=lead_rng.choice(naming.LEAD_INTENTS),
            status=status,
            mobile=naming.phone_for_serial(400 + idx),
            owner_staff_id=owner.id,
            score=lead_rng.randrange(5, 100),
            expected_amount_cents=lead_rng.randrange(50_00, 800_00) * 100,
        )
        if status == "已关闭":
            lead.deleted_at = _offset(idx, 43)
        leads.append(lead)
        session.add(lead)
    session.flush()

    # ---------- 招商商机 30 ----------
    opp_rng = naming.rng_for(seed, "opportunity")
    stage_sequence: list[str] = []
    for stage, count in STAGE_PLAN:
        stage_sequence.extend([stage] * count)
    opportunities: list[Opportunity] = []
    for idx in range(COUNT_OPPORTUNITIES):
        code = "UAT-OP-%03d" % (idx + 1)
        owner = bd_staff[idx % len(bd_staff)]
        stage = stage_sequence[idx]
        probability = {"初步接触": 10, "需求确认": 25, "方案报价": 45, "商务谈判": 65, "已签约": 100, "已输单": 0}[stage]
        linked_lead = leads[idx] if idx < len(leads) else None
        opportunity = Opportunity(
            **_audit_fields(seed, "opportunity:" + code, org_id, site_ids[idx % len(site_ids)], owner.username, idx),
            code=code,
            name="虚构商机%s%s" % (naming.OPPORTUNITY_THEMES[idx % len(naming.OPPORTUNITY_THEMES)], idx + 1),
            stage=stage,
            theme=naming.OPPORTUNITY_THEMES[idx % len(naming.OPPORTUNITY_THEMES)],
            company_name=linked_lead.company_name if linked_lead else naming.company_name(opp_rng),
            amount_cents=opp_rng.randrange(100_00, 2000_00) * 100,
            owner_staff_id=owner.id,
            lead_id=linked_lead.id if linked_lead else None,
            expected_close_at=_offset(idx, 131),
            probability=probability,
        )
        opportunities.append(opportunity)
        session.add(opportunity)
    session.flush()

    # ---------- 活动 10 ----------
    event_rng = naming.rng_for(seed, "event")
    for idx in range(COUNT_EVENTS):
        code = "UAT-EV-%03d" % (idx + 1)
        status = naming.EVENT_STATUSES[min(idx % len(naming.EVENT_STATUSES), len(naming.EVENT_STATUSES) - 1)]
        owner = operation_staff
        start = _offset(idx, 143) + timedelta(days=7)
        capacity = event_rng.randint(20, 120)
        event = EventActivity(
            **_audit_fields(seed, "event:" + code, org_id, site_ids[idx % len(site_ids)], owner.username, idx),
            code=code,
            title="虚构活动%s%02d" % (naming.EVENT_TYPES[idx % len(naming.EVENT_TYPES)], idx + 1),
            event_type=naming.EVENT_TYPES[idx % len(naming.EVENT_TYPES)],
            status=status,
            start_at=start,
            end_at=start + timedelta(hours=3),
            capacity=capacity,
            registered_count=event_rng.randint(0, capacity),
            fee_cents=event_rng.randrange(0, 120_00) * 100,
            owner_staff_id=owner.id,
            location="%s %d 号会议室" % (clubs[idx % len(clubs)].name, event_rng.randint(1, 8)),
        )
        session.add(event)
    session.flush()

    # ---------- 供需条目 50 ----------
    sd_rng = naming.rng_for(seed, "supply_demand")
    for idx in range(COUNT_SUPPLY_DEMAND):
        code = "UAT-SD-%03d" % (idx + 1)
        kind = naming.SUPPLY_KINDS[idx % len(naming.SUPPLY_KINDS)]
        publisher = companies[(idx * 7) % COUNT_COMPANIES]
        entry = SupplyDemand(
            **_audit_fields(seed, "supply_demand:" + code, org_id, publisher.site_id, operation_staff.username, idx),
            code=code,
            title="虚构%s%s%02d" % (naming.SUPPLY_CATEGORIES[idx % len(naming.SUPPLY_CATEGORIES)], "供应" if kind == "supply" else "需求", idx + 1),
            kind=kind,
            category=naming.SUPPLY_CATEGORIES[idx % len(naming.SUPPLY_CATEGORIES)],
            quantity=sd_rng.randint(1, 50),
            unit=sd_rng.choice(naming.SUPPLY_UNITS),
            price_cents=sd_rng.randrange(10_00, 600_00) * 100,
            status=naming.SUPPLY_STATUSES[idx % len(naming.SUPPLY_STATUSES)],
            publisher_company_id=publisher.id,
            published_by_staff_id=operation_staff.id,
        )
        session.add(entry)
    session.flush()

    # ---------- 租约 40 ----------
    lease_rng = naming.rng_for(seed, "lease")
    for idx in range(COUNT_LEASES):
        code = "UAT-LS-%03d" % (idx + 1)
        company = companies[(idx * 3) % COUNT_COMPANIES]
        start = BASE_TIME - timedelta(days=lease_rng.randint(30, 700))
        end = start + timedelta(days=lease_rng.choice((180, 365, 730)))
        status = naming.LEASE_STATUSES[idx % len(naming.LEASE_STATUSES)]
        lease = Lease(
            **_audit_fields(seed, "lease:" + code, org_id, company.site_id, finance_staff.username, idx),
            code=code,
            company_id=company.id,
            room_code="%s-%02d" % (clubs[idx % len(clubs)].code, lease_rng.randint(1, 20)),
            start_at=start,
            end_at=end,
            monthly_rent_cents=lease_rng.randrange(50_00, 400_00) * 100,
            deposit_cents=lease_rng.randrange(50_00, 200_00) * 100,
            status=status,
            signed_staff_id=front_desk_staff.id,
        )
        session.add(lease)
    session.flush()

    outcome.staff_by_position = staff_by_position
    outcome.counts = {
        "clubs": len(clubs),
        "staff_accounts": len(staff),
        "member_companies": len(companies),
        "contacts": len(contacts),
        "leads": len(leads),
        "opportunities": len(opportunities),
        "events": COUNT_EVENTS,
        "supply_demand": COUNT_SUPPLY_DEMAND,
        "leases": COUNT_LEASES,
    }
    return outcome
