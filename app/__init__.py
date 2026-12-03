"""会员空间平台 · UAT 测试数据准备工具。

本包提供确定性（固定随机种子）测试数据生成、逐表行数与摘要哈希校验、
各岗位测试账号清单输出，以及 S2-CRM 接口桩与真实客户端的统一契约。

模块划分：
- app.config       运行配置（连接串与凭据只从环境变量读取）
- app.db           引擎与会话工厂（主路径 SQLite 内存库，可切 PostgreSQL 16）
- app.models       业务表模型
- app.naming       虚构语料池与确定性命名生成
- app.roles        岗位目录
- app.generator    数据集生成器
- app.digest       逐表摘要哈希与行数统计
- app.accounts     各岗位测试账号清单
- app.integrations S2-CRM 接口桩与真实客户端
- app.cli          命令行入口
"""

__version__ = "1.0.0"
