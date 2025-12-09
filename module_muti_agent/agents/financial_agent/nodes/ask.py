from typing import Dict, Any
from langchain_core.runnables import RunnableConfig

from module_muti_agent.agents.state import AgentState
from module_muti_agent.agents.financial_agent.prompts import NEXT_REPLY_PROMPT
from module_muti_agent.llms.llm import llm_deepseek_0324
from module_muti_agent.utils.dialog_utils import (
    format_history_for_prompt,
    build_history_messages_all,
)
from module_muti_agent.agents.financial_agent.nodes.shared import missing_slots, pick_next_question


async def ask_node(state: AgentState, config: RunnableConfig) -> Dict:
    """
    追问节点�?
    - 找出当前缺失槽位
    - 一次只针对第一个缺失槽位，生成“只问一件事”的问题
    - 本轮结束，等待用户回答（由外部再次调用图)
    """
    slots: Dict[str, Any] = (state.financial["slots"] if getattr(state, "financial", None) else {}) or {}
    miss = missing_slots(slots)

    if not miss:
        return {}

    next_question = pick_next_question(slots)

    # 上下文只取最近一轮，避免 prompt 太膨胀
    last_turn_history = format_history_for_prompt(state, max_turns=1)
    company_info_summary = state.company_info_summary
    prompt = NEXT_REPLY_PROMPT.format(
        card_info=slots if slots else "（暂无）",
        last_user_text=last_turn_history,
        next_question=next_question,
        company_info_summary = company_info_summary
    )

    messages = build_history_messages_all(state, prompt)
    ai = await llm_deepseek_0324.ainvoke(messages)

    text = ai.content.strip()

    return {
        "messages": [ai],
        "next_question": text,
    }


