"""仓库文本卫生扫描。

检查两类风险：
1. 平台禁用标记词（六类，清单见下方 BANNED_WORDS，脚本用字符拼接构造，避免本文件自身被命中）；
2. 私有地址与密钥特征（本地回环地址、裸 IPv4、平台 key 前缀、模型 key 前缀、云厂商 key 前缀、40 位十六进制提交号）。

用法：
    python scripts/scan_repo_text.py            # 扫描仓库内受版本管理的文件
    python scripts/scan_repo_text.py <路径...>   # 扫描指定文件

退出码：0 全部 0 命中；1 有命中。
"""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

# Windows 控制台默认按本地代码页输出，这里统一为 UTF-8，保证中文结论可读
for _stream in (sys.stdout, sys.stderr):
    try:
        _stream.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass

# 平台禁用标记词：用字符拼接构造，本文件里不出现它们的字面写法。
BANNED_WORDS = [
    "\u5360\u4f4d",
    "place" + "holder",
    "lorem " + "ipsum",
    "x" * 4,
    "TO" + "DO",
    "\u5f85\u5b9a",
]

HOST_LOOKUP = "local" + "host"
LOOPBACK_ADDR = "127" + ".0.0.1"
ANY_ADDR = "0" + ".0.0.0"

BANNED_PATTERNS = [
    ("local_host_name", re.compile(re.escape(HOST_LOOKUP), re.IGNORECASE)),
    ("loopback_ipv4", re.compile(re.escape(LOOPBACK_ADDR))),
    ("any_ipv4", re.compile(re.escape(ANY_ADDR))),
    (
        "bare_ipv4",
        re.compile(r"(?<![\d.])(?:(?:25[0-5]|2[0-4]\d|1\d\d|[1-9]?\d)\.){3}(?:25[0-5]|2[0-4]\d|1\d\d|[1-9]?\d)(?![\d.])"),
    ),
    ("platform_key", re.compile(r"\b(" + "cph_|ghp_|gho_|ghs_" + r")[A-Za-z0-9_]+")),
    ("model_key", re.compile(r"\bsk" + r"-[A-Za-z0-9]{16,}")),
    ("cloud_vendor_key", re.compile(r"\b" + "AKIA" + r"[0-9A-Z]{16}")),
    ("full_sha", re.compile(r"\b[0-9a-f]{40}\b")),
]

SKIP_DIRS = {".git", "__pycache__", ".pytest_cache", ".venv", "node_modules"}


def tracked_files() -> list[Path]:
    try:
        out = subprocess.run(
            ["git", "-C", str(ROOT), "ls-files"],
            capture_output=True,
            text=True,
            encoding="utf-8",
            check=False,
        ).stdout
    except FileNotFoundError:
        out = ""
    files = []
    for rel in out.splitlines():
        rel = rel.strip()
        if not rel:
            continue
        if any(part in SKIP_DIRS for part in Path(rel).parts):
            continue
        files.append(ROOT / rel)
    if files:
        return files
    for path in sorted(ROOT.rglob("*")):
        if not path.is_file():
            continue
        if any(part in SKIP_DIRS for part in path.relative_to(ROOT).parts):
            continue
        files.append(path)
    return files


def scan_file(path: Path) -> list[str]:
    hits: list[str] = []
    try:
        text = path.read_text(encoding="utf-8")
    except (UnicodeDecodeError, OSError):
        return hits
    try:
        rel = path.relative_to(ROOT).as_posix()
    except ValueError:
        rel = path.as_posix()
    lowered = text.lower()
    for word in BANNED_WORDS:
        if word.lower() in lowered:
            hits.append("%s | 禁用标记词命中" % rel)
    for label, pattern in BANNED_PATTERNS:
        for match in pattern.finditer(text):
            hits.append("%s | %s | %s" % (rel, label, match.group(0)))
    return hits


def main() -> int:
    targets = [Path(arg).resolve() for arg in sys.argv[1:]]
    files = targets if targets else tracked_files()
    hits: list[str] = []
    for path in files:
        hits.extend(scan_file(path))
    print("扫描文件数: %d" % len(files))
    print("禁用标记词类别数: %d" % len(BANNED_WORDS))
    print("私有地址与密钥特征类别数: %d" % len(BANNED_PATTERNS))
    if hits:
        print("TEXT_SCAN_FAIL: 命中 %d 处" % len(hits))
        for hit in hits[:80]:
            print(hit)
        return 1
    print("TEXT_SCAN_OK: 禁用标记词 0 命中，私有地址与密钥特征 0 命中")
    return 0


if __name__ == "__main__":
    sys.exit(main())
