"""命令行入口。

子命令：
- seed    生成数据集，打印逐表统计，输出各岗位测试账号清单，可选推送到 S2-CRM 接口桩
- verify  在同一进程内生成两次，断言逐表行数与摘要哈希一致（AC-2）
- scan    对已生成的数据做个人信息扫描（AC-3）
- report  生成验收报告（统计表 + 账号清单 + 摘要）

退出码：0 通过；1 断言或扫描失败；2 参数/配置错误。
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from sqlalchemy import select

from app import digest, scan
from app.accounts import render_account_listing
from app.config import load_settings
from app.db import create_engine_for, create_schema, session_scope
from app.generator import generate
from app.integrations import build_client
from app.models import StaffAccount
from app.roles import POSITIONS
from app.sync import sync_to_crm

EXPECTED_COUNTS = {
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


def _print_counts(counts: dict[str, int]) -> None:
    print("=== 逐表数据量统计 ===")
    print("| 表 | 行数 | 期望 | 结果 |")
    print("| --- | --- | --- | --- |")
    for table, expected in EXPECTED_COUNTS.items():
        actual = counts.get(table, 0)
        print("| %s | %d | %d | %s |" % (table, actual, expected, "PASS" if actual == expected else "FAIL"))
    print("合计行数: %d" % sum(counts.values()))


def _seed_once(engine, settings, seed: int):
    """在一个事务里生成一次数据，返回统计与摘要。"""

    with session_scope(engine) as session:
        outcome = generate(session, seed, settings.org_id, settings.password)
        counts, digests, dataset = digest.collect(session)
        listing = render_account_listing(session, seed, settings.password_from_env)
        accounts = session.execute(
            select(StaffAccount).order_by(StaffAccount.position_code, StaffAccount.username)
        ).scalars().all()
        positions = sorted({a.position_code for a in accounts})
        return outcome, counts, digests, dataset, listing, positions


def cmd_seed(args: argparse.Namespace) -> int:
    settings = load_settings()
    seed = args.seed if args.seed is not None else settings.seed
    engine = create_engine_for(settings.database_url)
    create_schema(engine)
    outcome, counts, digests, dataset, listing, positions = _seed_once(engine, settings, seed)

    print("种子: %d" % seed)
    print("数据库: %s" % ("SQLite 内存库" if settings.database_url.startswith("sqlite") else settings.database_url))
    print("CRM 模式: %s" % settings.crm_mode)
    _print_counts(counts)
    print("")
    print("=== 各岗位测试账号清单 ===")
    print("岗位覆盖: %d 个岗位 / %d 个账号" % (len(positions), counts["uat_staff_account"]))
    missing = [p.code for p in POSITIONS if p.code not in positions]
    print("未覆盖岗位: %s" % (", ".join(missing) if missing else "无"))
    for position in POSITIONS:
        names = outcome.staff_by_position.get(position.code, [])
        print("  %-16s %-10s %d 个: %s" % (position.code, position.name, len(names), "、".join(names)))
    print("")
    print("=== 数据摘要哈希 ===")
    for table in sorted(digests):
        print("  %-24s %s" % (table, digests[table]))
    print("  %-24s %s" % ("DATASET", dataset))

    if args.out_dir:
        out_dir = Path(args.out_dir)
        out_dir.mkdir(parents=True, exist_ok=True)
        listing_path = out_dir / "accounts.md"
        listing_path.write_text(listing, encoding="utf-8")
        summary_path = out_dir / "summary.json"
        summary_path.write_text(
            json.dumps(
                {
                    "seed": seed,
                    "counts": counts,
                    "table_digests": digests,
                    "dataset_digest": dataset,
                    "positions_covered": positions,
                    "crm_mode": settings.crm_mode,
                },
                ensure_ascii=False,
                indent=2,
            ),
            encoding="utf-8",
        )
        print("")
        print("已写出: %s" % listing_path)
        print("已写出: %s" % summary_path)

    if args.sync_crm:
        client = build_client(settings)
        with session_scope(engine) as session:
            counter = sync_to_crm(session, client)
        print("CRM 同步条数: %s" % json.dumps(counter, ensure_ascii=False))

    ok = all(counts.get(table) == expected for table, expected in EXPECTED_COUNTS.items())
    print("")
    print("SEED_OK" if ok else "SEED_FAIL")
    return 0 if ok else 1


def cmd_verify(args: argparse.Namespace) -> int:
    """两次独立生成，逐表行数与摘要哈希必须完全一致。"""

    settings = load_settings()
    seed = args.seed if args.seed is not None else settings.seed

    results = []
    for _ in range(2):
        engine = create_engine_for(settings.database_url)
        create_schema(engine)
        _outcome, counts, digests, dataset, _listing, _positions = _seed_once(engine, settings, seed)
        results.append((counts, digests, dataset))

    (counts_a, digests_a, dataset_a), (counts_b, digests_b, dataset_b) = results
    ok = True
    print("=== 逐表行数比对 ===")
    for table in sorted(EXPECTED_COUNTS):
        same = counts_a.get(table) == counts_b.get(table)
        ok = ok and same
        print(
            "| %s | %d | %d | %s |"
            % (table, counts_a.get(table, 0), counts_b.get(table, 0), "一致" if same else "不一致")
        )
    print("")
    print("=== 逐表摘要哈希比对 ===")
    for table in sorted(digests_a):
        same = digests_a[table] == digests_b.get(table)
        ok = ok and same
        print("| %s | %s | %s | %s |" % (table, digests_a[table][:16], digests_b.get(table, "")[:16], "一致" if same else "不一致"))
    print("")
    same_dataset = dataset_a == dataset_b
    ok = ok and same_dataset
    print("整库摘要哈希: %s" % dataset_a)
    print("两次是否一致: %s" % ("是" if same_dataset else "否"))
    print("")
    print("VERIFY_OK" if ok else "VERIFY_FAIL")
    return 0 if ok else 1


def cmd_scan(args: argparse.Namespace) -> int:
    """生成后扫描个人信息，输出命中清单。"""

    settings = load_settings()
    seed = args.seed if args.seed is not None else settings.seed
    engine = create_engine_for(settings.database_url)
    create_schema(engine)
    with session_scope(engine) as session:
        generate(session, seed, settings.org_id, settings.password)
        findings = scan.scan_session(session)
    print(scan.format_findings(findings))
    return 0 if not findings else 1


def cmd_report(args: argparse.Namespace) -> int:
    """输出验收报告（统计 + 账号清单 + 摘要）。"""

    settings = load_settings()
    seed = args.seed if args.seed is not None else settings.seed
    engine = create_engine_for(settings.database_url)
    create_schema(engine)
    _outcome, counts, digests, dataset, listing, positions = _seed_once(engine, settings, seed)

    lines: list[str] = []
    lines.append("# UAT 测试数据准备报告（种子 %d）" % seed)
    lines.append("")
    lines.append("## 逐表数据量")
    lines.append("")
    lines.append("| 表 | 行数 | 期望 | 结果 |")
    lines.append("| --- | --- | --- | --- |")
    for table, expected in EXPECTED_COUNTS.items():
        actual = counts.get(table, 0)
        lines.append("| %s | %d | %d | %s |" % (table, actual, expected, "PASS" if actual == expected else "FAIL"))
    lines.append("")
    lines.append("## 逐表摘要哈希")
    lines.append("")
    lines.append("| 表 | 摘要哈希 |")
    lines.append("| --- | --- |")
    for table in sorted(digests):
        lines.append("| %s | %s |" % (table, digests[table]))
    lines.append("| DATASET | %s |" % dataset)
    lines.append("")
    lines.append("岗位覆盖: %d / %d" % (len(positions), len(POSITIONS)))
    lines.append("")
    lines.append(listing)
    text = "\n".join(lines) + "\n"

    if args.out:
        out_path = Path(args.out)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(text, encoding="utf-8")
        print("已写出报告: %s" % out_path)
    else:
        print(text)
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="uat_seed", description="会员空间平台 UAT 测试数据准备工具")
    sub = parser.add_subparsers(dest="command", required=True)

    seed_parser = sub.add_parser("seed", help="生成数据集")
    seed_parser.add_argument("--seed", type=int, default=None, help="随机种子，默认取环境变量 UAT_SEED")
    seed_parser.add_argument("--out-dir", default=None, help="账号清单与摘要输出目录")
    seed_parser.add_argument("--sync-crm", action="store_true", help="生成后推送到 S2-CRM（默认接口桩）")
    seed_parser.set_defaults(func=cmd_seed)

    verify_parser = sub.add_parser("verify", help="两次生成一致性校验")
    verify_parser.add_argument("--seed", type=int, default=None)
    verify_parser.set_defaults(func=cmd_verify)

    scan_parser = sub.add_parser("scan", help="个人信息扫描")
    scan_parser.add_argument("--seed", type=int, default=None)
    scan_parser.set_defaults(func=cmd_scan)

    report_parser = sub.add_parser("report", help="生成验收报告")
    report_parser.add_argument("--seed", type=int, default=None)
    report_parser.add_argument("--out", default=None)
    report_parser.set_defaults(func=cmd_report)
    return parser


def main(argv: list[str] | None = None) -> int:
    # Windows 控制台默认按本地代码页输出，这里统一为 UTF-8，保证中文日志可读
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8")
        except (AttributeError, ValueError):
            pass
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return int(args.func(args))
    except SystemExit:
        raise
    except Exception as exc:  # noqa: BLE001 - CLI 顶层兜底
        print("运行失败: %s" % exc, file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
