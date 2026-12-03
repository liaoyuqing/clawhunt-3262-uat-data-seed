"""S2-CRM 接口桩与真实客户端。

两者实现同一个 CrmClient 协议：
    push_member(payload) -> dict
    push_contact(payload) -> dict
    push_lead(payload) -> dict
    push_opportunity(payload) -> dict
    fetch_member(external_id) -> dict

CrmStubClient 是进程内接口桩：把写入记到内存字典，返回与真实服务同构的响应体，
并记录调用次数，便于测试断言「生成后确实走了 CRM 写入路径」。
LiveCrmClient 用标准库 urllib 发 HTTP 请求，令牌只从环境变量读取，不落盘。
"""

from __future__ import annotations

import json
import urllib.error
import urllib.request
from typing import Any, Protocol


class CrmClientError(RuntimeError):
    """CRM 调用失败。"""


class CrmClient(Protocol):
    """S2-CRM 客户端契约。"""

    def push_member(self, payload: dict[str, Any]) -> dict[str, Any]: ...

    def push_contact(self, payload: dict[str, Any]) -> dict[str, Any]: ...

    def push_lead(self, payload: dict[str, Any]) -> dict[str, Any]: ...

    def push_opportunity(self, payload: dict[str, Any]) -> dict[str, Any]: ...

    def fetch_member(self, external_id: str) -> dict[str, Any]: ...


class CrmStubClient:
    """进程内接口桩（默认主路径）。"""

    def __init__(self) -> None:
        self.members: dict[str, dict[str, Any]] = {}
        self.contacts: list[dict[str, Any]] = []
        self.leads: list[dict[str, Any]] = []
        self.opportunities: list[dict[str, Any]] = []
        self.calls: list[str] = []

    def _ack(self, kind: str, external_id: str) -> dict[str, Any]:
        self.calls.append(kind)
        return {"ok": True, "external_id": external_id, "resource": kind, "synced_at": "stub"}

    def push_member(self, payload: dict[str, Any]) -> dict[str, Any]:
        external_id = str(payload.get("external_id"))
        self.members[external_id] = dict(payload)
        return self._ack("member", external_id)

    def push_contact(self, payload: dict[str, Any]) -> dict[str, Any]:
        self.contacts.append(dict(payload))
        return self._ack("contact", str(payload.get("external_id")))

    def push_lead(self, payload: dict[str, Any]) -> dict[str, Any]:
        self.leads.append(dict(payload))
        return self._ack("lead", str(payload.get("external_id")))

    def push_opportunity(self, payload: dict[str, Any]) -> dict[str, Any]:
        self.opportunities.append(dict(payload))
        return self._ack("opportunity", str(payload.get("external_id")))

    def fetch_member(self, external_id: str) -> dict[str, Any]:
        if external_id not in self.members:
            raise CrmClientError("接口桩中不存在该会员主数据: " + external_id)
        return dict(self.members[external_id])


class LiveCrmClient:
    """真实 S2-CRM 客户端（联调时启用）。"""

    def __init__(self, base_url: str, api_token: str, timeout: float = 5.0) -> None:
        if not base_url:
            raise CrmClientError("启用 live 模式时必须提供 CRM_API_BASE_URL")
        if not api_token:
            raise CrmClientError("启用 live 模式时必须提供 CRM_API_TOKEN")
        self.base_url = base_url.rstrip("/")
        self.api_token = api_token
        self.timeout = timeout

    def _request(self, method: str, path: str, payload: dict[str, Any] | None = None) -> dict[str, Any]:
        url = self.base_url + path
        data = None if payload is None else json.dumps(payload, ensure_ascii=False).encode("utf-8")
        request = urllib.request.Request(url, data=data, method=method)
        request.add_header("accept", "application/json")
        request.add_header("authorization", "Bearer " + self.api_token)
        if data is not None:
            request.add_header("content-type", "application/json")
        try:
            with urllib.request.urlopen(request, timeout=self.timeout) as response:
                body = response.read().decode("utf-8")
        except urllib.error.HTTPError as exc:
            raise CrmClientError("CRM 接口返回 HTTP %s" % exc.code) from exc
        except urllib.error.URLError as exc:
            raise CrmClientError("CRM 接口不可达: %s" % exc.reason) from exc
        try:
            return json.loads(body) if body else {}
        except json.JSONDecodeError as exc:
            raise CrmClientError("CRM 接口返回非 JSON 响应") from exc

    def push_member(self, payload: dict[str, Any]) -> dict[str, Any]:
        return self._request("POST", "/api/v1/crm/members", payload)

    def push_contact(self, payload: dict[str, Any]) -> dict[str, Any]:
        return self._request("POST", "/api/v1/crm/contacts", payload)

    def push_lead(self, payload: dict[str, Any]) -> dict[str, Any]:
        return self._request("POST", "/api/v1/crm/leads", payload)

    def push_opportunity(self, payload: dict[str, Any]) -> dict[str, Any]:
        return self._request("POST", "/api/v1/crm/opportunities", payload)

    def fetch_member(self, external_id: str) -> dict[str, Any]:
        return self._request("GET", "/api/v1/crm/members/" + external_id)


def build_client(settings: Any) -> CrmClient:
    """按配置选择接口桩或真实客户端。"""

    if settings.crm_is_live:
        return LiveCrmClient(settings.crm_base_url, settings.crm_api_token, settings.crm_timeout)
    return CrmStubClient()
