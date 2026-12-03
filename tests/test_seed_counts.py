"""AC-1：各类数据数量与要求一致，且岗位全覆盖。"""

from __future__ import annotations

from app.config import UAT_TEST_ONLY_PASSWORD as PASSWORD

from sqlalchemy import func, select

from app import digest
from app.generator import generate
from app.models import MemberCompany, StaffAccount
from app.roles import POSITIONS

EXPECTED = {
    "uat_club": 2,
    "uat_staff_account": 12,
    "uat_member_company": 80,
    "uat_contact": 200,
    "uat_lead": 60,
    "uat_opportunity": 30,
    "uat_event": 10,
    "uat_supply_demand": 50,
    "uat_lease": 40,
}

ORG_ID = "org-uat-memberspace"


def test_each_table_row_count_matches_requirement(run_once):
    with run_once() as session:
        generate(session, 20260101, ORG_ID, PASSWORD)
        counts, _digests, _dataset = digest.collect(session)
    for table, expected in EXPECTED.items():
        assert counts[table] == expected, "表 %s 行数应为 %d，实际 %d" % (table, expected, counts[table])


def test_all_positions_are_covered_by_staff_accounts(run_once):
    with run_once() as session:
        generate(session, 20260101, ORG_ID, PASSWORD)
        rows = session.execute(select(StaffAccount.position_code)).scalars().all()
    assert set(rows) == {position.code for position in POSITIONS}


def test_each_position_has_at_least_one_account(run_once):
    with run_once() as session:
        generate(session, 20260101, ORG_ID, PASSWORD)
        counts = dict(
            session.execute(select(StaffAccount.position_code, func.count()).group_by(StaffAccount.position_code)).all()
        )
    for position in POSITIONS:
        assert counts.get(position.code, 0) >= 1, "岗位 %s 没有账号" % position.code


def test_member_companies_cover_all_lifecycle_stages(run_once):
    with run_once() as session:
        generate(session, 20260101, ORG_ID, PASSWORD)
        counts = dict(
            session.execute(
                select(MemberCompany.lifecycle_stage, func.count()).group_by(MemberCompany.lifecycle_stage)
            ).all()
        )
    assert set(counts) == {"prospect", "signed", "growing", "at_risk", "churned"}
    assert all(value > 0 for value in counts.values())


def test_member_companies_have_spread_health_scores(run_once):
    with run_once() as session:
        generate(session, 20260101, ORG_ID, PASSWORD)
        bands = dict(
            session.execute(select(MemberCompany.health_band, func.count()).group_by(MemberCompany.health_band)).all()
        )
        scores = session.execute(select(MemberCompany.health_score)).scalars().all()
    assert len(bands) >= 3, "健康分档位应覆盖 3 档以上，实际 %s" % bands
    assert min(scores) < 50 < max(scores)


def test_every_record_carries_audit_fields(run_once):
    from app.models import Club, Lease

    with run_once() as session:
        generate(session, 20260101, ORG_ID, PASSWORD)
        for model in (Club, StaffAccount, MemberCompany, Lease):
            row = session.query(model).first()
            assert row.org_id == ORG_ID
            assert row.site_id
            assert row.created_at is not None
            assert row.created_by
            assert row.updated_at is not None
            assert row.deleted_at is None
