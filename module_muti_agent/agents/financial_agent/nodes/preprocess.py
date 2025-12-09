# === FILE: module_muti_agent/agents/financial_agent/nodes/preprocess.py ===
from typing import Dict, Any
from langchain_core.runnables import RunnableConfig
from module_muti_agent.agents.state import AgentState
from module_muti_agent.utils.ui_actions import apply_interrupt_feedback

from module_muti_agent.utils.dialog_utils import (
    format_history_for_prompt,
    merge_extracted_slots,
    build_history_messages_all,
    get_last_ai_content,
)


async def preprocess_node(state: AgentState, config: RunnableConfig) -> Dict:

    # ✅ 这里已经是新的 interrupt 结构
    updated = apply_interrupt_feedback(state)

    financial = getattr(updated, "financial", {}) or {}
    slots = dict(financial["slots"] or {})
    messages = list(getattr(updated, "messages", []) or [])

    # 临时代替前端反馈（你之前写死的逻辑）
    # last_mes = get_last_ai_content(state)
    # if "在列表中点选对应的一家" in last_mes:
    #     slots["companyName"] = "华城瑞讯（北京）信息科技有限公司"
    #     slots["companyConfirmed"] = True

    needCompanyEnrich = updated.needCompanyEnrich
    if (
        slots.get("companyName")
        and slots.get("companyConfirmed") is True
        and not slots.get("companyEnriched")
    ):
        needCompanyEnrich = True

    new_financial = dict(financial)
    new_financial["slots"] = slots

    return {
        "financial": new_financial,
        "messages": messages,
        "needCompanyEnrich": needCompanyEnrich,
        "agent_interrupt": getattr(updated, "agent_interrupt", None),
        "agent_interrupt_feedback": getattr(updated, "agent_interrupt_feedback", None),
    }
