from __future__ import annotations

import asyncio
from contextlib import asynccontextmanager
from typing import Any, Dict, Optional

from langchain_core.messages import HumanMessage, AIMessage

from module_muti_agent.agents.state import AgentState
# ✅ 这里改成引入 Postgres 版的 builder
from module_muti_agent.agents.supervisor.builder import (
    build_graph_with_postgres,
)

@asynccontextmanager
async def _supervisor_app():
    """
    使用与线上一致的 Supervisor 图：
    - 外层用 AsyncPostgresSaver（如果 CHECK_POINTER_DB 存在）
    - 否则自动回退到 MemorySaver（builder 里已经兜底）
    """
    async with build_graph_with_postgres() as app:
        yield app


def _norm_tuple(tup: Any) -> Optional[Dict[str, Any]]:
    """
    兼容新版 CheckpointTuple / 旧版 dict 的调试打印工具。
    不影响业务逻辑，只用于 _dump_checkpoint。
    """
    if tup is None:
        return None

    # 新版：CheckpointTuple（属性）
    if hasattr(tup, "checkpoint") and hasattr(tup, "checkpoint_id"):
        return {
            "thread_id": getattr(tup, "thread_id", None),
            "checkpoint_id": getattr(tup, "checkpoint_id", None),
            "parent_checkpoint_id": getattr(tup, "parent_checkpoint_id", None),
            "metadata": getattr(tup, "metadata", None),
            "pending_writes": getattr(tup, "pending_writes", None),
            "checkpoint": getattr(tup, "checkpoint", None),
        }

    # 旧版：dict（键）
    if isinstance(tup, dict):
        return {
            "thread_id": tup.get("thread_id")
            or tup.get("config", {}).get("thread_id")
            or tup.get("configurable", {}).get("thread_id"),
            "checkpoint_id": tup.get("checkpoint_id") or tup.get("id"),
            "parent_checkpoint_id": tup.get("parent_checkpoint_id")
            or tup.get("parent", {}).get("checkpoint_id"),
            "metadata": tup.get("metadata"),
            "pending_writes": tup.get("pending_writes"),
            "checkpoint": tup.get("checkpoint"),
        }

    # 兜底：直接看原始内容
    return {"raw": str(tup)}


async def _dump_checkpoint(app, thread_id: str):
    """
    调试：打印当前 thread_id 对应的最新状态快照。
    """
    cfg = {"configurable": {"thread_id": thread_id}}

    print("===== via app.aget_state() / get_state() =====")
    try:
        snap = await app.aget_state(cfg)
    except AttributeError:
        snap = app.get_state(cfg)

    print("snapshot.type:", type(snap).__name__)

    values = getattr(snap, "values", {})
    if isinstance(values, dict):
        print("values.keys:", list(values.keys()))
        for k, v in values.items():
            print(f"  {k} = {v}")
    else:
        print("values:", values)

    # 如果底层返回的是 CheckpointTuple / dict，可按需打印结构
    normed = _norm_tuple(getattr(snap, "checkpoint", None)) if hasattr(snap, "checkpoint") else None
    if normed:
        print("checkpoint:", normed)


def get_next_question(s: Any) -> str:
    """
    从状态中取 next_question，兼容 dict / AgentState / AddableValuesDict。
    """
    if isinstance(s, dict):
        return (s.get("next_question") or "") or ""
    return (getattr(s, "next_question", "") or "") or ""


def get_last_ai_content(s: Any) -> str:
    """
    取最后一条 AIMessage 的 content。
    兼容：
    - AddableValuesDict（graph 返回的 values dict）
    - 自定义 AgentState
    """
    if isinstance(s, dict):
        msgs = s.get("messages", [])
    else:
        msgs = getattr(s, "messages", [])

    for m in reversed(msgs or []):
        if isinstance(m, AIMessage):
            return m.content
    return ""


async def main():
    # 一个 thread_id 一条会话
    cfg = {
        "configurable": {"thread_id": "dialog-sync-006"},
        "recursion_limit": 500,
    }

    async with _supervisor_app() as app:
        print(f"[DEBUG] 当前检查点类型: {type(app.checkpointer).__name__}")

        print("\n（输入 exit / quit 退出，会话从首次用户输入开始触发）\n")

        # —— 交互循环：每次只传“增量消息”，历史由 checkpointer 管 —— #
        while True:
            try:
                text = await asyncio.to_thread(input, "You: ")
            except (EOFError, KeyboardInterrupt):
                print("\n(已退出)")
                break

            if not text or text.strip().lower() in {"exit", "quit"}:
                print("Bye!")
                break

            # 只传增量；LangGraph + Checkpointer 会自动合并历史
            delta = {"messages": [HumanMessage(content=text)]}

            # 这里的 ainvoke 完全由“用户输入”触发
            state = await app.ainvoke(delta, config=cfg)

            bot = get_next_question(state) or get_last_ai_content(state)
            if bot:
                print("BOT:", bot)
            else:
                print("（没有新的 AI 回复）")

            # 每轮用户触发后再去 dump checkpoint
            await _dump_checkpoint(app, cfg["configurable"]["thread_id"])


if __name__ == "__main__":
    # Windows 下避免 ProactorEventLoop 一些兼容问题
    try:
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
    except Exception:
        pass

    asyncio.run(main())

# python -m module_muti_agent.test.test_financial_agent
