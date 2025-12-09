# === FILE: module_muti_agent/agents/supervisor/nodes/preprocess.py ===
from typing import Any, Dict

from langchain_core.runnables import RunnableConfig
from module_muti_agent.agents.state import AgentState
from module_muti_agent.utils.ui_actions import apply_interrupt_feedback


async def preprocess_node(state: AgentState, config: RunnableConfig) -> Dict[str, Any]:
    updated = apply_interrupt_feedback(state)

    financial = getattr(updated, "financial", state.financial)
    slots = (financial.get("slots") or {}) if isinstance(financial, dict) else {}

    company_name = getattr(updated, "company_name", None)
    company_confirmed = getattr(updated, "company_confirmed", None)

    # ✅ 从 slots 回填到顶层（只在顶层还没值时）
    if not company_name and slots.get("companyName"):
        company_name = slots["companyName"]

    if company_confirmed is None and "companyConfirmed" in slots:
        company_confirmed = bool(slots["companyConfirmed"])

    return {
        "messages": list(getattr(updated, "messages", []) or []),
        "agent_interrupt": getattr(updated, "agent_interrupt", None),
        "agent_interrupt_feedback": getattr(updated, "agent_interrupt_feedback", None),
        # 顶层公司信息
        "company_name": company_name,
        "company_confirmed": company_confirmed,
        "company_info": getattr(updated, "company_info", None),
        "company_info_summary": getattr(updated, "company_info_summary", None),
        "financial": financial,
    }
