"""逐表摘要哈希与行数统计。

摘要口径：把每行所有列按「列名=规范化取值」排序后拼成一行，
整表按主键排序再逐行拼接，最后取 SHA-256 十六进制值。

规范化规则：
- None → 空串；
- bool → "true"/"false"；
- datetime → ISO 8601；
- 数值 → 十进制字符串；
- 字符串 → 原样。

这样同一份数据在任何机器、任何库上都会得到同一摘要，
因此可以用「两次生成摘要一致」作为 AC-2 的可执行断言。

凭据类列（如员工口令散列 password_hash）不参与摘要：
它只反映运行环境提供的口令，与业务数据本身无关；
排除后，任何人在任意口令下都能复现同一业务数据摘要。
"""

from __future__ import annotations

import hashlib
from datetime import date, datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import (
    Base,
    Club,
    Contact,
    EventActivity,
    Lead,
    Lease,
    MemberCompany,
    Opportunity,
    StaffAccount,
    SupplyDemand,
)

# 表顺序固定，保证汇总哈希稳定
TABLE_ORDER: tuple[type[Base], ...] = (
    Club,
    StaffAccount,
    MemberCompany,
    Contact,
    Lead,
    Opportunity,
    EventActivity,
    SupplyDemand,
    Lease,
)

# 凭据类列不参与业务数据摘要，保证摘要与运行口令无关、可被任何人复现
EXCLUDED_COLUMNS: frozenset[str] = frozenset({"password_hash"})


def normalize(value: Any) -> str:
    """把任意列值规范化为稳定字符串。"""

    if value is None:
        return ""
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, (datetime, date)):
        return value.isoformat()
    if isinstance(value, Decimal):
        return format(value, "f")
    if isinstance(value, (int, float)):
        return repr(value) if isinstance(value, float) else str(value)
    if isinstance(value, bytes):
        return value.hex()
    return str(value)


def row_signature(row: Any) -> str:
    """单行签名：所有列按列名排序后拼接。"""

    parts = []
    for column in sorted(row.__table__.columns.keys()):
        if column in EXCLUDED_COLUMNS:
            continue
        parts.append("%s=%s" % (column, normalize(getattr(row, column))))
    return "\x1f".join(parts)


def table_digest(session: Session, model: type[Base]) -> str:
    """单表摘要哈希（按主键升序）。"""

    primary_key = list(model.__table__.primary_key.columns)[0]
    rows = session.execute(select(model).order_by(primary_key)).scalars().all()
    digest = hashlib.sha256()
    for row in rows:
        digest.update(row_signature(row).encode("utf-8"))
        digest.update(b"\x1e")
    return digest.hexdigest()


def table_counts(session: Session) -> dict[str, int]:
    """逐表行数。"""

    counts: dict[str, int] = {}
    for model in TABLE_ORDER:
        total = session.execute(select(func.count()).select_from(model)).scalar_one()
        counts[model.__tablename__] = int(total)
    return counts


def dataset_digest(session: Session) -> str:
    """整库摘要哈希：把各表摘要按固定顺序再哈希一次。"""

    digest = hashlib.sha256()
    for model in TABLE_ORDER:
        digest.update(model.__tablename__.encode("utf-8"))
        digest.update(b"=")
        digest.update(table_digest(session, model).encode("utf-8"))
        digest.update(b"\x1e")
    return digest.hexdigest()


def collect(session: Session) -> tuple[dict[str, int], dict[str, str], str]:
    """一次拿到行数、逐表摘要与整库摘要。"""

    counts = table_counts(session)
    digests = {model.__tablename__: table_digest(session, model) for model in TABLE_ORDER}
    return counts, digests, dataset_digest(session)
