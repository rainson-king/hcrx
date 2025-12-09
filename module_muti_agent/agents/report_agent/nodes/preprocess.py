# === FILE: [agents] report_agent\nodes\preprocess.py ===
from __future__ import annotations

from typing import Any, Dict

from langchain_core.runnables import RunnableConfig

from module_muti_agent.agents.state import AgentState
from module_muti_agent.utils.dialog_utils import get_last_user_content
from module_muti_agent.schema.interrupt import AgentInterrupt, InterruptType

async def preprocess_node(state: AgentState, config: RunnableConfig) -> Dict[str, Any]:
    """
    report_agent 预处理节点：
    1. 处理 UI 反馈（COMMAND: CONTINUE），重置生成状态。
    2. 确定报告类型（默认工商报告）。
    3. 如果报告已生成 (generated=True)，直接使用当前 state 中的 companyName 触发确认中断 (IS_AUTO_CONTINUE)。
    """
    report = getattr(state, "report", {}) or {}
    report_type = report.get("report_type")

    # 1) 处理 Feedback：如果接收到前端确认继续的指令，重置 generated 状态
    feedback = getattr(state, "agent_interrupt_feedback", None) or {}
    if isinstance(feedback, dict) and feedback.get("type") == "COMMAND":
        command = feedback.get("command")
        if command == "CONTINUE":
            # 用户在弹窗点了“是”，重置状态以便重新生成
            report["generated"] = False
            
        payload = feedback.get("payload") or {}
        cmd_report_type = payload.get("report_type")
        if cmd_report_type:
            report_type = cmd_report_type
            
    # 2) 确定报告类型（默认兜底：企业工商报告）
    if not report_type:
        last_user_content = get_last_user_content(state) or ""
        if "工商" in last_user_content:
            report_type = "企业工商报告" # 对应 API: FINANCING_BUSINESS_REPORT
        else:
            # 默认都是企业工商报告
            report_type = "企业工商报告"

    report["report_type"] = report_type
    
    # 3) 拦截逻辑：如果报告已生成 (generated=True)，且未收到 CONTINUE 指令
    # 直接使用当前 state.company_name 询问用户是否继续查询该企业
    if report.get("generated") is True:
        current_company_name = state.company_name
        user_text = get_last_user_content(state) or ""

        # 只有当有绑定的企业名时才触发
        if current_company_name:
            interrupt = AgentInterrupt(
                type=InterruptType.IS_AUTO_CONTINUE,
                isAwait=True,
                payload={
                    "message": f"您是否继续查询 {current_company_name} 企业的{report_type}吗?",
                    "referenceMessage": user_text,
                    "companyName": current_company_name
                }
            )
            return {
                "report": report,
                "agent_interrupt": interrupt,
                "next_question": None # 清空下一问，等待用户操作
            }

    print(f"[ReportPreprocess] report_type={report_type}, generated={report.get('generated')}")
    
    return {
        "report": report,
    }