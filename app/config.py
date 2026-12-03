"""运行配置。

约定：连接串、凭据、开关一律从环境变量读取；代码内不保存任何口令字面量，
未提供必需凭据时直接失败，绝不静默回退到内置值。环境变量清单见 README。
"""

from __future__ import annotations

import os
from dataclasses import dataclass

DEFAULT_SEED = 20260101
DEFAULT_DATABASE_URL = "sqlite+pysqlite:///:memory:"
DEFAULT_ORG_ID = "org-uat-memberspace"


def _text(name: str, default: str = "") -> str:
    raw = os.environ.get(name)
    if raw is None:
        return default
    raw = raw.strip()
    return raw if raw else default


@dataclass(frozen=True)
class Settings:
    """一次运行所需的全部配置。"""

    seed: int
    database_url: str
    org_id: str
    password: str
    password_from_env: bool
    crm_mode: str
    crm_base_url: str
    crm_api_token: str
    crm_timeout: float

    @property
    def crm_is_live(self) -> bool:
        return self.crm_mode == "live"


def load_settings() -> Settings:
    """从环境变量装配配置；取值缺失或非法时直接失败，不静默兜底。"""

    seed_text = _text("UAT_SEED", str(DEFAULT_SEED))
    try:
        seed = int(seed_text)
    except ValueError as exc:
        raise SystemExit("环境变量 UAT_SEED 必须是整数，当前值: " + seed_text) from exc

    # 口令只从环境变量读取，代码里不留任何口令字面量；未设置直接失败退出。
    raw_password = os.environ.get("UAT_SEED_PASSWORD")
    if not raw_password or not raw_password.strip():
        raise SystemExit("UAT_SEED_PASSWORD 必须通过环境变量提供")
    password = raw_password.strip()

    mode = _text("CRM_MODE", "stub").lower()
    if mode not in ("stub", "live"):
        raise SystemExit("环境变量 CRM_MODE 只能是 stub 或 live，当前值: " + mode)

    timeout_text = _text("CRM_TIMEOUT", "5")
    try:
        timeout = float(timeout_text)
    except ValueError as exc:
        raise SystemExit("环境变量 CRM_TIMEOUT 必须是数字，当前值: " + timeout_text) from exc

    return Settings(
        seed=seed,
        database_url=_text("UAT_DATABASE_URL", DEFAULT_DATABASE_URL),
        org_id=_text("UAT_ORG_ID", DEFAULT_ORG_ID),
        password=password,
        password_from_env=True,
        crm_mode=mode,
        crm_base_url=_text("CRM_API_BASE_URL", ""),
        crm_api_token=_text("CRM_API_TOKEN", ""),
        crm_timeout=timeout,
    )
