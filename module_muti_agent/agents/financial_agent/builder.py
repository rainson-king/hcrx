from __future__ import annotations

import os
from contextlib import asynccontextmanager
from typing import Any, Dict, Union

from langgraph.graph import StateGraph, END
from langgraph.checkpoint.memory import MemorySaver
from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver
from langfuse import Langfuse
from langfuse.langchain import CallbackHandler
from langchain_core.messages import HumanMessage, AIMessage, SystemMessage, BaseMessage
from config.env import LangfuseConfig

from module_muti_agent.agents.state import AgentState, FinancialState
from module_muti_agent.agents.financial_agent.nodes import (
    preprocess_node,
    coordinator_node,
    collect_info_node,
    route_after_collect,
    ask_node,
    review_node,
    general_chat_node,
    tool_node,
    product_match_node,
    recommend_node
)

# LangGraph / LangChain 回调用这个 handler
langfuse = Langfuse(
    secret_key=LangfuseConfig.LANGFUSE_SECRET_KEY,
    public_key=LangfuseConfig.LANGFUSE_PUBLIC_KEY,
    host=LangfuseConfig.LANGFUSE_BASE_URL,
)

langfuse_handler = CallbackHandler()


def log_node(name, fn):
    async def _wrapped(state, config):
        print(f"→ [start] {name}")
        out = await fn(state, config)
        # 常见有用的信息：
        if isinstance(out, dict):
            route = out.get("route")
            ui = bool(out.get("ui_action"))
        else:
            route = None
            ui = False
        print(f"✓ [end]   {name} route={route} ui_action={ui}")
        return out

    return _wrapped

def _build_graph() -> StateGraph:
    graph = StateGraph(AgentState)
    # —— 注册节点 ——
    graph.add_node("preprocess", log_node("preprocess", preprocess_node))
    graph.add_node("coordinator", log_node("coordinator", coordinator_node))
    graph.add_node("collect", log_node("collect", collect_info_node))
    graph.add_node("ask", log_node("ask", ask_node))
    graph.add_node("review", log_node("review", review_node))
    graph.add_node("recommend", log_node("recommend", recommend_node))

    # ✅ 新增：产品初筛节点
    graph.add_node("product_match", log_node("product_match", product_match_node))

    # 通用聊天 & 工具节点
    graph.add_node("general_chat", log_node("general_chat", general_chat_node))
    graph.add_node("tool_exec", log_node("tool_exec", tool_node))

    # —— 入口 —— 
    graph.set_entry_point("preprocess")
    graph.add_edge("preprocess", "coordinator")

    # 1. Coordinator 路由
    def route_from_coordinator(state: AgentState) -> str:
        # route 由 coordinator_node 决定，这里只是做兜底映射
        route = getattr(state, "route", None)
        if isinstance(state, dict):
            route = state.get("route")

        # 原来打算去 valuation 的，统一先走 general_chat（你之前的兜底）
        if route == "valuation":
            return "general_chat"

        return route or "general_chat"

    graph.add_conditional_edges(
        "coordinator",
        route_from_coordinator,
        {
            "product_match": "product_match",   # ✅ 补上 product_match
            "collect": "collect",
            "review": "review",                 # ✅ review 完全由 coordinator 调度，多轮复用
            "recommend": "recommend",
            "general_chat": "general_chat",
            "end": END,
        },
    )

    # 2. General Chat 的 ReAct 循环逻辑（保持不变）
    def route_after_chat(state: AgentState) -> str:
        last_msg = state.messages[-1]
        if hasattr(last_msg, "tool_calls") and last_msg.tool_calls:
            return "tool_exec"
        return "end"

    graph.add_conditional_edges(
        "general_chat",
        route_after_chat,
        {
            "tool_exec": "tool_exec",
            "end": END,
        },
    )

    graph.add_edge("tool_exec", "general_chat")

    # ✅ collect 完成后，不再直接跳 review，而是交回 coordinator：
    #    - 第一次：coordinator 会根据 slots / review_count 等路由到 review
    #    - 后续：每轮用户补充信息后，又会被 coordinator 路回 review，实现“多轮 review”
    graph.add_conditional_edges(
        "collect",
        route_after_collect,
        {
            "ask": "ask",
            "review": "coordinator",    # ⭐ 关键改动：原来是 "review": "review"
            "general_chat": "general_chat",
        },
    )

    graph.add_edge("ask", END)

    # ✅ 新增：产品初筛完成后，回 coordinator 做统一决策：
    #    - 可能先 review 产品
    #    - 也可能直接 recommend / valuation 等（由 coordinator_node 决定）
    graph.add_edge("product_match", "coordinator")

    # Review 的跳转逻辑：
    # - 如果已经锁定产品（product_matched=True）→ recommend
    # - 否则本轮结束，由下一轮用户回答后再进 coordinator，再次路由回 review（实现多轮）
    def route_after_review(state: AgentState) -> str:
        financial = getattr(state, "financial", {}) or {}
        if financial.get("product_matched"):
            return "recommend"
        return "end"

    graph.add_conditional_edges(
        "review",
        route_after_review,
        {
            "recommend": "recommend",
            "end": END,
        },
    )

    graph.add_edge("recommend", END)

    return graph

# ===== 提供给 Supervisor 作为子图使用 =====
def build_state_graph() -> StateGraph:
    """
    返回“裸”的 StateGraph[AgentState]，不绑定 checkpointer。
    Supervisor 会把它当子图嵌入，并在外层统一指定 AsyncPostgresSaver。
    """
    return _build_graph()


# ===== financial_agent 单独使用时的 Memory 版本（兼容旧代码） =====
def build_graph_memory():
    """
    使用内存检查点（MemorySaver），适合本地调试。
    """
    base_graph = _build_graph()
    memory = MemorySaver()
    compiled = base_graph.compile(checkpointer=memory)

    return compiled.with_config(
        {
            "callbacks": [langfuse_handler],
            "run_name": "financial_agent",
            "tags": ["financial_agent"],
        }
    )


def build_graph():
    """
    兼容旧 import：from ...builder import build_graph
    等价于 build_graph_memory。
    """
    return build_graph_memory()


# ===== financial_agent 单独使用时的 Postgres 版本 =====
@asynccontextmanager
async def build_graph_with_postgres():
    """
    使用 Postgres 持久化检查点：
    - 环境变量 CHECK_POINTER_DB 为 Postgres 连接串
    - 初始化失败则回退到 MemorySaver
    """
    base_graph = _build_graph()
    conn = os.getenv("CHECK_POINTER_DB")
    print("[DEBUG] CHECK_POINTER_DB =", conn)

    if conn:
        try:
            async with AsyncPostgresSaver.from_conn_string(conn) as saver:
                print("[DEBUG] ✅ FinancialAgent 使用 AsyncPostgresSaver")
                compiled = base_graph.compile(checkpointer=saver)
                yield compiled.with_config(
                    {
                        "callbacks": [langfuse_handler],
                        "run_name": "financial_agent",
                        "tags": ["financial_agent"],
                    }
                )
                print("[DEBUG] ✅ AsyncPostgresSaver 已正常关闭")
                return
        except Exception as e:
            print(f"[DEBUG] ❌ AsyncPostgresSaver 初始化失败，将回退到 MemorySaver: {e}")

    # fallback: MemorySaver
    memory = MemorySaver()
    print("[DEBUG] ▶️ FinancialAgent 使用 MemorySaver 作为检查点后端")
    compiled = base_graph.compile(checkpointer=memory)
    yield compiled.with_config(
        {
            "callbacks": [langfuse_handler],
            "run_name": "financial_agent",
            "tags": ["financial_agent"],
        }
    )
