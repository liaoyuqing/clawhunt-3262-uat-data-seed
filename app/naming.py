"""虚构语料池与确定性命名生成器。

本模块是全仓库唯一产生人名、企业名、手机号、邮箱、统一社会信用代码的地方，
取值全部来自下面的固定词表与确定性算法，不读取任何外部数据集，因此不含真实个人信息。

手机号约定：一律使用显式 "TEST-" 前缀 + 8 位流水（如 TEST-00000001）。
这不是任何运营商号段，也不对应任何真实用户，纯属 UAT 测试标记值；
README 与交付正文均注明「合成测试号，不对应任何真实用户」。
"""

from __future__ import annotations

import hashlib
import random

# 合成测试号：显式 TEST- 前缀 + 8 位流水，非真实号段
PHONE_PREFIX = "TEST-"
PHONE_SERIAL_WIDTH = 8
PHONE_DIGITS = 8
PERSON_NAME_MARKER = "UAT-"
COMPANY_NAME_MARKER = "（虚构）"
EMAIL_DOMAIN = "uat.example.invalid"
CREDIT_CODE_PREFIX = "UAT"
CREDIT_CODE_LENGTH = 18

SURNAMES: tuple[str, ...] = (
    "张", "王", "李", "赵", "陈", "林", "周", "吴", "郑", "孙",
    "钱", "许",
)
GIVEN_NAMES: tuple[str, ...] = (
    "云帆", "星野", "予安", "沐言", "岚清", "知远",
    "书禾", "南初", "秋白", "望舒", "静川", "怀瑾",
)
BRAND_STEMS: tuple[str, ...] = (
    "星桥", "云砚", "桦屿", "青柏", "沅昇", "松野",
    "澜舟", "皓川", "砺石", "麦浪", "栖霞", "沐阳",
)
INDUSTRY_TERMS: tuple[str, ...] = (
    "智能制造", "新能源", "企业服务", "生物医药", "数字文创",
    "跨境电商", "食品供应链", "环保科技", "信息技术", "汽车零部件",
)
COMPANY_SUFFIXES: tuple[str, ...] = (
    "有限公司", "科技有限公司", "咨询有限公司", "贸易有限公司", "实业有限公司",
)
JOB_TITLES: tuple[str, ...] = (
    "创始人", "总经理", "运营负责人", "采购经理", "行政主管",
    "财务负责人", "市场总监", "技术负责人",
)
DECISION_ROLES: tuple[str, ...] = ("决策人", "使用者", "影响者", "信息提供者")
LEAD_SOURCES: tuple[str, ...] = (
    "官网表单", "小程序报名", "活动现场", "老会员转介绍",
    "电话咨询", "园区走访", "线上直播",
)
LEAD_INTENTS: tuple[str, ...] = (
    "办理会员", "承租场地", "参加活动", "供需对接", "参观考察",
)
LEAD_STATUSES: tuple[str, ...] = ("新建", "跟进中", "已转商机", "已关闭")
OPPORTUNITY_STAGES: tuple[str, ...] = (
    "初步接触", "需求确认", "方案报价", "商务谈判", "已签约", "已输单",
)
OPPORTUNITY_THEMES: tuple[str, ...] = (
    "场地承租扩展", "供应链对接", "联合活动", "会员权益升级", "展会共建",
)
EVENT_TYPES: tuple[str, ...] = (
    "会员闭门会", "产业对接日", "主题沙龙", "专题培训", "项目路演", "新会员答谢会",
)
EVENT_STATUSES: tuple[str, ...] = ("筹备中", "报名中", "已结束")
SUPPLY_KINDS: tuple[str, ...] = ("supply", "demand")
SUPPLY_CATEGORIES: tuple[str, ...] = (
    "办公场地", "活动服务", "财税咨询", "人力资源",
    "IT 运维", "物料供应", "物流仓储", "设计服务",
)
SUPPLY_UNITS: tuple[str, ...] = ("个", "项", "次", "天", "平方米")
SUPPLY_STATUSES: tuple[str, ...] = ("开放中", "已匹配", "已下架")
LEASE_STATUSES: tuple[str, ...] = ("生效中", "即将到期", "已到期", "已退租")
LIFECYCLE_STAGES: tuple[tuple[str, str], ...] = (
    ("prospect", "潜在会员"),
    ("signed", "已签约"),
    ("growing", "成长中"),
    ("at_risk", "风险关注"),
    ("churned", "已流失"),
)
LIFECYCLE_NAMES: dict[str, str] = dict(LIFECYCLE_STAGES)
HEALTH_BANDS: tuple[tuple[int, str], ...] = (
    (80, "优"),
    (65, "良"),
    (50, "中"),
    (0, "弱"),
)


def rng_for(seed: int, key: str) -> random.Random:
    """按 seed 与用途派生独立随机源，避免各表互相干扰且跨版本稳定。"""

    digest = hashlib.sha256(f"{seed}:{key}".encode("utf-8")).hexdigest()
    return random.Random(int(digest[:16], 16))


def phone_for_serial(serial: int) -> str:
    """按流水号生成合成测试号（TEST- 前缀 + 8 位流水，非真实号段）。"""

    if serial < 1 or serial > 99999999:
        raise ValueError("合成测试号流水号必须在 1 - 99999999 之间，当前值: %d" % serial)
    return "%s%0*d" % (PHONE_PREFIX, PHONE_DIGITS, serial)


def is_synthetic_phone(value: str) -> bool:
    """判断是否为本项目合成的 TEST- 测试号（非真实号段）。"""

    if not value.startswith(PHONE_PREFIX):
        return False
    tail = value[len(PHONE_PREFIX):]
    return tail.isdigit() and len(tail) == PHONE_DIGITS


def person_name(rng: random.Random) -> str:
    """生成带 UAT 前缀的合成人名。"""

    return PERSON_NAME_MARKER + rng.choice(SURNAMES) + rng.choice(GIVEN_NAMES)


def company_name(rng: random.Random) -> str:
    """生成带虚构标记的合成企业名。"""

    return rng.choice(BRAND_STEMS) + rng.choice(INDUSTRY_TERMS) + COMPANY_NAME_MARKER + rng.choice(COMPANY_SUFFIXES)


def email_for(local: str) -> str:
    """生成保留域名邮箱（RFC 2606 保留域，无法路由到真实邮箱）。"""

    return "%s@%s" % (local, EMAIL_DOMAIN)


def credit_code_for(index: int) -> str:
    """生成合成统一社会信用代码（UAT 前缀，长度 18）。"""

    code = "%s%08dMA%05d" % (CREDIT_CODE_PREFIX, 91000000 + index, index)
    assert len(code) == CREDIT_CODE_LENGTH
    return code


def health_band(score: int) -> str:
    """按健康分给出档位标签。"""

    for threshold, label in HEALTH_BANDS:
        if score >= threshold:
            return label
    return HEALTH_BANDS[-1][1]
