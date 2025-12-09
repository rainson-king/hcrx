# === FILE: module_muti_agent/agents/company_context/nodes/confirm_company.py ===
from typing import Dict, Any
from langchain_core.messages import AIMessage
from langchain_core.runnables import RunnableConfig

from module_muti_agent.agents.state import AgentState
from module_muti_agent.schema.interrupt import AgentInterrupt, InterruptType

INTENT_ACTION_MAP = {
    "生成报告": "生成报告",
    "申请类": "申请融资业务",
    "资格类": "评估融资资格",
    "额度测算类": "测算贷款额度",
    "风险与复杂条件": "评估融资风险",
    "置换类": "办理转贷置换",
    "产品要素咨询": "咨询产品详情",
    "办理流程与材料": "查询办理流程",
    "方案对比": "对比融资方案",
    "default": "办理业务"
}

def _get_bind_text_by_intent(intent: str) -> str:
    """根据意图生成动态提示语"""
    action = INTENT_ACTION_MAP.get(intent)
    if not action:
        # 如果完全没匹配到，默认为办理业务
        action = INTENT_ACTION_MAP["default"]
    
    return f"您好，您先绑定一下需要{action}的企业吧！"

async def confirm_company_node(state: AgentState, config: RunnableConfig) -> Dict:


    print(state)
    company_name = (state.company_name or "").strip()
    if not company_name:
        # 兜底：兼容旧的 financial.slots
        slots = (state.financial["slots"] if getattr(state, "financial", None) else {}) or {}
        company_name = (slots.get("companyName") or "").strip()

    if not company_name:

        current_intent = state.current_intent or "default"
        text = _get_bind_text_by_intent(current_intent)
        
        interrupt = AgentInterrupt(
            type=InterruptType.SELECT_COMPANY,
            isAwait=True,
            payload={
                "message": text,
            }
        )

        return {
            "messages": [AIMessage(content=text)],
            "next_question": text,
            "agent_interrupt": interrupt,
        }

    return {}
