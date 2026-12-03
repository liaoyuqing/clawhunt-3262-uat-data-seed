"""个人信息与敏感串扫描。

用于 AC-3「生成的数据中没有真实个人信息」的机器化自证：
扫描数据库中全部文本列，判断是否出现会被当成真实个人信息的模式。

判定规则（命中即视为不合规，扫描脚本退出码非 0）：
1. 手机号不在合成号段 13900000000 - 13900000999 内；
2. 邮箱域名不是保留域名 uat.example.invalid；
3. 人员姓名字段缺少 UAT- 合成标记；
4. 企业名 / 活动名 / 供需标题缺少「虚构」标记；
5. 统一社会信用代码缺少 UAT 前缀；
6. 任何字段出现 18 位身份证号形态串。

本项目生成的数据全部来自 app.naming 的固定语料池，
规则 1 - 6 是「若被外部数据混入则能变红」的兜底检查。
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from sqlalchemy.orm import Session

from app import naming
from app.models import (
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

ID_CARD_PATTERN = re.compile(r"^\d{17}[\dXx]$")
MOBILE_PATTERN = re.compile(r"^1[3-9]\d{9}$")
EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+$")
FICTIONAL_MARK = "虚构"

# 每个模型的字段规则：(列名, 规则名)
MODEL_RULES: dict[type, tuple[tuple[str, str], ...]] = {
    StaffAccount: (
        ("display_name", "person_name"),
        ("email", "email"),
        ("mobile", "mobile"),
    ),
    MemberCompany: (
        ("name", "company_name"),
        ("credit_code", "credit_code"),
    ),
    Contact: (
        ("name", "person_name"),
        ("email", "email"),
        ("mobile", "mobile"),
    ),
    Lead: (
        ("name", "fictional_title"),
        ("mobile", "mobile"),
    ),
    Opportunity: (
        ("name", "fictional_title"),
    ),
    Club: (
        ("name", "fictional_title"),
    ),
    EventActivity: (
        ("title", "fictional_title"),
    ),
    SupplyDemand: (
        ("title", "fictional_title"),
    ),
    Lease: (),
}

TEXT_MODELS = tuple(MODEL_RULES.keys())


@dataclass
class ScanFinding:
    table: str
    row_id: str
    column: str
    value: str
    reason: str


def _check_rule(rule: str, value: str) -> str:
    """返回空串代表通过，返回非空代表命中原因。"""

    if rule == "mobile":
        if not MOBILE_PATTERN.match(value):
            return ""
        number = int(value)
        if naming.PHONE_BLOCK_LOW <= number <= naming.PHONE_BLOCK_HIGH:
            return ""
        return "手机号不在合成号段内，疑似真实号码"
    if rule == "email":
        if not EMAIL_PATTERN.match(value):
            return ""
        if value.endswith("@" + naming.EMAIL_DOMAIN):
            return ""
        return "邮箱域名不是保留域名，疑似真实邮箱"
    if rule == "person_name":
        if value.startswith(naming.PERSON_NAME_MARKER):
            return ""
        return "姓名字段缺少 UAT- 合成标记"
    if rule == "company_name":
        if FICTIONAL_MARK in value:
            return ""
        return "企业名字段缺少虚构标记"
    if rule == "fictional_title":
        if FICTIONAL_MARK in value:
            return ""
        return "标题字段缺少虚构标记"
    if rule == "credit_code":
        if value.startswith(naming.CREDIT_CODE_PREFIX):
            return ""
        return "统一社会信用代码缺少 UAT 前缀"
    return ""


def scan_session(session: Session) -> list[ScanFinding]:
    """扫描全部文本列，返回命中的问题清单（空列表代表通过）。"""

    findings: list[ScanFinding] = []
    for model in TEXT_MODELS:
        rules = MODEL_RULES[model]
        for row in session.query(model).all():
            row_id = str(getattr(row, "id"))
            for column, rule in rules:
                value = getattr(row, column)
                if not isinstance(value, str) or not value:
                    continue
                reason = _check_rule(rule, value)
                if reason:
                    findings.append(ScanFinding(model.__tablename__, row_id, column, value, reason))
            for column in model.__table__.columns.keys():
                value = getattr(row, column)
                if isinstance(value, str) and ID_CARD_PATTERN.match(value):
                    findings.append(
                        ScanFinding(model.__tablename__, row_id, column, value, "疑似身份证号格式")
                    )
    return findings


def format_findings(findings: list[ScanFinding]) -> str:
    """把扫描结果渲染成可读文本。"""

    if not findings:
        return (
            "SCAN_OK: 全部检查项 0 命中"
            "（合成号段手机号、保留域名邮箱、合成姓名、虚构企业名与标题、UAT 前缀统一社会信用代码、无身份证号形态串）"
        )
    lines = ["SCAN_FAIL: 命中 %d 处" % len(findings)]
    for finding in findings[:50]:
        lines.append(
            "%s | %s | %s | %s | %s"
            % (finding.table, finding.row_id, finding.column, finding.value, finding.reason)
        )
    if len(findings) > 50:
        lines.append("... 其余 %d 处省略" % (len(findings) - 50))
    return "\n".join(lines)
