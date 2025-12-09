# === FILE: module_muti_agent/agents/financial_agent/nodes/nodes_tools.py ===
import json
from langchain_core.runnables import RunnableConfig
from typing import Dict, Any
from langchain_core.messages import AIMessage, ToolMessage

from module_muti_agent.agents.state import AgentState, FinancialState
from module_muti_agent.nlu.get_valuation_num import get_num
from module_muti_agent.utils.valuation_calc import calc_amount_range
from module_muti_agent.utils.recommend_products import recommend_products_by_range
from module_muti_agent.llms.llm import llm_deepseek_0324, llm_doubao_seed
from module_muti_agent.agents.financial_agent.nodes.shared import calc_amount


async def tool_node(state: AgentState, config: RunnableConfig) -> Dict:
    # financial 建议按 dict/TypedDict 方式取
    financial = getattr(state, "financial", {}) or {}
    messages = list(financial.get("tool_call_msg") or [])
    last = messages[-1] if messages else None

    slots = financial.get("slots", {})  # 不要直接 financial["slots"] 防止 KeyError

    agent_interrupt: Dict[str, Any] = {}

    if isinstance(last, AIMessage) and getattr(last, "tool_calls", None):
        for call in last.tool_calls:
            if call["name"] == "run_amount_estimation":

                data, res = await calc_amount(state)

                financial["amount_input"] = data
                financial["amount_result"] = res

                tool_content = json.dumps(
                    {
                        "amount_input": data,
                        "amount_result": res,
                    },
                    ensure_ascii=False,
                )

                messages.append(
                    ToolMessage(
                        content=tool_content,
                        name=call["name"],
                        tool_call_id=call["id"],
                    )
                )

            # 你后续如果开放 run_recommend_products，可以在这里设置 agent_interrupt

    return {
        "messages": messages,
        "financial": financial,
        "agent_interrupt": agent_interrupt,
    }
