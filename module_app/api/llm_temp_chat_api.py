from __future__ import annotations

from typing import List, Optional, Literal

from fastapi import APIRouter
from pydantic import BaseModel

from utils.response_util import ResponseUtil
from module_app.service.llm_chat_service import LlmChatService

# 增加临时聊天功能方便过审的假页面
llmTempChatApi = APIRouter(prefix='/llmTempChat')


class ChatMessage(BaseModel):
    role: Literal['user', 'assistant', 'system'] | str
    content: str


class TempChatRequest(BaseModel):
    messages: List[ChatMessage]
    sessionId: Optional[str] = None
    userId: Optional[str] = None


@llmTempChatApi.post('/chat', summary='临时LLM对话（输入聊天历史）')
async def temp_chat(payload: TempChatRequest):
    """
    调用服务层进行对话推理：只聊天，不落库、不校验权限。
    返回标准化消息结构，方便前端直接渲染。
    """
    result = await LlmChatService.chat(
        messages=[m.model_dump() for m in payload.messages],
        session_id=payload.sessionId,
        user_id=payload.userId,
    )
    return ResponseUtil.success(data=result)
