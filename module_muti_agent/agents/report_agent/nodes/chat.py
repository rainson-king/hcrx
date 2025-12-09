from typing import Dict, Any
from langchain_core.runnables import RunnableConfig
from module_muti_agent.agents.state import AgentState
from module_muti_agent.llms.llm import llm_deepseek_0324
from module_muti_agent.utils.dialog_utils import (
    format_history_for_prompt,
    build_history_messages_all,
)

# 简单的报告问答 Prompt
REPORT_CHAT_PROMPT = """
你是“企小叮”的专业商业分析师。
用户刚刚获取了企业【{company_name}】的{report_type_name}。

【企业摘要信息】
{company_summary}

【当前状态】
报告已生成完毕。用户现在可能会针对报告内容提问，或者询问企业经营、工商变更、融资能力等相关问题。

【用户最新的一句话】
{last_user_text}

请基于上述背景，以专业、客观但口语化的顾问语气回答用户。
如果用户的问题超出了当前信息范围，可以引导用户关注报告中的具体章节，或者建议转人工咨询。
不要重复生成报告，只负责解读和答疑。
"""

async def report_chat_node(state: AgentState, config: RunnableConfig) -> Dict:
    """
    报告生成后的兜底聊天节点
    """
    report = getattr(state, "report", {}) or {}
    report_type = report.get("report_type", "未知类型")
    
    company_name = state.company_name or "该企业"
    company_summary = state.company_info_summary or "暂无详细摘要"
    
    # 简单的类型名映射
    type_name_map = {
        "FINANCING_BUSINESS_REPORT": "工商信息分析报告",
        "FINANCING_REPORT": "融资能力评估报告"
    }
    report_type_name = type_name_map.get(report_type, "企业分析报告")

    last_turn_history = format_history_for_prompt(state, max_turns=1)

    prompt = REPORT_CHAT_PROMPT.format(
        company_name=company_name,
        report_type_name=report_type_name,
        company_summary=company_summary,
        last_user_text=last_turn_history
    )

    messages = build_history_messages_all(state, prompt)
    ai = await llm_deepseek_0324.ainvoke(messages)

    return {
        "messages": [ai],
        "next_question": ai.content
    }