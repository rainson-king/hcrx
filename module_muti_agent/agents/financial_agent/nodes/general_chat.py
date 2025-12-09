
import json
from typing import Dict, Any
from langchain_core.runnables import RunnableConfig

from module_muti_agent.agents.state import AgentState
from module_muti_agent.agents.financial_agent.prompts.general_chat import GENERAL_CHAT_PROMPT
from module_muti_agent.llms.llm import llm_deepseek_0324, llm_doubao_seed 
from module_muti_agent.agents.financial_agent.tools.tools_amount import run_amount_estimation
from module_muti_agent.utils.dialog_utils import (
    format_history_for_prompt,
    build_history_messages_all,
)


async def general_chat_node(state: AgentState, config: RunnableConfig) -> Dict:
    """
    通用对话节点（兜底 + 估值测算整合版）
    能够进行闲聊，也能根据上下文决定是否调用 run_amount_estimation 工具。
    """
    financial = getattr(state, "financial", {}) or {}
    slots = financial.get("slots", {})
    amount_result = financial.get("amount_result", "尚未测算")

    # 1. 准备上下文数据
    # 简单的格式化一下 slots，方便 LLM 阅读
    slots_str = json.dumps(slots, ensure_ascii=False) if slots else "暂无详细数据"
    company_summary = state.company_info_summary or "暂无企业摘要"
    
    # 获取最近的用户发言
    last_turn_history = format_history_for_prompt(state, max_turns=1)

    # TODO
    # 增加加入已经推荐的信息
    
    prompt_text = GENERAL_CHAT_PROMPT.format(
        company_info_summary=company_summary,
        slots_info=slots_str,
        amount_result=amount_result,
        last_user_text=last_turn_history
    )

    # 3. 绑定工具
    # 注意：这里我们绑定工具，LLM 会自己决定是用工具还是直接说话
    tools = [run_amount_estimation]
    # 建议使用支持 Tool Call 较好的模型，如 deepseek 或 doubao-pro
    llm_with_tools = llm_deepseek_0324.bind_tools(tools)

    # 4. 调用模型
    messages = build_history_messages_all(state, prompt_text)
    ai_message = await llm_with_tools.ainvoke(messages)

    # 5. 更新状态
    # 注意：这里我们把 tool_call_msg 塞回去，或者直接返回 messages 让 LangGraph 自动追加
    # 为了适配你的 tool_node 逻辑，我们可能需要维护 tool_call_msg
    
    new_financial = dict(financial)
    
    # 如果 LLM 决定调用工具，记录下来（兼容你之前的逻辑）
    if ai_message.tool_calls:
        tool_msgs = list(new_financial.get("tool_call_msg") or [])
        tool_msgs.append(ai_message)
        new_financial["tool_call_msg"] = tool_msgs

    return {
        "messages": [ai_message], # LangGraph 会自动把这个 AIMessage 加到历史记录里
        "financial": new_financial,
        # 如果不是调用工具，这就作为最终回复
        "next_question": ai_message.content if not ai_message.tool_calls else None
    }