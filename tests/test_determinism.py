"""AC-2：固定随机种子下两次生成结果一致。"""

from __future__ import annotations

from app.config import UAT_TEST_ONLY_PASSWORD as PASSWORD

from sqlalchemy import select

from app import digest
from app.generator import generate
from app.models import StaffAccount

ORG_ID = "org-uat-memberspace"


def _generate_once(run_once, seed):
    with run_once() as session:
        generate(session, seed, ORG_ID, PASSWORD)
        return digest.collect(session)


def test_same_seed_produces_identical_row_counts_and_digests(run_once):
    counts_a, digests_a, dataset_a = _generate_once(run_once, 20260101)
    counts_b, digests_b, dataset_b = _generate_once(run_once, 20260101)
    assert counts_a == counts_b
    assert digests_a == digests_b
    assert dataset_a == dataset_b


def test_same_seed_produces_identical_primary_keys(run_once):
    def _ids():
        with run_once() as session:
            generate(session, 20260101, ORG_ID, PASSWORD)
            return session.execute(select(StaffAccount.id, StaffAccount.username)).all()

    assert _ids() == _ids()


def test_different_seed_produces_different_digests(run_once):
    _counts_a, digests_a, dataset_a = _generate_once(run_once, 20260101)
    _counts_b, digests_b, dataset_b = _generate_once(run_once, 20260102)
    assert dataset_a != dataset_b
    assert digests_a != digests_b


def test_account_password_hash_is_stable_across_runs(run_once):
    def _hashes():
        with run_once() as session:
            generate(session, 20260101, ORG_ID, PASSWORD)
            return dict(session.execute(select(StaffAccount.username, StaffAccount.password_hash)).all())

    assert _hashes() == _hashes()
