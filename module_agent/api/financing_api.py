import json

from fastapi import APIRouter, Depends, Query, BackgroundTasks
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.requests import Request
from starlette.responses import StreamingResponse

from config.get_db import get_db
from exceptions.exception import ServiceException
from module_agent.server.chat_financing_request import ChatFinancingRequest, CompanyRequest
from module_agent.service.law_service import zap_content
from module_app.entity.vo.app_user_vo import AppUserModel
from module_app.service.app_chat_service import AppChatService
from module_agent.server.app_financing_service import AppFinancingService
from module_app.service.app_user_service import AppUserService
from utils.common_util import get_uuid, AsyncCacheResponse
from utils.lock_util import lock
from utils.log_util import logger
from utils.response_util import ResponseUtil

financialChatApi = APIRouter(prefix='/agent')

servercontrol = AppFinancingService()


@financialChatApi.post("/run", summary="agent聊天接口")
@lock("financing:chat:stream", template="{{kwargs['body'].session_id}}", retry_times=1)
async def run_agent(
        req: Request,
        body: ChatFinancingRequest,
        db: AsyncSession = Depends(get_db),
        user: AppUserModel = Depends(AppUserService.get_current_app_user)
):
    logger.info("{}用户请求：{}".format("融资聊天接口", body))

    # 判断类型
    payload = body.message.payload
    logger.info(f"用户{user.id}发送消息：{body.message.content}")
    if body.message.type != "MESSAGE" and body.message.type != "COMMAND":
        logger.error(f"Invalid message type {body.message.type}")
        raise ServiceException(message=f"Invalid message type {body.message.type}")
    if body.message.type == "COMMAND" and payload and isinstance(payload, dict) and "origin" in payload:
        origin = payload["origin"]
        return StreamingResponse(
            zap_content(origin, body, body.session_id, user.id),
            media_type="text/event-stream"
        )

    return await AppFinancingService.runAgent(query_db=db, request=body, user=user,
                                              token=req.headers.get('Authorization'))


@financialChatApi.get("/stop", summary="停止进行中的会话")
async def stop_agent(
        user: AppUserModel = Depends(AppUserService.get_current_app_user),
        sessionId: str = Query(..., description="会话ID")
):
    from server import redis_instance
    await redis_instance.publish(
        AsyncCacheResponse.prefix + user.id + ":" + sessionId,
        json.dumps({
            "type": "stop",
        }))
    await AppChatService.simple_add_message(
        id=get_uuid(),
        session_id=sessionId,
        user_id=user.id,
        message={
            "type": "MESSAGE",
            "content": "已停止"
        }
    )
    return ResponseUtil.success(data=None)


@financialChatApi.post("/report/generate_business_report", summary="生成工商报告")
async def report_generate_business_report(
        req: Request,
        body: CompanyRequest,
        db: AsyncSession = Depends(get_db),
        user: AppUserModel = Depends(AppUserService.get_current_app_vip_user),
        background_tasks: BackgroundTasks = BackgroundTasks()
):
    '''
    生成工商报告
    :param req:
    :param body:请求参数
    :param db:数据库连接
    :param user:用户信息
    :return:
    触发条件：前端小程序触发
    '''
    logger.info("{}用户请求：{}".format("生成工商报告接口", body))
    return await servercontrol.general_business_report(query_db=db,
                                                       request=body,
                                                       user=user,
                                                       token=req.headers.get('Authorization'))
    # background_tasks.add_task(servercontrol.general_business_report, db, body, user, req.headers.get('Authorization'))
    # return ResponseUtil.success()


@financialChatApi.post("/report/get_business_report", summary="获取工商报告")
async def report_get_business_report(
        req: Request,
        body: ChatFinancingRequest,
        db: AsyncSession = Depends(get_db),
        user: AppUserModel = Depends(AppUserService.get_current_app_user)
):
    return ResponseUtil.success(data=None)
