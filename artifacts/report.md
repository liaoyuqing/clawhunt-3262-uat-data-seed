# UAT 测试数据准备报告（种子 20260101）

## 逐表数据量

| 表 | 行数 | 期望 | 结果 |
| --- | --- | --- | --- |
| uat_club | 2 | 2 | PASS |
| uat_staff_account | 12 | 12 | PASS |
| uat_member_company | 80 | 80 | PASS |
| uat_contact | 200 | 200 | PASS |
| uat_lead | 60 | 60 | PASS |
| uat_opportunity | 30 | 30 | PASS |
| uat_event | 10 | 10 | PASS |
| uat_supply_demand | 50 | 50 | PASS |
| uat_lease | 40 | 40 | PASS |

## 逐表摘要哈希

| 表 | 摘要哈希 |
| --- | --- |
| uat_club | 961af046227207971e83e5558cda78d52faf0f77f78661c9c4c9729f59e10e70 |
| uat_contact | b78b6a1a687b13b0ef023d9d31db9f2224e759ae444ddc4e1b8334b8d746d283 |
| uat_event | c146ec6d8a40ebf1b7c897f62a27656fcf3d34adf1031dfd865b8d713602911c |
| uat_lead | b0ce688493946eb3c6faf33f5220db6cd14c2b0b5cab46cbbbbb8b2bbf3cab1a |
| uat_lease | bfb69c9757e4c0a0334935c5629396eb9df49e9f00d586df8a3d3fe7a5dfedf8 |
| uat_member_company | 3692a9c69206894d6b1a0c2ef6312706e3f722b43d83a84c60d768bcc6f3e78a |
| uat_opportunity | 180b73f42414dafe194faf2865cb69ba129c9f8960527987565ffd81194d6049 |
| uat_staff_account | 008d253abca52a6ef3fc4fd3e3681f219a2294bad1dabdb1c529192b345ef66a |
| uat_supply_demand | a0012c43fc6e494313c2449519522490f5a44c758ebced717950d3388bcf221d |
| DATASET | 92d475b6394d30ecfc06021488a76f6f782fb6177a0f47c5146523588061cc4f |

岗位覆盖: 8 / 8

# UAT 各岗位测试账号清单（虚构数据，种子 20260101）

共 12 个账号，覆盖 8 个岗位。登录口令取自环境变量 UAT_SEED_PASSWORD（未设置时用演示口令），本清单不打印明文口令。

| 岗位 | 岗位编码 | 登录名 | 显示名 | 所属会所 | 邮箱 | 合成手机号 | 状态 | 超级管理员 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 平台管理员 | platform_admin | uat_platform_admin_1 | UAT-平台管理员甲 | 虚构会所申（虚构） | uat_platform_admin_1@uat.example.invalid | TEST-00000001 | 在职 | 是 |
| 平台管理员 | platform_admin | uat_platform_admin_2 | UAT-平台管理员申 | 虚构会所甲（虚构） | uat_platform_admin_2@uat.example.invalid | TEST-00000002 | 在职 | 否 |
| 招商主管 | bd_lead | uat_bd_lead_1 | UAT-招商主管甲 | 虚构会所申（虚构） | uat_bd_lead_1@uat.example.invalid | TEST-00000003 | 在职 | 否 |
| 招商主管 | bd_lead | uat_bd_lead_2 | UAT-招商主管申 | 虚构会所甲（虚构） | uat_bd_lead_2@uat.example.invalid | TEST-00000004 | 在职 | 否 |
| 招商业务员 | bd_specialist | uat_bd_specialist_1 | UAT-招商业务员甲 | 虚构会所申（虚构） | uat_bd_specialist_1@uat.example.invalid | TEST-00000005 | 在职 | 否 |
| 招商业务员 | bd_specialist | uat_bd_specialist_2 | UAT-招商业务员申 | 虚构会所甲（虚构） | uat_bd_specialist_2@uat.example.invalid | TEST-00000006 | 在职 | 否 |
| 会员服务专员 | member_service | uat_member_service_1 | UAT-会员服务专员甲 | 虚构会所申（虚构） | uat_member_service_1@uat.example.invalid | TEST-00000007 | 在职 | 否 |
| 会员服务专员 | member_service | uat_member_service_2 | UAT-会员服务专员申 | 虚构会所甲（虚构） | uat_member_service_2@uat.example.invalid | TEST-00000008 | 在职 | 否 |
| 运营专员 | operation | uat_operation_1 | UAT-运营专员甲 | 虚构会所申（虚构） | uat_operation_1@uat.example.invalid | TEST-00000009 | 在职 | 否 |
| 活动策划 | event_planner | uat_event_planner_1 | UAT-活动策划甲 | 虚构会所甲（虚构） | uat_event_planner_1@uat.example.invalid | TEST-00000010 | 在职 | 否 |
| 财务会计 | finance | uat_finance_1 | UAT-财务会计甲 | 虚构会所申（虚构） | uat_finance_1@uat.example.invalid | TEST-00000011 | 在职 | 否 |
| 前台接待 | front_desk | uat_front_desk_1 | UAT-前台接待甲 | 虚构会所甲（虚构） | uat_front_desk_1@uat.example.invalid | TEST-00000012 | 在职 | 否 |

## 岗位覆盖统计

| 岗位 | 岗位编码 | 账号数 | 登录名 |
| --- | --- | --- | --- |
| 平台管理员 | platform_admin | 2 | uat_platform_admin_1、uat_platform_admin_2 |
| 招商主管 | bd_lead | 2 | uat_bd_lead_1、uat_bd_lead_2 |
| 招商业务员 | bd_specialist | 2 | uat_bd_specialist_1、uat_bd_specialist_2 |
| 会员服务专员 | member_service | 2 | uat_member_service_1、uat_member_service_2 |
| 运营专员 | operation | 1 | uat_operation_1 |
| 活动策划 | event_planner | 1 | uat_event_planner_1 |
| 财务会计 | finance | 1 | uat_finance_1 |
| 前台接待 | front_desk | 1 | uat_front_desk_1 |

说明：所有账号、邮箱与手机号均为合成数据。手机号为 TEST- 前缀的合成测试号（如 TEST-00000001），不对应任何真实用户，也不属于任何运营商真实号段。

提示：本次运行未设置 UAT_SEED_PASSWORD，账号口令使用显式标注的测试专用固定口令（仅 UAT 测试、非生产，清单不打印明文）；正式 UAT 前请设置该环境变量并重新生成。

