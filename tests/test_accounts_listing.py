"""各岗位测试账号清单输出。"""

from __future__ import annotations

from app.config import UAT_TEST_ONLY_PASSWORD as PASSWORD

from app.accounts import render_account_listing
from app.generator import generate
from app.roles import POSITIONS

ORG_ID = "org-uat-memberspace"


def _account_rows(listing: str) -> list[str]:
    """取账号明细表的行（第二张表之前、且第 3 列是登录名的行）。"""

    rows: list[str] = []
    for line in listing.splitlines():
        if not line.startswith("| ") or line.startswith("| ---"):
            continue
        cells = [cell.strip() for cell in line.strip("|").split("|")]
        if len(cells) == 9 and cells[2].startswith("uat_"):
            rows.append(line)
    return rows


def test_listing_contains_every_position_and_account(run_once):
    with run_once() as session:
        generate(session, 20260101, ORG_ID, PASSWORD)
        listing = render_account_listing(session, 20260101, password_from_env=True)
    for position in POSITIONS:
        assert position.name in listing
        assert position.code in listing
    rows = _account_rows(listing)
    assert len(rows) == sum(p.account_count for p in POSITIONS)
    assert len(rows) == 12


def test_listing_covers_every_position_with_at_least_one_account(run_once):
    with run_once() as session:
        generate(session, 20260101, ORG_ID, PASSWORD)
        listing = render_account_listing(session, 20260101, password_from_env=True)
    rows = _account_rows(listing)
    covered = {row.strip("|").split("|")[2].strip() for row in rows}
    for position in POSITIONS:
        assert any(name.startswith("uat_%s_" % position.code) for name in covered), "岗位 %s 未出现在清单" % position.code


def test_listing_does_not_print_plaintext_password(run_once):
    with run_once() as session:
        generate(session, 20260101, ORG_ID, PASSWORD)
        listing = render_account_listing(session, 20260101, password_from_env=False)
    assert PASSWORD not in listing
    assert "UAT_SEED_PASSWORD" in listing


def test_listing_marks_phone_numbers_as_synthetic(run_once):
    with run_once() as session:
        generate(session, 20260101, ORG_ID, PASSWORD)
        listing = render_account_listing(session, 20260101, password_from_env=True)
    assert "TEST-00000001" in listing
    assert "合成测试号" in listing
