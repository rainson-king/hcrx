# module_muti_agent/agents/supervisor/builder.py
from __future__ import annotations

import os
from contextlib import asynccontextmanager
from typing import Any, Dict

from langgraph.graph import StateGraph, END
from langgraph.checkpoint.memory import MemorySaver
from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver

from module_muti_agent.agents.state import AgentState
from module_muti_agent.agents.supervisor.nodes import (
    preprocess_node,
    intent_node,
    general_chat_node,
    change_company_node,
    human_service_node,
    TARGET_FINANCIAL_INTENT,
    TARGET_REPORT_INTENT,
    TARGET_CHANGE_COMPANY_INTENT, 
    TARGET_HUMAN_INTENT, 
)

from module_muti_agent.agents.company_context.nodes.confirm_company import (
    confirm_company_node,
)
from module_muti_agent.agents.company_context.nodes.company_enrich import (
    company_enrich_node,
)
from module_muti_agent.agents.company_context.nodes.shared import (
    need_confirm_company_state,
)

from module_muti_agent.agents.financial_agent.builder import (
    _build_graph as build_financial_state_graph,
)

from module_muti_agent.agents.report_agent.builder import _build_graph as build_report_state_graph

# 预先构建好 financial_agent 的子图（作为一个 Runnable 使用）
# 注意：这里的子图本身不再单独管理 checkpoint，状态统一由最外层的 Supervisor saver 管理
_financial_subgraph = build_financial_state_graph().compile()
_report_subgraph = build_report_state_graph().compile()

def _route_with_company_guard(state: AgentState, origin) -> str:

    # 1) 还没确认公司（包含 None/False）→ 先走确认公司流程
    if state.company_confirmed is not True:
        return "company_confirm"
    
    # 2) 公司已确认，但还没富集信息 → 先做富集
    if _need_company_enrich_state(state):
        return "company_enrich"

    return origin


def _need_company_enrich_state(state: AgentState) -> bool:
    """
    判断当前是否需要做公司信息富集：
    - 已有 company_name
    - company_confirmed 为 True（已确认）
    - 尚未富集（companyEnriched 为 False）
    """
    if not state.company_name:
        return False
    if not state.company_confirmed:
        return False
    if getattr(state, "companyEnriched", False):
        return False
    return True


def _route_from_intent(state: AgentState) -> str:

    route = getattr(state, "route", None)
    intent = state.current_intent

    print("[route_from_intent] intent =", state.current_intent)
    print("[route_from_intent] company_name =", state.company_name)
    print("[route_from_intent] company_confirmed =", state.company_confirmed)

    if route == "change_company" or intent in TARGET_CHANGE_COMPANY_INTENT:
        return "change_company"
    
    if route == "human_service" or intent in TARGET_HUMAN_INTENT:
        return "human_service"

    if intent in TARGET_FINANCIAL_INTENT:
        return _route_with_company_guard(state, "financial")

    if intent in TARGET_REPORT_INTENT:
        return _route_with_company_guard(state, "report")
    
    return "general_chat"


def _route_after_company_enrich(state: AgentState) -> str:
    """
    company_enrich 执行后的路由逻辑：
    - 若已成功拿到公司信息且已确认 → 进入 financial_agent
    - 否则本轮结束
    """
    if state.company_info and state.company_confirmed:
        if state.current_intent in TARGET_REPORT_INTENT:
            return "report"
        return "financial"
    return "end"


def _build_graph() -> StateGraph:
    """
    构建 Supervisor LangGraph，仅负责：
    - preprocess：顶层预处理（包含 UI 反馈处理等）
    - intent：意图识别，决定走金融/闲聊/公司流
    - company_confirm：公司名确认 + 选择企业 UI
    - company_enrich：调用外部 API 富集公司信息
    - financial_agent：金融子图（额度测算 + 产品匹配 + review + 推荐）
    - general_chat：非金融意图的通用对话
    """
    graph = StateGraph(AgentState)

    # ===== 注册节点 =====
    # 顶层预处理（建议这里已经处理 ui_action_feedback 等）
    graph.add_node("preprocess", preprocess_node)

    # 意图识别
    graph.add_node("intent", intent_node)

    # 公司相关上下文
    graph.add_node("company_confirm", confirm_company_node)
    graph.add_node("company_enrich", company_enrich_node)
    graph.add_node("change_company", change_company_node)
    graph.add_node("human_service", human_service_node)


    # 金融子图（已编译好的 Runnable）
    graph.add_node("financial_agent", _financial_subgraph)
    graph.add_node("report_agent", _report_subgraph)



    # 顶层通用聊天
    graph.add_node("general_chat", general_chat_node)

    # ===== 图结构：入口及主干路由 =====
    # 入口：preprocess → intent
    graph.set_entry_point("preprocess")
    graph.add_edge("preprocess", "intent")

    # intent 节点后，根据意图 + 公司信息状态进行路由
    graph.add_conditional_edges(
        "intent",
        _route_from_intent,
        {
            "company_confirm": "company_confirm",
            "company_enrich": "company_enrich",
            "financial": "financial_agent",
            "report": "report_agent",
            "general_chat": "general_chat",
            "change_company": "change_company", 
            "human_service": "human_service"
        },
    )

    # company_confirm：
    # - 典型场景：弹出“选择企业” UI，让用户点选；
    # - 当前这轮只是出题/出卡片，不会立刻拿到反馈，因此跑完就结束本轮。
    graph.add_edge("company_confirm", END)

    # company_enrich：
    # - 如果富集成功（company_info + company_confirmed=True），同轮进入 financial_agent；
    # - 否则本轮结束，留待下一轮再处理。
    graph.add_conditional_edges(
        "company_enrich",
        _route_after_company_enrich,
        {
            "financial": "financial_agent",
            "report": "report_agent",
            "end": END,
        },
    )

    # financial_agent / general_chat 结束后，本轮对话结束
    graph.add_edge("financial_agent", END)
    graph.add_edge("general_chat", END)
    graph.add_edge("report_agent", END)
    graph.add_edge("change_company", END)
    graph.add_edge("human_service", END)

    return graph


def build_graph():
    """
    对外暴露的构建方法（内存版）：
    - 使用 MemorySaver，方便本地快速调试
    - Supervisor + financial_agent 子图共用一份内存检查点
    """
    base_graph = _build_graph()
    memory = MemorySaver()
    compiled = base_graph.compile(checkpointer=memory)
    return compiled


@asynccontextmanager
async def build_graph_with_postgres():
    """
    对外暴露的构建方法（Postgres 版）：
    - Supervisor + financial_agent 共用一个 AsyncPostgresSaver
    - 所有状态都落在一份 checkpoint 存储中（按 thread_id 维度）
    """
    base_graph = _build_graph()
    conn = os.getenv("CHECK_POINTER_DB")
    # print("[DEBUG] Supervisor CHECK_POINTER_DB =", conn)

    if conn:
        try:
            async with AsyncPostgresSaver.from_conn_string(conn) as saver:
                print("Supervisor AsyncPostgresSaver 初始化成功")
                compiled = base_graph.compile(checkpointer=saver)
                yield compiled
                print("[DEBUG] ✅ Supervisor AsyncPostgresSaver 已正常关闭")
                return
        except Exception as e:
            print(
                f"[DEBUG] ❌ Supervisor AsyncPostgresSaver 初始化失败，将回退到 MemorySaver: {e}"
            )

    # fallback: MemorySaver
    memory = MemorySaver()
    print("[DEBUG] ▶️ Supervisor 使用 MemorySaver 作为检查点后端")
    compiled = base_graph.compile(checkpointer=memory)
    yield compiled
