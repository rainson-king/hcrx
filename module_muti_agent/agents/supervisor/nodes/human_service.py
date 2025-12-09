from typing import Dict, Any
from langchain_core.runnables import RunnableConfig
from module_muti_agent.agents.state import AgentState
from langchain_core.messages import AIMessage
from module_muti_agent.schema.interrupt import AgentInterrupt, InterruptType


async def human_service_node(state: AgentState, config: RunnableConfig) -> Dict:
    """
    处理【转人工】意图
    """
    func_state = state.functional_state or {}
    is_shown = func_state.get("human_service_shown", False)

    if is_shown:
        text = "已为您联系人工顾问，请点击卡片查看详情。"
        return {
            "messages": [AIMessage(content=text)],
            "next_question": text
        }

    # 构造前端要求的结构: type="SHOW_CARD", payload={"type": "HUMAN_SERVICE_LIST_CARD"}
    interrupt = AgentInterrupt(
        type=InterruptType.SHOW_CARD,
        isAwait=False, # 通常弹卡片不需要 await，看你具体前端逻辑
        payload={
            "type": "HUMAN_SERVICE_LIST_CARD"
        }
    )

    return {
        "agent_interrupt": interrupt,
        "next_question": None
    }