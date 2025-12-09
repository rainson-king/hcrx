from __future__ import annotations

import asyncio
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from langchain_core.messages import HumanMessage
from starlette.background import BackgroundTask
from sqlalchemy.ext.asyncio import AsyncSession

from utils.log_util import logger

from module_app.service.app_user_service import AppUserService
from module_app.entity.vo.app_user_vo import AppUserModel
from module_muti_agent.api.init_graph import get_graph_app
from module_muti_agent.agents.state import AgentState
from module_muti_agent.api.sse.progress_messages import get_progress_text
from module_muti_agent.api.sse.sse_utils import (
    agent_event_generator,
    publish_agent_event,
    publish_progress,
    build_event_log_path,
    get_session_company_id,
    write_event_log,
)

from module_muti_agent.schema.agent_req import GraphTaskRequest 




def _get_state_value(s: Any, key: str, default: Any = None) -> Any:
    """辅助函数：兼容字典或对象属性获取"""
    if isinstance(s, dict):
        return s.get(key, default)
    return getattr(s, key, default)


class AgentSseService:
    def __init__(self):
        # 集群环境下不再使用内存字典维护状态
        pass

    def _get_lock_key(self, session_id: str) -> str:
        """生成 Redis 分布式锁 Key"""
        return f"agent:processing:{session_id}"

    async def is_task_running(self, session_id: str) -> bool:

        from server import redis_instance
        """
        检查指定会话是否有正在运行的任务 (查询 Redis)
        """
        key = self._get_lock_key(session_id)
        # exists 返回 1 表示存在 (True)，0 表示不存在 (False)
        return await redis_instance.exists(key)

    async def listen(self, thread_id: str):
        """
        获取 SSE 事件生成器
        """
        return agent_event_generator(thread_id)

    async def handle_user_message(
            self, 
            envelope: Dict[str, Any],
            db: AsyncSession,         
            user: AppUserModel,       
            token: Optional[str]      
        ) -> Dict[str, Any]:
    
        """
        处理前端消息：尝试获取 Redis 锁，成功则启动后台 Graph 任务
        """
        from server import redis_instance
        session_id = envelope.get("sessionId")
        if not session_id:
            raise ValueError("sessionId is required")
            
        user_id = envelope.get("userId")
        msg_id = envelope.get("id")

        # === 1. Redis 原子加锁 (核心防抖逻辑) ===
        lock_key = self._get_lock_key(session_id)
        # SET key value NX(互斥) EX(过期时间秒)
        # 设置 600秒 过期是为了防止服务崩溃导致死锁
        lock_acquired = await redis_instance.set(lock_key, "1", nx=True, ex=600)

        if not lock_acquired:
            # 锁获取失败，说明集群中已有节点正在处理该 session
            return {
                "sessionId": session_id,
                "status": "processing",
                "message": "Task is already running in cluster."
            }

        # === 2. 锁获取成功，解析参数并启动任务 ===
        try:
            msg = envelope.get("message") or {}
            msg_type = msg.get("type")

            text: Optional[str] = None
            agent_interrupt_feedback: Optional[Dict[str, Any]] = None
            bound_company_name: Optional[str] = None

            # 解析参数
            if msg_type == "MESSAGE":
                raw_content = msg.get("content")
                if isinstance(raw_content, str):
                    text = raw_content.strip() or None
                _, company_name, company_code = await get_session_company_id(session_id, user_id)
                bound_company_name = company_name
                bound_company_code = company_code

            elif msg_type == "COMMAND":
                command = msg.get("command")
                payload = msg.get("payload") or {}
                _, company_name, company_code = await get_session_company_id(session_id, user_id)
                bound_company_name = company_name
                bound_company_code = company_code
                agent_interrupt_feedback = {
                    "type": "COMMAND",
                    "command": command,
                    "payload": payload,
                }
            else:
                raise ValueError(f"unsupported message.type: {msg_type}")

            # 启动后台任务 (Fire-and-forget)
            # 注意：这里不 await 任务完成，而是让它在后台跑

            task_req = GraphTaskRequest(
                thread_id=session_id,
                text=text,
                agent_interrupt_feedback=agent_interrupt_feedback,
                user_id=user_id,
                token=token,
                company_name=bound_company_name,
                company_code=bound_company_code,
                input_msg_id=msg_id
            )

            asyncio.create_task(
                self._execute_graph_task(task_req)
            )

            return {
                "sessionId": session_id,
                "status": "accepted",
            }

        except Exception as e:
            # 如果在启动任务前（如参数解析）就挂了，必须手动释放锁
            await redis_instance.delete(lock_key)
            raise e

    async def _execute_graph_task(
        self,
        req: GraphTaskRequest
    ) -> None:
        """
        执行 LangGraph 的核心逻辑
        """

        thread_id = req.thread_id 
        cfg = {"configurable": {"thread_id": thread_id}}
        lock_key = self._get_lock_key(thread_id)
        from server import redis_instance
        
        try:
            graph_app = get_graph_app()

            delta: Dict[str, Any] = {}
            if req.text:
                delta["messages"] = [HumanMessage(content=req.text)]

            delta["agent_interrupt_feedback"] = req.agent_interrupt_feedback
            delta["agent_interrupt"] = None

            if req.user_id:
                delta["user_id"] = req.user_id
            if req.token:
                delta["token"] = req.token

            if req.company_name:
                delta["company_name"] = req.company_name
                delta["company_code"] = req.company_code 
                delta["company_confirmed"] = True
            else:
                delta["company_confirmed"] = False     

            input_payload: Any
            if not delta:
                input_payload = (
                    AgentState(
                        company_name=req.company_name,
                        company_code=req.company_code ,
                        company_confirmed=True,
                        user_id=req.user_id, 
                        token=req.token   
                    )
                    if req.company_name
                    else AgentState()
                )
            else:
                input_payload = delta

            event_log_path = build_event_log_path(thread_id)
            event_summaries: List[Dict[str, Any]] = []

            last_interrupt: Any = None
            final_state: Any = None
            allowed_streaming_nodes = {"general_chat", "report_chat", "ask"}
            
            # === LangGraph 事件主循环 ===
            async for event in graph_app.astream_events(input_payload, config=cfg):
                etype = event.get("type") or event.get("event")
                node = event.get("name") or event.get("node")
                data = event.get("data") or {}
                metadata = event.get("metadata") or {}

                event_summaries.append({
                    "ts": datetime.now(timezone.utc).isoformat(),
                    "etype": etype,
                    "node": node,
                    "data": data,
                })

                if "output" in data:
                    final_state = data["output"]
                elif "state" in data:
                    final_state = data["state"]

                # 1. UI Update (Interrupt)
                if final_state is not None:
                    current_interrupt = _get_state_value(final_state, "agent_interrupt")
                    if current_interrupt and current_interrupt != last_interrupt:
                        last_interrupt = current_interrupt
                        await publish_agent_event({
                            "thread_id": thread_id,
                            "user_id": req.user_id,  
                            "input_msg_id": req.input_msg_id, 
                            "type": "ui_update",
                            "interrupt": current_interrupt,
                            "done": False,
                        })

                # 2. Node Progress
                if etype == "on_chain_start" and node:
                    message = get_progress_text(node)
                    if message:
                        await publish_progress(thread_id, message, user_id=req.user_id, input_msg_id=req.input_msg_id)

                # 3. Tool Progress
                if etype == "on_tool_start":
                    tool = node or data.get("name") or data.get("tool")
                    custom_message = data.get("progress_message")
                    msg = custom_message or (f"调用工具 {tool}" if tool else "正在调用外部工具")
                    await publish_progress(thread_id, msg, user_id=req.user_id)

                # 4. LLM Chunk Stream
                if etype == "on_chat_model_stream":
                    current_graph_node = metadata.get("langgraph_node")
                    if current_graph_node in allowed_streaming_nodes:
                        chunk = data.get("chunk")
                        content = ""
                        if hasattr(chunk, "content"):
                            content = chunk.content
                        elif isinstance(chunk, dict):
                            content = chunk.get("content", "")

                        if content:
                            await publish_agent_event({
                                "thread_id": thread_id,
                                "user_id": req.user_id,
                                "input_msg_id": req.input_msg_id,
                                "type": "chunk",
                                "content": content,
                            })

            # === 循环结束 ===
            await publish_agent_event({
                "thread_id": thread_id,
                "user_id": req.user_id,
                "input_msg_id": req.input_msg_id,
                "type": "end",
            })

        except Exception as e:
            logger.exception(f"[AgentSseService] Error thread {thread_id}")
            await publish_agent_event({
                "thread_id": thread_id,
                "user_id": req.user_id,
                "type": "error",
                "message": str(e),
                "done": True,
            })
        finally:
            # === ✅ 关键：任务结束（无论成功或报错），释放 Redis 锁 ===
            await redis_instance.delete(lock_key)


# 单例导出
agent_sse_service = AgentSseService()