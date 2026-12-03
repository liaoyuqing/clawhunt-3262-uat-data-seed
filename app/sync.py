"""把生成的数据推送到 S2-CRM。

主路径默认推给进程内接口桩，产出调用计数供测试断言；
CRM_MODE=live 时推给真实 S2-CRM 服务。
"""

from __future__ import annotations

from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.integrations.crm_client import CrmClient
from app.models import Contact, Lead, MemberCompany, Opportunity


def sync_to_crm(session: Session, client: CrmClient) -> dict[str, int]:
    """推送会员企业、联系人、线索、商机，返回各类型推送条数。"""

    counter = {"members": 0, "contacts": 0, "leads": 0, "opportunities": 0}

    companies = session.execute(select(MemberCompany).order_by(MemberCompany.code)).scalars().all()
    for company in companies:
        payload: dict[str, Any] = {
            "external_id": company.code,
            "name": company.name,
            "industry": company.industry,
            "lifecycle_stage": company.lifecycle_stage,
            "health_score": company.health_score,
            "annual_fee_cents": company.annual_fee_cents,
        }
        client.push_member(payload)
        counter["members"] += 1

    contacts = session.execute(select(Contact).order_by(Contact.id)).scalars().all()
    for contact in contacts:
        client.push_contact(
            {
                "external_id": contact.id,
                "name": contact.name,
                "job_title": contact.job_title,
                "mobile": contact.mobile,
            }
        )
        counter["contacts"] += 1

    leads = session.execute(select(Lead).order_by(Lead.code)).scalars().all()
    for lead in leads:
        client.push_lead(
            {
                "external_id": lead.code,
                "name": lead.name,
                "source": lead.source,
                "status": lead.status,
                "mobile": lead.mobile,
            }
        )
        counter["leads"] += 1

    opportunities = session.execute(select(Opportunity).order_by(Opportunity.code)).scalars().all()
    for opportunity in opportunities:
        client.push_opportunity(
            {
                "external_id": opportunity.code,
                "name": opportunity.name,
                "stage": opportunity.stage,
                "amount_cents": opportunity.amount_cents,
            }
        )
        counter["opportunities"] += 1

    return counter
