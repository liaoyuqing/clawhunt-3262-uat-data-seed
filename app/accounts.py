"""各岗位测试账号清单输出。

清单按岗位分组，每个账号给出：登录名、显示名、岗位、所属会所、邮箱、合成手机号、状态。
输出为 Markdown 表格，可直接贴进 UAT 测试报告；口令只提示「取自 UAT_SEED_PASSWORD」，不打印明文。
"""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Club, StaffAccount
from app.roles import POSITIONS


def collect_account_rows(session: Session) -> list[dict[str, str]]:
    """取全部员工账号，连同所属会所名。"""

    # 按 site_id 关联会所名：员工账号的 site_id 与会所的 site_id 是同一个站点标识
    club_names = dict(session.execute(select(Club.site_id, Club.name)).all())
    accounts = session.execute(select(StaffAccount).order_by(StaffAccount.username)).scalars().all()
    rows: list[dict[str, str]] = []
    for account in accounts:
        rows.append(
            {
                "username": account.username,
                "display_name": account.display_name,
                "position_code": account.position_code,
                "position_name": account.position_name,
                "site_name": club_names.get(account.site_id, "-"),
                "email": account.email,
                "mobile": account.mobile,
                "status": account.status,
                "superuser": "是" if account.is_superuser else "否",
            }
        )
    return rows


def render_account_listing(session: Session, seed: int, password_from_env: bool) -> str:
    """渲染各岗位测试账号清单（Markdown）。"""

    rows = collect_account_rows(session)
    by_position: dict[str, list[dict[str, str]]] = {p.code: [] for p in POSITIONS}
    for row in rows:
        by_position.setdefault(row["position_code"], []).append(row)

    lines: list[str] = []
    lines.append("# UAT 各岗位测试账号清单（虚构数据，种子 %d）" % seed)
    lines.append("")
    lines.append(
        "共 %d 个账号，覆盖 %d 个岗位。登录口令取自环境变量 UAT_SEED_PASSWORD（未设置时用演示口令），本清单不打印明文口令。"
        % (len(rows), len(POSITIONS))
    )
    lines.append("")
    lines.append("| 岗位 | 岗位编码 | 登录名 | 显示名 | 所属会所 | 邮箱 | 合成手机号 | 状态 | 超级管理员 |")
    lines.append("| --- | --- | --- | --- | --- | --- | --- | --- | --- |")
    for position in POSITIONS:
        for row in by_position.get(position.code, []):
            lines.append(
                "| %s | %s | %s | %s | %s | %s | %s | %s | %s |"
                % (
                    row["position_name"],
                    row["position_code"],
                    row["username"],
                    row["display_name"],
                    row["site_name"],
                    row["email"],
                    row["mobile"],
                    row["status"],
                    row["superuser"],
                )
            )
    lines.append("")
    lines.append("## 岗位覆盖统计")
    lines.append("")
    lines.append("| 岗位 | 岗位编码 | 账号数 | 登录名 |")
    lines.append("| --- | --- | --- | --- |")
    for position in POSITIONS:
        names = [r["username"] for r in by_position.get(position.code, [])]
        lines.append(
            "| %s | %s | %d | %s |"
            % (position.name, position.code, len(names), "、".join(names) if names else "-")
        )
    lines.append("")
    lines.append("说明：所有账号、邮箱与手机号均为合成数据。手机号为 TEST- 前缀的合成测试号（如 TEST-00000001），不对应任何真实用户，也不属于任何运营商真实号段。")
    if not password_from_env:
        lines.append("")
        lines.append("提示：本次运行未设置 UAT_SEED_PASSWORD，账号口令使用显式标注的测试专用固定口令（仅 UAT 测试、非生产，清单不打印明文）；正式 UAT 前请设置该环境变量并重新生成。")
    return "\n".join(lines) + "\n"
