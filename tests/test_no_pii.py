"""AC-3：生成的数据中没有真实个人信息。"""

from __future__ import annotations

from app.config import UAT_TEST_ONLY_PASSWORD as PASSWORD

import re

from sqlalchemy import select

from app import naming, scan
from app.generator import generate
from app.models import Contact, Lead, MemberCompany, StaffAccount

ID_CARD_PATTERN = re.compile(r"^\d{17}[\dXx]$")

ORG_ID = "org-uat-memberspace"


def test_pii_scan_reports_zero_findings(run_once):
    with run_once() as session:
        generate(session, 20260101, ORG_ID, PASSWORD)
        findings = scan.scan_session(session)
    assert findings == [], "个人信息扫描命中: %s" % scan.format_findings(findings)


def test_all_phone_numbers_use_test_prefix(run_once):
    with run_once() as session:
        generate(session, 20260101, ORG_ID, PASSWORD)
        numbers: list[str] = []
        for model in (StaffAccount, Contact, Lead):
            numbers.extend(session.execute(select(model.mobile)).scalars().all())
    assert numbers
    for number in numbers:
        assert number.startswith("TEST-"), "测试号必须以 TEST- 前缀标注，避免落入任何真实号段"
        assert naming.is_synthetic_phone(number), "测试号应为 TEST- 前缀 + 8 位流水"
        assert not number[1:].isdigit(), "TEST- 前缀后不应是纯数字手机号形态"


def test_all_emails_use_reserved_domain(run_once):
    with run_once() as session:
        generate(session, 20260101, ORG_ID, PASSWORD)
        emails: list[str] = []
        for model in (StaffAccount, Contact):
            emails.extend(session.execute(select(model.email)).scalars().all())
    assert emails
    for email in emails:
        assert email.endswith("@uat.example.invalid")


def test_no_id_card_like_string_in_any_text_column(run_once):
    with run_once() as session:
        generate(session, 20260101, ORG_ID, PASSWORD)
        models = [
            scan.Club,
            scan.StaffAccount,
            scan.MemberCompany,
            scan.Contact,
            scan.Lead,
            scan.Opportunity,
            scan.EventActivity,
            scan.SupplyDemand,
            scan.Lease,
        ]
        for model in models:
            for row in session.query(model).all():
                for column in model.__table__.columns.keys():
                    value = getattr(row, column)
                    if isinstance(value, str):
                        assert not ID_CARD_PATTERN.match(value)


def test_generated_names_carry_synthetic_markers(run_once):
    with run_once() as session:
        generate(session, 20260101, ORG_ID, PASSWORD)
        staff_names = session.execute(select(StaffAccount.display_name)).scalars().all()
        company_names = session.execute(select(MemberCompany.name)).scalars().all()
    assert all(name.startswith(naming.PERSON_NAME_MARKER) for name in staff_names)
    assert all("虚构" in name for name in company_names)


def test_credit_codes_use_uat_prefix(run_once):
    with run_once() as session:
        generate(session, 20260101, ORG_ID, PASSWORD)
        codes = session.execute(select(MemberCompany.credit_code)).scalars().all()
    assert codes
    assert all(code.startswith("UAT") for code in codes)
    assert len(set(codes)) == len(codes)
