"""岗位目录。

12 个员工账号必须覆盖目录里的全部岗位：每个岗位声明应生成的账号数，
合计 12，且每个岗位至少 1 个账号，测试直接断言这一约束。
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Position:
    code: str
    name: str
    account_count: int
    duties: str


POSITIONS: tuple[Position, ...] = (
    Position("platform_admin", "平台管理员", 2, "平台配置、账号与审计"),
    Position("bd_lead", "招商主管", 2, "招商目标拆解与商机评审"),
    Position("bd_specialist", "招商业务员", 2, "线索跟进与商机推进"),
    Position("member_service", "会员服务专员", 2, "会员企业服务对接与健康分跟进"),
    Position("operation", "运营专员", 1, "活动执行与供需条目维护"),
    Position("event_planner", "活动策划", 1, "活动方案与报名流程"),
    Position("finance", "财务会计", 1, "租约账期与费用核对"),
    Position("front_desk", "前台接待", 1, "到访登记与场地协调"),
)

POSITION_CODES: tuple[str, ...] = tuple(p.code for p in POSITIONS)
POSITION_NAMES: dict[str, str] = {p.code: p.name for p in POSITIONS}
TOTAL_STAFF = sum(p.account_count for p in POSITIONS)

# 归口分组：线索与商机由招商岗负责，会员企业与联系人由会员服务岗负责。
BD_CODES = ("bd_lead", "bd_specialist")
SERVICE_CODES = ("member_service", "operation")
