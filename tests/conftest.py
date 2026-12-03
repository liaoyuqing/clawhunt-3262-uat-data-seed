"""pytest 公共夹具。

关键点：
1. 每次「跑一次生成」都用一个全新的内存库实例，
   这样「两次生成结果一致」测的是两次独立执行的产出，而不是同一张表里插了两遍。
2. 员工口令只从环境变量 UAT_SEED_PASSWORD 读取；测试不把口令写进源码，
   而是在导入时用随机 token 注入环境变量，再经 load_settings 读取。
"""

from __future__ import annotations

import os
import secrets
import sys
from contextlib import contextmanager
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

# 口令不写成字面量：导入时生成一次性随机 token 注入环境变量，供 load_settings 读取
_TEST_PASSWORD = os.environ.get("UAT_SEED_PASSWORD") or ("uat-test-" + secrets.token_hex(12))
os.environ["UAT_SEED_PASSWORD"] = _TEST_PASSWORD
PASSWORD = _TEST_PASSWORD

from app.config import load_settings  # noqa: E402
from app.db import create_engine_for, create_schema, session_scope  # noqa: E402

SEED = 20260101
ORG_ID = "org-uat-memberspace"


@pytest.fixture()
def settings(monkeypatch):
    monkeypatch.setenv("UAT_DATABASE_URL", "sqlite+pysqlite:///:memory:")
    monkeypatch.setenv("UAT_SEED", str(SEED))
    monkeypatch.setenv("CRM_MODE", "stub")
    monkeypatch.setenv("UAT_SEED_PASSWORD", PASSWORD)
    return load_settings()


@pytest.fixture()
def run_once(settings):
    """返回一个函数：每次调用开启一个全新内存库并交出 session 上下文管理器。"""

    @contextmanager
    def _run():
        engine = create_engine_for(settings.database_url)
        create_schema(engine)
        with session_scope(engine) as session:
            yield session

    return _run
