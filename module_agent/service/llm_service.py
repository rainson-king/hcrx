import json
from typing import Optional

from langchain_core.messages import SystemMessage, HumanMessage
from pydantic import Field, BaseModel

from module_agent.graph.nodes import get_prompt
from module_agent.llms.llm import get_llm_by_type
from module_agent.server.chat_request import RiskAbleModel, ContractRisk
from utils.log_util import logger


class ContractRiskModel(ContractRisk):
    status: Optional[str] = Field("待处理", description="风险处理状态")


class FyRiskTemp(RiskAbleModel):
    ai_risk_list: Optional[list[ContractRiskModel]] = Field(..., description="风险点")
    ai_risk_name: Optional[str] = Field(..., description="风险名称")


class FyRiskResult(BaseModel):
    reviews: Optional[list[FyRiskTemp]] = Field(..., description="风险详情")


async def llm_risk(risks: [dict], content: str) -> [FyRiskTemp]:
    llm = await get_llm_by_type("contract_risk")
    new_j = []
    for x in risks:
        if x['conclusion'] == "合规":
            continue
        new_j.append({
            "risk_level": x['risk_level'],
            "risk_analysis": x['risk_analysis'],
            "recommended_amendment": x['recommended_amendment']
        })
    if not new_j:
        return []
    prompt = await get_prompt("fy_contract_risk", risk_analysis=json.dumps(new_j, ensure_ascii=False, indent=2))
    logger.info(f"fy_contract_prompt:{prompt}")
    response: FyRiskResult = await (
        llm.with_structured_output(FyRiskResult, method='json_mode')
    ).ainvoke([SystemMessage(content=prompt), HumanMessage(content=content)])
    return response.reviews
