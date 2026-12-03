"""一键跑全部验收检查并生成机器可读证据。

执行顺序：
1. seed     生成一次，打印逐表统计与各岗位账号清单
2. verify   同一种子两次生成，逐表行数与摘要哈希必须一致
3. scan     个人信息扫描，0 命中
4. pytest   完整测试套件

用法：
    python scripts/run_checks.py
    python scripts/run_checks.py --seed 20260101 --out-dir docs/checks
"""

from __future__ import annotations

import argparse
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

# Windows 控制台默认按本地代码页输出，这里统一为 UTF-8，保证中文结论在日志里可读
for _stream in (sys.stdout, sys.stderr):
    try:
        _stream.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass


def _run(label: str, command: list[str]) -> int:
    print("")
    print("### %s" % label)
    print("$ " + " ".join(command))
    env = dict(os.environ)
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONUTF8"] = "1"
    env["PYTHONPATH"] = str(ROOT)
    completed = subprocess.run(command, cwd=str(ROOT), env=env, capture_output=True, text=True, encoding="utf-8")
    sys.stdout.write(completed.stdout or "")
    if completed.stderr:
        sys.stderr.write(completed.stderr)
    print("[%s] exit=%d" % (label, completed.returncode))
    return completed.returncode


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--seed", type=int, default=20260101)
    parser.add_argument("--out-dir", default="docs/checks")
    args = parser.parse_args()

    python = sys.executable
    failures: list[str] = []

    seed_cmd = [python, "-m", "app", "seed", "--seed", str(args.seed), "--sync-crm"]
    if _run("seed", seed_cmd) != 0:
        failures.append("seed")

    if _run("verify", [python, "-X", "utf8", "-m", "app", "verify", "--seed", str(args.seed)]) != 0:
        failures.append("verify")

    if _run("scan", [python, "-X", "utf8", "-m", "app", "scan", "--seed", str(args.seed)]) != 0:
        failures.append("scan")

    if _run("pytest", [python, "-X", "utf8", "-m", "pytest", "tests", "-q"]) != 0:
        failures.append("pytest")

    print("")
    if failures:
        print("CHECKS_FAIL: %s" % ",".join(failures))
        return 1
    print("CHECKS_OK: seed / verify / scan / pytest 全部通过")
    return 0


if __name__ == "__main__":
    sys.exit(main())
