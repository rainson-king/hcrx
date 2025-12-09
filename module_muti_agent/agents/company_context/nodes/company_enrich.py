from typing import Dict, Any
from langchain_core.messages import AIMessage
from langchain_core.runnables import RunnableConfig

from module_muti_agent.agents.state import AgentState
from module_muti_agent.utils.api_get_company_info import (
    async_get_company_baseinfo,
)

async def company_enrich_node(state: AgentState, config: RunnableConfig) -> Dict:
    financial = getattr(state, "financial", {}) or {}
    slots = dict(financial.get("slots") or {})

    # ✅ 用 snake_case

    
    
    company_name = state.company_name
    confirmed = state.company_confirmed

    print(slots)
    print(company_name)
    if not (company_name and confirmed is True):
        return {}

    if slots.get("companyEnriched"):
        return {}

    data, industry, summary = await async_get_company_baseinfo(company_name)
    if industry:
        slots["companyIndustry"] = industry
    slots["companyEnriched"] = True

    new_financial = dict(financial)
    new_financial["slots"] = slots

    print(new_financial)
    return {
        "financial": new_financial,
        "companyEnriched": True,
        "needCompanyEnrich": False,
        "company_info": data,
        "company_info_summary": summary,
    }
