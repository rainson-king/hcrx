from __future__ import annotations

import os
import uuid
from datetime import datetime
from typing import Any, List, Optional

from utils.log_util import logger

try:
    # 复用已有依赖（与 FinancialCardService 一致）
    from langchain_deepseek import ChatDeepSeek  # type: ignore
except Exception:  # pragma: no cover - 依赖缺失时走兜底逻辑
    ChatDeepSeek = None  # type: ignore


class LlmChatService:
    """临时LLM聊天服务：只聊天，不落库，不做权限校验。"""

    _llm = None

    @classmethod
    def _get_llm(cls):
        """按需初始化大模型客户端（可选）。未配置时返回 None。"""
        if ChatDeepSeek is None:
            return None
        if cls._llm is None:
            model = os.getenv("LLM_MODEL")
            api_key = os.getenv("LLM_API_KEY")
            api_base = os.getenv("LLM_API_BASE")
            if not (model and api_key):
                return None
            try:
                cls._llm = ChatDeepSeek(
                    model=model,
                    api_key=api_key,
                    api_base=api_base,
                )
            except Exception as e:  # 运行中也可兜底
                logger.warning(f"初始化LLM失败，采用本地兜底: {e}")
                cls._llm = None
        return cls._llm

    @staticmethod
    def _build_transcript(messages: List[dict] | List[Any]) -> str:
        """将前端传入的 messages 简单串联成文本对话稿。"""
        lines: List[str] = []
        for m in messages or []:
            role = str(getattr(m, "role", None) or m.get("role", "")).strip().lower()
            content = str(getattr(m, "content", None) or m.get("content", "")).strip()
            if not content:
                continue
            if role not in {"system", "assistant", "user"}:
                role = "user"
            lines.append(f"{role}: {content}")
        return "\n".join(lines)

    @staticmethod
    def _get_last_user_preview(messages: List[dict] | List[Any]) -> str:
        for m in reversed(messages or []):
            role = str(getattr(m, "role", None) or m.get("role", "")).strip().lower()
            if role == "user":
                return str(getattr(m, "content", None) or m.get("content", "")).strip()
        return ""

    @classmethod
    async def chat(
        cls,
        messages: List[dict] | List[Any],
        session_id: Optional[str] = None,
        user_id: Optional[str] = None,
    ) -> dict:
        """
        执行一次临时对话推理，返回标准化的 app 消息结构。

        - 不落库，不校验权限。
        - 若未配置 LLM，使用本地兜底回复。
        """
        llm = cls._get_llm()
        transcript = cls._build_transcript(messages)
        preview = cls._get_last_user_preview(messages)

        reply = None
        if llm is not None:
            # 结合完整历史，强调上下文连续性与中文输出
            system_inst = (
                "你是一个简洁专业的中文助手。请严格基于给定的对话历史，"
                "延续上下文进行回答；直接给出可执行建议或答案，不要赘述。"
            )
            history_block = transcript or "（当前没有历史消息）"
            focus = (
                f"请围绕最后一条用户消息进行回答：{preview}" if preview else "请就当前主题继续回答。"
            )
            prompt = (
                f"{system_inst}\n\n"
                f"对话历史：\n{history_block}\n\n"
                f"要求：\n- 保持上下文连续\n- 回复为中文\n- 简洁、具体 亲切\n\n"
                f"{focus}"
            )
            try:
                # langchain chat 模型常用接口：.invoke(str) -> AIMessage
                result = await llm.ainvoke(prompt)  # 若不支持异步，可改为 sync 并到线程池
                reply = getattr(result, "content", None) or str(result)
            except Exception as e:
                logger.warning(f"LLM 推理失败，采用本地兜底: {e}")

        if not reply:
            # 本地兜底：回显消息条数 + 最近用户消息预览
            reply = (
                f"已收到 {len(messages or [])} 条消息。" + (f" 最近提问：{preview}" if preview else "")
            )

        message_id = uuid.uuid4().hex
        sid = session_id or uuid.uuid4().hex

        return {
            "message": {
                "type": "TEMP_LLM",
                "content": reply,
                "preview": preview,
            },
            "agentName": "temp_llm_agent",
            "createTime": datetime.now(),
            "id": message_id,
            "messageType": "text",
            "sender": "ai",
            "sessionId": sid,
            "userId": user_id or "",
        }
