# === FILE: [agents] report_agent\nodes\report.py ===
from __future__ import annotations

import time
import json
from typing import Dict, Any

from langchain_core.messages import AIMessage
from langchain_core.runnables import RunnableConfig

from utils.log_util import logger
from module_muti_agent.agents.state import AgentState
from module_muti_agent.schema.interrupt import AgentInterrupt, InterruptType
from module_agent.graph.financingagent.tools.reportServer import ReportCreateService

async def report_node(state: AgentState, config: RunnableConfig) -> Dict[str, Any]:
    """
    报告生成节点
    """
    report = getattr(state, "report", {}) or {}
    report_type = report.get("report_type") or "FINANCING_REPORT"

    session_id = config["configurable"].get("thread_id", "")
    user_id = state.user_id or ""
    token = state.token or ""
    company_code = state.company_code 

    company_info = getattr(state, "company_info", None) or {}
    company_name = company_info.get("name") or company_info.get("company_name") or (state.company_name or "该企业")

    interrupt = None

    try:
        # 2. 调用服务生成报告
        response = await ReportCreateService.generate_business_report_main(
            session_id=session_id,
            message_id="",          
            userId=user_id,
            companyName=company_name,
            companyCode=company_code,
            category=report_type,
            token=token
        )

        # 3. 解析 Response 对象
        response_body = json.loads(response.body)
        
        if response_body.get("code") == 200:
            # --- 成功情况 ---
            report_data = response_body.get("data", {})
            logger.info("[ReportNode] Report generated successfully.")
            
            interrupt = AgentInterrupt(
                type=InterruptType.SHOW_REPORT,
                isAwait=False,
                payload=report_data 
            )
        else:
            # --- 业务错误情况 ---
            error_msg = str(response_body.get('msg', ''))
            logger.error(f"[ReportNode] Service returned error: {error_msg}")

            # ✅ 新增逻辑：判断是否余额/次数不足
            if "用户可用报告数量不足" in error_msg:
                interrupt = AgentInterrupt(
                    type=InterruptType.RECHARGE,
                    isAwait=True,  # 充值通常需要等待用户操作
                    payload={
                        "message": "您好，您工商报告生成次数已经用完，请充值后使用。",
                        "type": report_type
                    }
                )
            else:
                # 其他错误，降级显示错误报告卡片
                report_data = {
                    "id": "",
                    "name": f"{company_name}-生成失败",
                    "type": report_type,
                    "content": {"error": error_msg or "报告生成失败"}
                }
                interrupt = AgentInterrupt(
                    type=InterruptType.SHOW_REPORT,
                    isAwait=False,
                    payload=report_data 
                )

    except Exception as e:
        logger.exception(f"[ReportNode] Exception generating report: {e}")
        # 异常兜底
        report_data = {
            "id": "",
            "name": "生成出错",
            "type": report_type,
            "content": {"error": "系统繁忙，请稍后重试"}
        }
        interrupt = AgentInterrupt(
            type=InterruptType.SHOW_REPORT,
            isAwait=False,
            payload=report_data 
        )
    
    new_report = dict(report)

    # ✅ 状态标记逻辑优化：
    # 如果是要求充值 (RECHARGE)，说明报告并未生成成功，且希望用户充值后重试
    # 因此这里将其 generated 设为 False (或保持原状)，防止流程流转到 chat 节点
    if interrupt and interrupt.type == InterruptType.RECHARGE:
        new_report["generated"] = False
    else:
        # 成功显示报告，或者显示了“生成失败卡片”，都视为本轮生成动作结束
        new_report["generated"] = True

    return {
        "report": new_report,
        "next_question": None, 
        "agent_interrupt": interrupt
    }