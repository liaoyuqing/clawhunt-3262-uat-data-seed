"""S2-CRM 接口桩对接点。"""

from __future__ import annotations

from app.config import UAT_TEST_ONLY_PASSWORD as PASSWORD

from app.config import Settings
from app.generator import generate
from app.integrations import CrmStubClient, build_client
from app.sync import sync_to_crm

ORG_ID = "org-uat-memberspace"


def test_stub_client_receives_all_generated_records(run_once):
    with run_once() as session:
        generate(session, 20260101, ORG_ID, PASSWORD)
        client = CrmStubClient()
        counter = sync_to_crm(session, client)
    assert counter["members"] == 80
    assert counter["contacts"] == 200
    assert counter["leads"] == 60
    assert counter["opportunities"] == 30
    assert len(client.calls) == 370


def test_stub_member_can_be_read_back(run_once):
    with run_once() as session:
        generate(session, 20260101, ORG_ID, PASSWORD)
        client = CrmStubClient()
        sync_to_crm(session, client)
        payload = client.fetch_member("UAT-MC-001")
    assert payload["external_id"] == "UAT-MC-001"
    assert payload["health_score"] >= 0
    assert "annual_fee_cents" in payload


def test_build_client_returns_stub_in_stub_mode():
    settings = Settings(
        seed=1,
        database_url="sqlite+pysqlite:///:memory:",
        org_id="org-uat-memberspace",
        password="x",
        password_from_env=True,
        crm_mode="stub",
        crm_base_url="",
        crm_api_token="",
        crm_timeout=5.0,
    )
    assert isinstance(build_client(settings), CrmStubClient)


def test_live_client_requires_base_url_and_token():
    settings = Settings(
        seed=1,
        database_url="sqlite+pysqlite:///:memory:",
        org_id="org-uat-memberspace",
        password="x",
        password_from_env=True,
        crm_mode="live",
        crm_base_url="",
        crm_api_token="",
        crm_timeout=5.0,
    )
    try:
        build_client(settings)
    except Exception as exc:
        assert "CRM_API_BASE_URL" in str(exc)
    else:  # pragma: no cover
        raise AssertionError("live 模式缺少配置时应抛错")
