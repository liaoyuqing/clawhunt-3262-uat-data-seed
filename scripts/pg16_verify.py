"""PostgreSQL 16 加验脚本（可选）。

作用：把同一套数据生成逻辑在 PostgreSQL 16 上跑一遍，确认主路径之外数据库可替换。
连接串只从环境变量 PG16_URL 读取，脚本内不保存任何凭据。

用法：
    set PG16_URL=postgresql+psycopg://<user>:<password>@<host>:<port>/<dbname>
    python scripts/pg16_verify.py --seed 20260101 --drop

退出码：0 通过；1 断言失败；2 环境未就绪（缺 PG16_URL 或驱动不可用）。
"""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

for _stream in (sys.stdout, sys.stderr):
    try:
        _stream.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

EXPECTED = {
    "uat_club": 2,
    "uat_staff_account": 12,
    "uat_member_company": 80,
    "uat_contact": 200,
    "uat_lead": 60,
    "uat_opportunity": 30,
    "uat_event": 10,
    "uat_supply_demand": 50,
    "uat_lease": 40,
}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--seed", type=int, default=20260101)
    parser.add_argument("--drop", action="store_true", help="跑完删除自建的表")
    args = parser.parse_args()

    url = os.environ.get("PG16_URL", "").strip()
    if not url:
        print("PG16_SKIP: 未设置环境变量 PG16_URL，跳过 PostgreSQL 16 加验")
        return 2
    try:
        import sqlalchemy
    except ImportError:
        print("PG16_SKIP: 未安装 SQLAlchemy")
        return 2

    from app.db import create_engine_for, create_schema, drop_schema, session_scope
    from app.digest import collect
    from app.generator import generate
    from app.models import Base

    password = os.environ.get("UAT_SEED_PASSWORD")
    if not password:
        print("PG16_SKIP: 未设置环境变量 UAT_SEED_PASSWORD，跳过 PostgreSQL 16 加验")
        return 2
    engine = create_engine_for(url)
    version = engine.connect().execute(sqlalchemy.text("select version()")).scalar_one()
    print("数据库版本: %s" % version)

    Base.metadata.create_all(engine)
    with session_scope(engine) as session:
        generate(session, args.seed, "org-uat-memberspace", password)
        counts, digests, dataset = collect(session)

    ok = True
    for table, expected in EXPECTED.items():
        actual = counts.get(table, 0)
        status = "PASS" if actual == expected else "FAIL"
        ok = ok and actual == expected
        print("| %s | %d | %d | %s |" % (table, actual, expected, status))
    print("整库摘要哈希: %s" % dataset)
    for table in sorted(digests):
        print("  %-24s %s" % (table, digests[table]))

    if args.drop:
        drop_schema(engine)
        print("已删除自建表")

    print("PG16_OK" if ok else "PG16_FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
