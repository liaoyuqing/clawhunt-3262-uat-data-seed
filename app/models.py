"""业务表模型。

统一约定（与平台其他工单一致）：
- id 为 UUID 字符串主键；
- 每张业务表含 org_id、site_id、created_at、created_by、updated_at、deleted_at（软删除）；
- 金额一律以「分」存整数（*_cents）；
- 不写任何真实个人信息，人员与企业取值均来自 app.naming 的虚构语料池。
"""

from __future__ import annotations

import uuid
from datetime import datetime, timezone

from sqlalchemy import (
    Boolean,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

# UUID v5 命名空间：固定值，保证相同种子生成相同主键。
NAMESPACE = uuid.UUID("6f5c1d1e-9a2b-4c3d-8e4f-1a2b3c4d5e6f")


def utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def stable_uuid(seed: int, key: str) -> str:
    """按种子与业务键派生稳定 UUID，保证两次生成主键一致。"""

    return str(uuid.uuid5(NAMESPACE, f"{seed}:{key}"))


class Base(DeclarativeBase):
    """所有表的公共基类。"""


class AuditMixin:
    """公共审计字段。"""

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    org_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    site_id: Mapped[str] = mapped_column(String(36), nullable=False, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=utcnow)
    created_by: Mapped[str] = mapped_column(String(64), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=utcnow)
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)


class Club(AuditMixin, Base):
    """会所（场地）。"""

    __tablename__ = "uat_club"

    code: Mapped[str] = mapped_column(String(32), nullable=False, unique=True)
    name: Mapped[str] = mapped_column(String(128), nullable=False)
    city: Mapped[str] = mapped_column(String(32), nullable=False)
    address: Mapped[str] = mapped_column(String(255), nullable=False)
    building_area_sqm: Mapped[int] = mapped_column(Integer, nullable=False)
    meeting_room_count: Mapped[int] = mapped_column(Integer, nullable=False)
    monthly_rent_cents: Mapped[int] = mapped_column(Integer, nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False)


class StaffAccount(AuditMixin, Base):
    """员工账号。"""

    __tablename__ = "uat_staff_account"

    username: Mapped[str] = mapped_column(String(64), nullable=False, unique=True)
    display_name: Mapped[str] = mapped_column(String(64), nullable=False)
    position_code: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    position_name: Mapped[str] = mapped_column(String(32), nullable=False)
    email: Mapped[str] = mapped_column(String(128), nullable=False, unique=True)
    mobile: Mapped[str] = mapped_column(String(20), nullable=False)
    password_hash: Mapped[str] = mapped_column(String(128), nullable=False)
    status: Mapped[str] = mapped_column(String(16), nullable=False)
    is_superuser: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    last_login_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)


class MemberCompany(AuditMixin, Base):
    """会员企业。"""

    __tablename__ = "uat_member_company"

    code: Mapped[str] = mapped_column(String(32), nullable=False, unique=True)
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    industry: Mapped[str] = mapped_column(String(64), nullable=False)
    scale: Mapped[str] = mapped_column(String(32), nullable=False)
    credit_code: Mapped[str] = mapped_column(String(32), nullable=False, unique=True)
    lifecycle_stage: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    health_score: Mapped[int] = mapped_column(Integer, nullable=False, index=True)
    health_band: Mapped[str] = mapped_column(String(8), nullable=False)
    annual_fee_cents: Mapped[int] = mapped_column(Integer, nullable=False)
    owner_staff_id: Mapped[str] = mapped_column(String(36), ForeignKey("uat_staff_account.id"), nullable=False)
    joined_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    churned_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)


class Contact(AuditMixin, Base):
    """联系人。"""

    __tablename__ = "uat_contact"

    company_id: Mapped[str] = mapped_column(String(36), ForeignKey("uat_member_company.id"), nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(64), nullable=False)
    job_title: Mapped[str] = mapped_column(String(64), nullable=False)
    decision_role: Mapped[str] = mapped_column(String(16), nullable=False)
    mobile: Mapped[str] = mapped_column(String(20), nullable=False)
    email: Mapped[str] = mapped_column(String(128), nullable=False)
    is_primary: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)


class Lead(AuditMixin, Base):
    """线索。"""

    __tablename__ = "uat_lead"

    code: Mapped[str] = mapped_column(String(32), nullable=False, unique=True)
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    company_name: Mapped[str] = mapped_column(String(160), nullable=False)
    source: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    intent: Mapped[str] = mapped_column(String(32), nullable=False)
    status: Mapped[str] = mapped_column(String(16), nullable=False, index=True)
    mobile: Mapped[str] = mapped_column(String(20), nullable=False)
    owner_staff_id: Mapped[str] = mapped_column(String(36), ForeignKey("uat_staff_account.id"), nullable=False)
    score: Mapped[int] = mapped_column(Integer, nullable=False)
    expected_amount_cents: Mapped[int] = mapped_column(Integer, nullable=False)


class Opportunity(AuditMixin, Base):
    """招商商机。"""

    __tablename__ = "uat_opportunity"

    code: Mapped[str] = mapped_column(String(32), nullable=False, unique=True)
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    stage: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    theme: Mapped[str] = mapped_column(String(32), nullable=False)
    company_name: Mapped[str] = mapped_column(String(160), nullable=False)
    amount_cents: Mapped[int] = mapped_column(Integer, nullable=False)
    owner_staff_id: Mapped[str] = mapped_column(String(36), ForeignKey("uat_staff_account.id"), nullable=False)
    lead_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("uat_lead.id"), nullable=True)
    expected_close_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    probability: Mapped[int] = mapped_column(Integer, nullable=False)


class EventActivity(AuditMixin, Base):
    """活动。"""

    __tablename__ = "uat_event"

    code: Mapped[str] = mapped_column(String(32), nullable=False, unique=True)
    title: Mapped[str] = mapped_column(String(160), nullable=False)
    event_type: Mapped[str] = mapped_column(String(32), nullable=False)
    status: Mapped[str] = mapped_column(String(16), nullable=False, index=True)
    start_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    end_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    capacity: Mapped[int] = mapped_column(Integer, nullable=False)
    registered_count: Mapped[int] = mapped_column(Integer, nullable=False)
    fee_cents: Mapped[int] = mapped_column(Integer, nullable=False)
    owner_staff_id: Mapped[str] = mapped_column(String(36), ForeignKey("uat_staff_account.id"), nullable=False)
    location: Mapped[str] = mapped_column(String(128), nullable=False)


class SupplyDemand(AuditMixin, Base):
    """供需条目。"""

    __tablename__ = "uat_supply_demand"

    code: Mapped[str] = mapped_column(String(32), nullable=False, unique=True)
    title: Mapped[str] = mapped_column(String(160), nullable=False)
    kind: Mapped[str] = mapped_column(String(16), nullable=False, index=True)
    category: Mapped[str] = mapped_column(String(32), nullable=False)
    quantity: Mapped[int] = mapped_column(Integer, nullable=False)
    unit: Mapped[str] = mapped_column(String(16), nullable=False)
    price_cents: Mapped[int] = mapped_column(Integer, nullable=False)
    status: Mapped[str] = mapped_column(String(16), nullable=False, index=True)
    publisher_company_id: Mapped[str] = mapped_column(String(36), ForeignKey("uat_member_company.id"), nullable=False)
    published_by_staff_id: Mapped[str] = mapped_column(String(36), ForeignKey("uat_staff_account.id"), nullable=False)


class Lease(AuditMixin, Base):
    """租约。"""

    __tablename__ = "uat_lease"

    code: Mapped[str] = mapped_column(String(32), nullable=False, unique=True)
    company_id: Mapped[str] = mapped_column(String(36), ForeignKey("uat_member_company.id"), nullable=False, index=True)
    site_id: Mapped[str] = mapped_column(String(36), nullable=False, index=True)
    room_code: Mapped[str] = mapped_column(String(32), nullable=False)
    start_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    end_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    monthly_rent_cents: Mapped[int] = mapped_column(Integer, nullable=False)
    deposit_cents: Mapped[int] = mapped_column(Integer, nullable=False)
    status: Mapped[str] = mapped_column(String(16), nullable=False, index=True)
    signed_staff_id: Mapped[str] = mapped_column(String(36), ForeignKey("uat_staff_account.id"), nullable=False)


Index("ix_uat_contact_company", Contact.company_id)
Index("ix_uat_opportunity_owner", Opportunity.owner_staff_id)
Index("ix_uat_lease_company", Lease.company_id)
