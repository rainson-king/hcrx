# import asyncio
# import json
# import os
# from datetime import datetime
#
# from fastapi import APIRouter, Depends, Query
# from sqlalchemy.ext.asyncio import AsyncSession
# from starlette.responses import StreamingResponse
#
# from config.database import AsyncSessionLocal
# from config.get_db import get_db
# from exceptions.exception import ServiceException
# from module_agent.server.chat_financing_request import ChatFinancingRequest
# from module_agent.server.chat_request import ChatRequest
# from module_agent.service.law_service import _astream_workflow_generator, zap_content
# from module_app.dao.app_chat_dao import AppChatDao
# from module_app.entity.vo.app_chat_vo import AppSessionModel
# from module_app.entity.vo.app_user_vo import AppUserModel
# from module_app.service.app_chat_service import AppChatService
# from module_app.service.app_financing_service import AppFinancingService
# from module_app.service.app_user_service import AppUserService
# from utils.common_util import AssertUtil, get_uuid, AsyncCacheResponse, get_redis_config
# from utils.lock_util import lock
# from utils.log_util import logger
# from utils.response_util import ResponseUtil
#
# financialChatApi = APIRouter(prefix='/agent')
#
#
# @financialChatApi.post("/run", summary="融资聊天接口")
# @lock("financing:chat:stream", template="{{kwargs['body'].session_id}}", retry_times=1)
# async def run_agent(
#         body: ChatFinancingRequest,
#         db: AsyncSession = Depends(get_db),
#         user: AppUserModel = Depends(AppUserService.get_current_app_user)
# ):
#     logger.info("{}用户请求：{}".format("融资聊天接口", body))
#
#     # 判断类型
#     payload = body.message.payload
#     logger.info(f"用户{user.id}发送消息：{body.message.content}")
#     if body.message.type != "MESSAGE" and body.message.type != "COMMAND":
#         logger.error(f"Invalid message type {body.message.type}")
#         raise ServiceException(message=f"Invalid message type {body.message.type}")
#     if body.message.type == "COMMAND" and payload and isinstance(payload, dict) and "origin" in payload:
#         origin = payload["origin"]
#         return StreamingResponse(
#             zap_content(origin, body, body.session_id, user.id),
#             media_type="text/event-stream"
#         )
#
#     return await AppFinancingService.runAgent(query_db=db, request=body, user=user)
#
#
# @financialChatApi.get("/stop", summary="停止进行中的会话")
# async def stop_agent(
#         user: AppUserModel = Depends(AppUserService.get_current_app_user),
#         sessionId: str = Query(..., description="会话ID")
# ):
#     from server import redis_instance
#     await redis_instance.publish(
#         AsyncCacheResponse.prefix + user.id + ":" + sessionId,
#         json.dumps({
#             "type": "stop",
#         }))
#     await AppChatService.simple_add_message(
#         id=get_uuid(),
#         session_id=sessionId,
#         user_id=user.id,
#         message={
#             "type": "MESSAGE",
#             "content": "已停止"
#         }
#     )
#     return ResponseUtil.success(data=None)
