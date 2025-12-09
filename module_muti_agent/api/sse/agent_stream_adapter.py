# module_muti_agent/api/sse/agent_stream_adapter.py
from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Any, Dict, Optional

from module_muti_agent.api.sse.agent_stream_types import (
    AgentMessageType,
    AgentResponseStream,
)


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def build_stream_envelope(
    *,
    session_id: str,
    message: Dict[str, Any],
    user_id: Optional[str] = None,
    agent_name: str = "financing_agent",  # 修改：默认改为 financing_agent
    msg_id: Optional[str] = None,
) -> Dict[str, Any]:
    
    final_id = msg_id if msg_id else str(uuid.uuid4())
    """
    构造统一的 AgentResponseStream envelope。
    修改：返回结构外层包裹 "data"
    """
    inner_data: AgentResponseStream = {
        "sessionId": session_id,
        "agentName": agent_name,
        "sender": "ai",
        "messageType": "text",
        "createTime": _now_iso(),
        "id": final_id,  
        "userId": user_id or "",
        "message": message,
    }

    # 修改：包裹一层 data
    return {"data": inner_data}


def convert_internal_event_to_stream(
    internal_event: Dict[str, Any],
) -> Optional[Dict[str, Any]]:
    """
    将内部事件（thread_id + type + payload）转换成 AgentResponseStream。

    内部事件约定结构示例：
    {
      "thread_id": "financial-xxxx",
      "user_id": "xxxx",  # 新增 user_id
      "type": "progress" | "chunk" | "end" | "ui_update" | "error",
      ...
    }
    """
    etype = internal_event.get("type") or ""
    session_id = internal_event.get("thread_id") or ""
    user_id = internal_event.get("user_id")
    input_msg_id = internal_event.get("input_msg_id")

    if not session_id:
        return None

    # === progress → THINKING ===
    if etype == "progress":
        msg = {
            "type": AgentMessageType.THINKING.value,
            "content": internal_event.get("message") or "",
        }

    # === chunk → MESSAGE（流式小块） ===
    elif etype == "chunk":
        msg = {
            "type": AgentMessageType.MESSAGE.value,
            "content": internal_event.get("content") or "",
        }

    # === end → MESSAGE（本轮最终文案） ===
    elif etype == "end":
        msg = {
            "type": AgentMessageType.END.value,
            "content": internal_event.get("reply") or "",
        }

    elif etype == "ui_update":
        raw_interrupt = internal_event.get("interrupt")
        
        # ✅ 新增兼容逻辑：如果是 Pydantic 对象，转为 dict
        if hasattr(raw_interrupt, "model_dump"):
            content_data = raw_interrupt.model_dump()
        elif hasattr(raw_interrupt, "dict"): # 兼容 Pydantic v1
            content_data = raw_interrupt.dict()
        else:
            content_data = raw_interrupt or {}

        msg = {
            "type": AgentMessageType.INTERRUPT.value,
            "content": content_data, # 确保这里是纯 dict
        }

    # === error → INTERRUPT（错误提示） ===
    elif etype == "error":
        msg = {
            "type": AgentMessageType.INTERRUPT.value,
            "content": {
                "type": "ERROR",
                "isAwait": False,
                "payload": {
                    "message": internal_event.get("message") or "系统开小差了，请稍后重试～",
                },
            },
        }

    else:
        # 未知类型，当作 THINKING 输出，方便调试
        msg = {
            "type": AgentMessageType.THINKING.value,
            "content": f"[debug:{etype}] {internal_event}",
        }

    # 修改：传入 user_id
    return build_stream_envelope(
        session_id=session_id,
        message=msg,
        user_id=user_id,
        msg_id=input_msg_id
    )