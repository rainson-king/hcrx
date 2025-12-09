# === FILE: [agents] report_agent\builder.py ===
from langgraph.graph import StateGraph, END
from module_muti_agent.agents.state import AgentState
from module_muti_agent.agents.report_agent.nodes import (
    preprocess_node,
    report_node,
    report_chat_node
)

def route_report_logic(state: AgentState) -> str:
    """
    判断是生成报告、聊天，还是因为有中断而直接停止
    """
    if state.agent_interrupt:
        return "end"

    report = getattr(state, "report", {}) or {}
    
    if report.get("generated") is True:
        return "report_chat"
        
    # 3. 否则去生成报告
    return "report_generate"

def _build_graph() -> StateGraph:
    graph = StateGraph(AgentState)

    graph.add_node("preprocess", preprocess_node)
    graph.add_node("report_generate", report_node)
    graph.add_node("report_chat", report_chat_node)

    graph.set_entry_point("preprocess")
    
    graph.add_conditional_edges(
        "preprocess",
        route_report_logic,
        {
            "report_generate": "report_generate",
            "report_chat": "report_chat",
            "end": END  
        }
    )
    graph.add_edge("report_generate", END)
    graph.add_edge("report_chat", END)

    return graph


def build_graph():
    base = _build_graph()
    return base.compile()