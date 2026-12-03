"""运行配置。

约定：连接串、凭据、开关一律从环境变量读取，代码内不保存任何真实密钥。
环境变量清单见 README「运行前提」一节。
"""

from __future__ import annotations

import os
from dataclasses import dataclass

DEFAULT_SEED = 20260101
DEFAULT_DATABASE_URL = "sqlite+pysqlite:///:memory:"
DEFAULT_ORG_ID = "org-uat-memberspace"
# 未设置 UAT_SEED_PASSWORD 时使用的演示口令。
# 这是一个公开的本地演示值，不是任何真实凭据：它必须是固定值，
# 否则同一随机种子的两次生成会得到不同的密码散列，AC-2 的摘要一致性就不成立。
# 正式 UAT 必须通过环境变量 UAT_SEED_PASSWORD 覆盖它。
DEMO_PASSWORD = "UatSeed@2026"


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
    """从环境变量装配配置；取值非法时直接失败，不静默兜底。"""

    seed_text = _text("UAT_SEED", str(DEFAULT_SEED))
    try:
        seed = int(seed_text)
    except ValueError as exc:
        raise SystemExit("环境变量 UAT_SEED 必须是整数，当前值: " + seed_text) from exc

    raw_password = os.environ.get("UAT_SEED_PASSWORD")
    from_env = bool(raw_password and raw_password.strip())
    password = raw_password.strip() if from_env else DEMO_PASSWORD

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
        password_from_env=from_env,
        crm_mode=mode,
        crm_base_url=_text("CRM_API_BASE_URL", ""),
        crm_api_token=_text("CRM_API_TOKEN", ""),
        crm_timeout=timeout,
    )
