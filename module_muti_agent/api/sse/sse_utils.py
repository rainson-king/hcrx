# module_muti_agent/api/financial_sse/sse_utils.py
from __future__ import annotations

import json
import os
from utils.log_util import logger
from datetime import datetime, timezone
from typing import Any, Dict, List, AsyncGenerator, Optional, Tuple

from sse_starlette import ServerSentEvent

from module_muti_agent.api.sse.agent_stream_adapter import (
    convert_internal_event_to_stream,
)

from config.database import AsyncSessionLocal
from module_app.entity.vo.app_chat_vo import AppSessionQueryModel
from module_app.service.app_chat_service import AppChatService
from module_app.service.app_company_service import AppCompanyService

# 基于 Redis 的金融 agent SSE 通道
AGENT_SSE_CHANNEL = os.getenv("RUN_ENV", "") + "agent_financial_sse"


async def publish_agent_event(internal_event: Dict[str, Any]) -> None:
    """
    向 Redis 通道发布一条事件：

    - 入参：内部事件格式（包含 thread_id, type, user_id 等）
    - 内部：通过 adapter 转成 AgentResponseStream envelope
    - Redis 里存的就是 envelope（前端协议统一）
    """
    from server import redis_instance

    envelope = convert_internal_event_to_stream(internal_event)
    if not envelope:
        return

    await redis_instance.publish(
        AGENT_SSE_CHANNEL,
        json.dumps(envelope, ensure_ascii=False),
    )


async def agent_event_generator(thread_id: str) -> AsyncGenerator[ServerSentEvent, None]:
    """
    监听 Redis pubsub，将匹配 sessionId=thread_id 的 AgentResponseStream
    直接透传给 EventSourceResponse。
    """
    from server import redis_instance

    pubsub = redis_instance.pubsub()
    sub_resp = await pubsub.subscribe(AGENT_SSE_CHANNEL)

    try:
        # 初始 ping：也可以加上 event="ping"
        yield ServerSentEvent(event="ping", data='{"type":"ping"}')

        async for message in pubsub.listen():
            if message.get("type") != "message":
                continue

            raw = message.get("data")
            if raw is None:
                continue

            try:
                data = json.loads(raw)
            except Exception:
                # 非 JSON 内容直接跳过
                continue

            # 这里的 data 已经是 AgentResponseStream envelope ({"data": {...}})
            # 我们需要检查内部的 sessionId
            inner_data = data.get("data", {})
            if inner_data.get("sessionId") != thread_id:
                continue
            
            # ✅ 修改点：显式添加 event="message"
            # 这样前端收到的格式就是：
            # event: message
            # data: {"data": { ... }}
            yield ServerSentEvent(
                event="message", 
                data=json.dumps(data, ensure_ascii=False)
            )

    finally:
        unsub_resp = await pubsub.unsubscribe(AGENT_SSE_CHANNEL)


def build_event_log_path(thread_id: str) -> str:
    """
    构造单次调用的事件日志文件路径
    """
    log_dir = os.path.join("logs", "graph_events")
    os.makedirs(log_dir, exist_ok=True)

    ts_str = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S-%f")
    return os.path.join(log_dir, f"{thread_id}-{ts_str}.json")


def write_event_log(path: str, events: List[Dict[str, Any]]) -> None:
    """
    把 astream_events 的摘要写入 JSON 文件
    """
    try:
        with open(path, "w", encoding="utf-8") as f:
            json.dump(events, f, ensure_ascii=False, indent=2, default=str)
        print(f"[graph_events] saved {len(events)} events to {path}")
    except Exception as e:
        print(f"[graph_events] failed to write events: {e!r}")


async def publish_progress(
    thread_id: str, 
    message: str, 
    user_id: Optional[str] = None,
    input_msg_id: Optional[str] = None
) -> None:
    """
    统一的进度事件格式（内部事件）：
    修改：支持 user_id
    """
    await publish_agent_event(
        {
            "thread_id": thread_id,
            "user_id": user_id,
            "input_msg_id": input_msg_id,
            "type": "progress",
            "message": message,
        }
    )

async def get_session_company_id(
    session_id: str,
    user_id: Optional[str],
) -> Tuple[Optional[str], Optional[str], Optional[str]]:
    """
    从会话中读取绑定公司的基础信息：
    返回 (company_id, company_name, company_code)
    """
    if not user_id:
        return None, None, None

    try:
        async with AsyncSessionLocal() as db:
            # 1. 查询会话列表（只要当前这个 session）
            session_list = await AppChatService.query_session_list(
                db=db,
                user_id=user_id,
                model=AppSessionQueryModel.model_construct(
                    id=session_id,
                    page_num=1,
                    page_size=1,
                ),
                is_page=False,
            )

            session_item: Optional[Any] = None
            if isinstance(session_list, list) and session_list:
                session_item = session_list[0]
            elif hasattr(session_list, "rows") and session_list.rows:
                session_item = session_list.rows[0]

            if not session_item:
                return None, None, None

            # 3. 从 info.company 里取 id / companyName / companyCode
            company_id: Optional[str] = None
            company_name: Optional[str] = None
            company_code: Optional[str] = None

            # 现在你的返回是 dict：{'companyId': ..., 'info': {'company': {...}}}
            if isinstance(session_item, dict):
                info = session_item.get("info") or {}
                company = info.get("company") or {}

                company_id = company.get("id")
                company_name = company.get("companyName")
                company_code = company.get("companyCode")
            else:
                # 兼容 ORM / Pydantic 对象
                info = getattr(session_item, "info", None) or {}
                if isinstance(info, dict):
                    company = info.get("company") or {}
                else:
                    company = getattr(info, "company", None) or {}

                if isinstance(company, dict):
                    company_id = company.get("id")
                    company_name = company.get("companyName")
                    company_code = company.get("companyCode")
                else:
                    company_id = getattr(company, "id", None)
                    company_name = getattr(company, "companyName", None)
                    company_code = getattr(company, "companyCode", None)

            return company_id, company_name, company_code

    except Exception as e:
        logger.exception(f"Failed to fetch company basic info from session: {e}")
        return None, None, None