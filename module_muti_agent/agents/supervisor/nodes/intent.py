from typing import Any, Dict

from langchain_core.runnables import RunnableConfig

from module_muti_agent.agents.state import AgentState
from module_muti_agent.nlu.intent import detect_intent
from module_muti_agent.llms.llm import llm_doubao_seed
from module_muti_agent.utils.dialog_utils import (
    format_history_for_prompt, get_last_user_content
)

TARGET_FINANCIAL_INTENT = ["申请类", "资格类", "额度测算类", "风险与复杂条件", "置换类"]
TARGET_REPORT_INTENT = ["生成报告"]
TARGET_CHANGE_COMPANY_INTENT = ["更换企业"]
TARGET_HUMAN_INTENT = ["转人工"]

# {
#   "sessionId": "cb3ae694c10211f0a1037221f16a89a2",
#   "userId": "7fad88a8b46411f0b06c922ec3b2741e",
#   "agentName": "report_agent",   // 这个只是前端用来区分 UI，后端目前可以忽略
#   "message": {
#     "type": "COMMAND",
#     "command": "CONTINUE",
#     "payload": {
#       "target_agent": "report_agent",              // ✅ 关键字段：告诉 intent_node 要路由到 report
#       "report_type": "FINANCING_REPORT"           // ✅ 可选：告诉 report_agent 具体生成哪类报告
#     }
#   }
# }

async def intent_node(state: AgentState, config: RunnableConfig) -> Dict[str, Any]:
    """
    Supervisor 意图识别节点：
    - 调用通用意图识别，写入 current_intent / current_intent_conf
    - 如果意图为“申请贷款”，则在 route 字段上标记为 'financial'
    """
    feedback = getattr(state, "agent_interrupt_feedback", None) or {}
    if isinstance(feedback, dict) and feedback.get("type") == "COMMAND":
        command = feedback.get("command")
        payload = feedback.get("payload") or {}

        if command == "CONTINUE":
            final_intent = state.current_intent or ""
            route: str | None = None
            if final_intent in TARGET_FINANCIAL_INTENT:
                route = "financial"
            elif final_intent in TARGET_REPORT_INTENT:
                route = "report"

            return {
                "current_intent": final_intent,
                "current_intent_conf": 1.0, 
                "route": route,
                "intent_substates": getattr(state, "intent_substates", {}) or {}
            }

    current_intent = state.current_intent or ""
    history_message = format_history_for_prompt(state)

    data = await detect_intent(llm_doubao_seed, history_message, current_intent)

    final_intent = data.get("final_intent") or ""
    confidence = float(data.get("confidence") or 0.0)

    route: str | None = None

    if final_intent in TARGET_FINANCIAL_INTENT:
        route = "financial"
    elif final_intent in TARGET_REPORT_INTENT:
        route = "report"
    elif final_intent in TARGET_CHANGE_COMPANY_INTENT:
        route = "change_company"
    elif final_intent in TARGET_HUMAN_INTENT:
        route = "human_service"
    else:
        route = "general_chat"

    # 将完整的意图识别结果写入 intent_substates，方便 API 直接返回
    old_substates = getattr(state, "intent_substates", {}) or {}
    new_substates = dict(old_substates)
    new_substates["supervisor_intent"] = data

    last_user_content = get_last_user_content(state)
    if "报告" in last_user_content:
        final_intent = "生成报告"

    return {
        "current_intent": final_intent,
        "current_intent_conf": confidence,
        "route": route,
        "intent_substates": new_substates,
        "agent_interrupt_feedback": None 
    }

