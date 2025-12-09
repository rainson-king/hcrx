from typing import List

from langchain.schema import HumanMessage, SystemMessage
from pydantic import BaseModel, Field

from module_agent.graph.nodes import get_prompt
from module_agent.llms.llm import get_llm_by_type
from module_agent.prose.graph.state import ProseState
from module_agent.server.chat_request import ContractRisk
from utils.log_util import logger
from config.env import LangfuseConfig
from langfuse import Langfuse, get_client
from langfuse.langchain import CallbackHandler

# langfuse = Langfuse(
#     secret_key=LangfuseConfig.LANGFUSE_SECRET_KEY,
#     public_key=LangfuseConfig.LANGFUSE_PUBLIC_KEY,
#     host=LangfuseConfig.LANGFUSE_BASE_URL
# )
#
# langfuse_handler = CallbackHandler()


class ContractReviewResult(BaseModel):
    """
    合同审查结果模型，包含风险分析及修改建议
    """
    id: int = Field(..., description="审查ID")
    risk_name: str = Field(..., description="风险名称")
    risks: List[ContractRisk] = Field(
        ..., description="合同审查风险列表"
    )


class ContractReviewNode(BaseModel):
    reviews: List[ContractReviewResult] = Field(..., description="所有风险列表")


async def prose_contract_check_node(state: ProseState):
    logger.info("Generating prose contract_check content...")
    model = await get_llm_by_type("contract_check")
    prompt = await get_prompt("prose_contract_check", risk_list=state['risks'], review_degree=state['review_degree'],
                              review_stance=state['review_stance'])
    human_prompt = await get_prompt(
        "prose_contract_check_human",
        f"待审查的合同: {state['content']}, 我要求的审查的力度为: {state['review_degree']}, 我偏向的审查立场为：{state['review_stance']}",
        risk_list=state['risks'], content=state['content'], state=state)
    logger.info(f"human_prompt: {human_prompt}")
    prose_content = await model.with_structured_output(
        ContractReviewNode, method='json_mode'
    ).ainvoke(
        [SystemMessage(content=prompt), HumanMessage(content=human_prompt)]

    )
    logger.info(f"prose_content: {prose_content}")
    return {"output": prose_content.reviews}
