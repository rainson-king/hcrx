from typing import Dict, Any
from langchain_core.runnables import RunnableConfig

from module_muti_agent.agents.state import AgentState
from module_muti_agent.llms.llm import llm_doubao_seed  # 如路径不同自行调�?
from module_muti_agent.nlu.slot_filler import extract_slots
from module_muti_agent.utils.dialog_utils import (
    format_history_for_prompt,
    merge_extracted_slots,
)
from module_muti_agent.agents.financial_agent.nodes.shared import (
    missing_slots,
    need_confirm_company,
)


async def collect_info_node(state: AgentState, config: RunnableConfig) -> Dict:

    financial = getattr(state, "financial", {}) or {}
    slots = dict(financial.get("slots") or {})
    miss = missing_slots(slots)

    # 若理论上不应出现 miss，但为防御：无缺失则不做处理
    if not miss:
        return {}

    # 从最近一轮对话构造抽取上下文
    last_turn_history = format_history_for_prompt(state, max_turns=1)

    # 使用小模型抽槽位
    extracted_slots = await extract_slots(llm_doubao_seed, last_turn_history)

    merged, conflicts = merge_extracted_slots(slots, extracted_slots)

    print("[collect_info_node] before:", slots)
    print("[collect_info_node] extracted_slots:", extracted_slots)
    print("[collect_info_node] merged:", merged)

    new_financial = dict(financial)
    new_financial["slots"] = merged

    return {
        "financial": new_financial,
        "slot_conflicts": conflicts,
    }


def route_after_collect(state: AgentState) -> str:
    """
    collect_info_node 执行后的路由逻辑（给 graph.add_conditional_edges 用）�?
    - 如果现在有未确认的公司名 -> confirm_company
    - 否则如果还有缺失槽位 -> ask
    - 否则 -> review
    """
    slots = (state.financial["slots"] if getattr(state, "financial", None) else {}) or {}


    if missing_slots(slots):
        return "ask"

    return "review"
