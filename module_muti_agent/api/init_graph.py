# === FILE: module_muti_agent/api/init_graph.py ===
from __future__ import annotations
from typing import Any, Optional
from module_muti_agent.agents.supervisor.builder import (
    build_graph_with_postgres,
    build_graph as build_supervisor_graph_memory
)
from utils.log_util import logger

# 全局变量
_graph_app: Any = None
_graph_cm: Any = None  # 上下文管理器，用于保持 PG 连接池

async def init_agent_system():
    """
    【Server启动时调用】初始化图系统和数据库连接
    """
    global _graph_app, _graph_cm
    
    if _graph_app is not None:
        return

    logger.info("[Agent系统] 正在初始化 Graph & Sub-agents...")

    # 1. 获取上下文管理器 (根据环境变量决定是 PG 还是 Memory)
    _graph_cm = build_graph_with_postgres()

    try:
        # 2. 手动进入上下文，建立连接池并编译图
        _graph_app = await _graph_cm.__aenter__()
        if False:
            with open("graph.png", "wb") as f:
                f.write(_graph_app.get_graph().draw_mermaid_png())
            # print(_graph_app.get_graph().draw_mermaid())
        logger.info("[Agent系统] ✅ Agent Graph 初始化成功")
    except Exception as e:
        logger.error(f"Agent系统] ❌ Failed to init with Postgres, falling back to Memory: {e}")
        # 兜底：内存模式
        _graph_app = build_supervisor_graph_memory()
        _graph_cm = None

async def close_agent_system():
    """
    【Server关闭时调用】清理资源
    """
    global _graph_cm, _graph_app
    
    if _graph_cm:
        logger.info("[Agent System] Closing Agent Graph connections...")
        try:
            await _graph_cm.__aexit__(None, None, None)
            logger.info("[Agent System] ✅ Connections closed.")
        except Exception as e:
            logger.error(f"[Agent System] Error closing connections: {e}")
    
    _graph_app = None
    _graph_cm = None

def get_graph_app() -> Any:
    """
    【业务运行时调用】直接获取已初始化的图
    注意：这里改成了同步函数，不再需要 await
    """
    if _graph_app is None:
        # 理论上 Server 启动后这里不应为空
        raise RuntimeError("Agent Graph is not initialized! Please checks server startup logs.")
    return _graph_app
