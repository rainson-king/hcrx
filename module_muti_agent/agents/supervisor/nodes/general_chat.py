from typing import Dict, Any
from langchain_core.runnables import RunnableConfig

from module_muti_agent.agents.state import AgentState
from module_muti_agent.agents.supervisor.prompts import GENERAL_CHAT_NEXT_REPLY_PROMPT
from module_muti_agent.llms.llm import llm_deepseek_0324
from module_muti_agent.utils.dialog_utils import (
    format_history_for_prompt,
    build_history_messages_all,
)
from module_muti_agent.agents.financial_agent.nodes.shared import missing_slots, pick_next_question

async def general_chat_node(state: AgentState, config: RunnableConfig) -> Dict:
    """
    通用聊天节点

    """
    slots: Dict[str, Any] = (state.financial["slots"] if getattr(state, "financial", None) else {}) or {}

    # 上下文只取最近一轮，避免 prompt 太膨胀
    last_turn_history = format_history_for_prompt(state, max_turns=1)

    prompt = GENERAL_CHAT_NEXT_REPLY_PROMPT.format(
        last_user_text=last_turn_history,
    )

    messages = build_history_messages_all(state, prompt)
    ai = await llm_deepseek_0324.ainvoke(messages)

    text = ai.content.strip()

    return {
        "messages": [ai],
        "next_question": text,
    }


