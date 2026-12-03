"""数据库引擎与会话工厂。

主路径是 SQLite 内存库（sqlite+pysqlite:///:memory:，StaticPool 保证同一连接），
完全离线可跑通；把 UAT_DATABASE_URL 指向 PostgreSQL 16 即可切到真实数据库做加验。
"""

from __future__ import annotations

from contextlib import contextmanager
from typing import Iterator

from sqlalchemy import create_engine
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.models import Base


def create_engine_for(url: str) -> Engine:
    """按连接串创建引擎。"""

    if url.startswith("sqlite"):
        return create_engine(
            url,
            connect_args={"check_same_thread": False},
            poolclass=StaticPool,
            future=True,
        )
    return create_engine(url, pool_pre_ping=True, future=True)


def create_schema(engine: Engine) -> None:
    """建表（幂等）。"""

    Base.metadata.create_all(engine)


def drop_schema(engine: Engine) -> None:
    """删表，用于 PG16 加验后清理自己建的表。"""

    Base.metadata.drop_all(engine)


@contextmanager
def session_scope(engine: Engine) -> Iterator[Session]:
    """事务上下文：正常退出提交，异常回滚。"""

    factory = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False, future=True)
    session = factory()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()
