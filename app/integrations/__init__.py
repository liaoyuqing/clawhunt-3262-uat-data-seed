"""S2-CRM 对接层。

本单依赖 S2-CRM（CRM 核心对象）。主路径默认走内置接口桩（stub），
保证全离线可跑通；把 CRM_MODE 置为 live 并提供 CRM_API_BASE_URL / CRM_API_TOKEN
即可切到真实服务，调用契约保持一致。

接口对接点（README 有同一份说明）：
- POST {base}/api/v1/crm/members            会员企业主数据写入
- POST {base}/api/v1/crm/contacts            联系人写入
- POST {base}/api/v1/crm/leads               线索写入
- POST {base}/api/v1/crm/opportunities       商机写入
- GET  {base}/api/v1/crm/members/{external_id}  按外部主键回读校验
"""

from app.integrations.crm_client import (
    CrmClient,
    CrmClientError,
    CrmStubClient,
    LiveCrmClient,
    build_client,
)

__all__ = [
    "CrmClient",
    "CrmClientError",
    "CrmStubClient",
    "LiveCrmClient",
    "build_client",
]
