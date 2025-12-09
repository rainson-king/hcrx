from __future__ import annotations

from typing import Any, Dict

from fastapi import APIRouter, Body, Query, Depends
from sse_starlette import EventSourceResponse, ServerSentEvent
from starlette.background import BackgroundTask
from starlette.requests import Request
from sqlalchemy.ext.asyncio import AsyncSession

from config.get_db import get_db
from module_app.service.app_user_service import AppUserService
from module_app.entity.vo.app_user_vo import AppUserModel


from utils.response_util import ResponseUtil
from module_muti_agent.service.agent_sse_service import agent_sse_service

agentSseApi = APIRouter(prefix="/app/agent/financial")


@agentSseApi.get("/sse/listen", summary="金融 agent SSE 监听")
async def agent_sse_listen(
    thread_id: str = Query(..., description="对话线程 ID（即前端的 sessionId）"),
):  
    """
    订阅指定线程的 agent 输出（chunk / progress / end / error / interrupt）。
    """
    generator = await agent_sse_service.listen(thread_id)
    
    background = BackgroundTask(lambda: None)

    return EventSourceResponse(
        generator,
        ping_message_factory=lambda: ServerSentEvent(
            data='{"type":"ping"}',
            sep="\n\n",
        ),
        background=background,
    )


@agentSseApi.post("/sse/send", summary="金融 agent SSE 发送（新版协议）")
async def agent_sse_send(

    req: Request,
    db: AsyncSession = Depends(get_db),
    user: AppUserModel = Depends(AppUserService.get_current_app_vip_user),

    envelope: Dict[str, Any] = Body(
        ..., description="前端发送的统一消息结构（包含 sessionId / message 等）"
    ),
):
    """
    新版入参：直接接收前端的统一 envelope。
    通过 Redis 锁保证同一 SessionId 在集群内串行执行。
    """
    session_id = envelope.get("sessionId")
    if not session_id:
        return ResponseUtil.failure(msg="sessionId is required")
    
    token = req.headers.get('Authorization')

    if await agent_sse_service.is_task_running(session_id):
        return ResponseUtil.success(
            data={
                "sessionId": session_id,
                "status": "processing",
                "message": "Previous task is still active (Redis check)."
            }
        )

    try:
        result = await agent_sse_service.handle_user_message(
            envelope=envelope, 
            db=db, 
            user=user, 
            token=token
        )
        return ResponseUtil.success(data=result)
        
    except ValueError as e:
        return ResponseUtil.failure(msg=str(e))
    except Exception as e:
        return ResponseUtil.failure(msg=f"System Error: {str(e)}")