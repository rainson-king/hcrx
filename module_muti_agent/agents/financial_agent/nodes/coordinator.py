from typing import Any, Dict

from langchain_core.runnables import RunnableConfig
from module_muti_agent.agents.state import AgentState
from module_muti_agent.agents.financial_agent.nodes.shared import (
    missing_slots,
    need_confirm_company,
    MAX_REVIEW_COUNT,
)

TARGET_FINANCIAL_INTENT = ["申请类", "资格类", "额度测算类", "风险与复杂条件", "置换类"]

def _get_slots(state: AgentState) -> Dict[str, Any]:
    """Read slots from state.financial; fallback to empty dict."""
    fin = getattr(state, "financial", {}) or {}
    if isinstance(fin, dict):
        return dict(fin.get("slots") or {})
    if hasattr(fin, "slots"):
        return dict(getattr(fin, "slots", {}) or {})
    return {}


async def coordinator_node(state: AgentState, config: RunnableConfig) -> Dict:
    if getattr(state, "done", False):
        return {"route": "general_chat"}

    slots = _get_slots(state)
    financial = getattr(state, "financial", {}) or {}

    if state.current_intent in TARGET_FINANCIAL_INTENT:
        
        # 3. 槽位不全，先 collect / ask
        if missing_slots(slots):
            return {"route": "collect"}

        # 4. 产品初筛
        has_matched = financial.get("candidate_products")
        if slots.get("companyEnriched") and not has_matched:
            return {"route": "product_match"}

        # 5. 产品 review 多轮
        is_matched = financial.get("product_matched", False)
        review_count = int(financial.get("review_count", 0) or 0)
        if not is_matched and review_count < MAX_REVIEW_COUNT:
            return {"route": "review"}

        return {"route": "general_chat"}

    return {"route": "general_chat"}
