from http import HTTPStatus

from fastapi import APIRouter, Depends, Request, Path, Query, Body
from sqlalchemy.ext.asyncio import AsyncSession
from sse_starlette import EventSourceResponse, ServerSentEvent
from starlette.responses import RedirectResponse
from starlette.websockets import WebSocket, WebSocketDisconnect

from config.database import AsyncSessionLocal
from config.env import WechatConfig
from config.get_db import get_db
from exceptions.exception import ServiceException
from module_admin.entity.vo.common_vo import BasePageModel
from module_admin.entity.vo.user_vo import CurrentUserModel, UserInfoModel
from module_admin.service.login_service import LoginService
from module_admin.service.user_service import UserService
from module_app.entity.vo.app_chat_vo import AppSessionAdminModel, AppSessionQueryModel, AppMessageQueryModel, \
    AppSessionUpdateModel, AppSessionAdminModels, AppSessionNewQueryModel
from module_app.service.app_chat_service import AppChatService
from module_app.service.app_company_service import AppCompanyService
from module_app.service.app_user_service import AppUserService
from module_app.service.chat_service import on_service_connect_callback, \
    on_service_disconnect_callback, on_service_error_callback, on_service_message_callback
from module_app.service.sse_chat_service import customer_sse_generator, send_message, is_channel_listened, \
    ONLINE_USER_PREFIX
from utils.common_util import AssertUtil
from utils.log_util import logger
from utils.page_util import PageRespModel
from utils.response_util import ResponseUtil
from utils.websokct_utils import WebsocketClient, get_endpoint, websocket_clients, MessageSendModel

chatApi = APIRouter(prefix='/system/app/chat')


@chatApi.get("/session/query", summary="查询会话", response_model=PageRespModel[AppSessionAdminModels])
async def query_license_list(
        model: AppSessionNewQueryModel = Depends(AppSessionNewQueryModel.as_query),
        db: AsyncSession = Depends(get_db),
        user: CurrentUserModel = Depends(LoginService.get_current_user)
):
    return ResponseUtil.success(data=await AppChatService.query_session_list_admin(db, model, user.user))

#专家历史消息
@chatApi.get("/session/get/{session_id}", summary="根据会话ID查询会话详情", response_model=PageRespModel[dict])
async def query_chat_session(
        session_id: str = Path(..., description="会话ID"),
        query_db: AsyncSession = Depends(get_db),
        _: CurrentUserModel = Depends(LoginService.get_current_user)
):
    return ResponseUtil.success(
        data=await AppChatService.get_session_model_by_id(
            db=query_db,
            session_id=session_id
        )
    )


@chatApi.post("/session/update", summary="更新会话", response_model=dict)
async def update_session(
        model: AppSessionUpdateModel = Body(..., description="session_id必填,其余选填"),
        query_db: AsyncSession = Depends(get_db),
        _: CurrentUserModel = Depends(LoginService.get_current_user)
):
    await AppChatService.update_session(query_db, model)
    return ResponseUtil.success()


@chatApi.get("/session/timeNode/{session_id}", summary="获取会话时间节点")
async def get_session_time_node(
        request: Request,
        session_id: str = Path(..., description="会话ID"),
        query_db: AsyncSession = Depends(get_db),
        _: CurrentUserModel = Depends(LoginService.get_current_user)
):
    return ResponseUtil.success(data=await AppChatService.get_session_time_node(query_db, session_id, request))

#pc 专家端，前端需传递用户id
# 请求示例https://admin.dev.22ies.com/api/system/app/chat/message/query?sessionId=5985fc6a888a11f0a7f736d82da23d77&userId=e25ad2a882e111f0b34e5a7c7bacd28b&expertId=129
@chatApi.get("/message/query", summary="查询会话历史记录", response_model=PageRespModel[dict])
async def query_chat_history(
        model: AppMessageQueryModel = Depends(AppMessageQueryModel.as_query),
        query_db: AsyncSession = Depends(get_db),
        _: CurrentUserModel = Depends(LoginService.get_current_user),
        userId: str | None = Query(default=None, description="用户ID"),
        expertId: str | None = Query(default=None, description="专家ID")
):
    # 从当前用户对象中获取专家ID
    expertId = str(_.user.user_id) if _.user else None
    return ResponseUtil.success(
        data=await AppChatService.query_chat_history_admin(
            db=query_db,
            model=model,
            is_page=False,
            user_id = userId,#用户id
            expert_id = expertId#专家id
        ),
        msg="success"
    )


@chatApi.websocket("/ws")
async def websocket_endpoint(
        websocket: WebSocket,
        user: CurrentUserModel = Depends(LoginService.get_current_user_by_token)
):
    user: UserInfoModel = user.user
    query_params = dict(websocket.query_params)
    try:
        await on_service_connect_callback(websocket, user=user, **query_params)
        while True:
            data = await websocket.receive_json()
            await on_service_message_callback(
                websocket,
                user=user,
                __data=data,
                **query_params,
                callback=AppChatService.on_service_message,
                message_store_callback=AppChatService.add_message
            )
    except WebSocketDisconnect:
        await on_service_disconnect_callback(websocket, user=user)
    except Exception as e:
        await on_service_error_callback(websocket, user=user, error=e)


@chatApi.get("/ws/chatList")
async def chatList(
        query_db: AsyncSession = Depends(get_db),
        current_user: CurrentUserModel = Depends(LoginService.get_current_user)
):
    d = await AppChatService.query_chat_list(query_db, str(current_user.user.user_id))
    return ResponseUtil.success(data=d)


@chatApi.get("/ws/online", summary="查询在线顾客", response_model=PageRespModel[dict])
async def query_online_service(
        request: Request,
        _: CurrentUserModel = Depends(LoginService.get_current_user),
        page_model: BasePageModel = Depends(BasePageModel.as_query)
):
    clients: WebsocketClient = websocket_clients
    return ResponseUtil.success(
        data=get_endpoint(page_model, is_customer=True, clients=clients)
    )


@chatApi.get("/breakUser", summary="断开用户", response_model=None)
async def break_user(
        request: Request,
        user: CurrentUserModel = Depends(LoginService.get_current_user),
        user_id: str = Query(..., description="用户ID"),
        msssage: str = Query(..., description="给用户发的消息")
):
    # clients: WebsocketClient = websocket_clients
    # wb = clients.get_client(user_id, is_customer=True)
    # if wb is not None:
    #     await wb.send_text(MessageModel.notice(msssage))
    #     await wb.close()
    #     clients.remove_client(user_id, is_customer=True)
    await send_message(
        MessageSendModel.model_construct(to_user_id=user_id, type='control:close', content=msssage),
        str(user.user.user_id), user.user.nick_name, "system"
    )
    return ResponseUtil.success(msg="断开成功")


@chatApi.get("/ws/service/avatar/{user_id}", summary="跳转到客服头像")
async def redirect_user_avatar(
        query_db: AsyncSession = Depends(get_db),
        user_id: str = Path(..., description="用户ID"),
        type: str = Query(..., description="头像类型"),
):
    if type == 'user':
        user = await AppUserService.get_by_id(query_db, user_id)
        AssertUtil.true_service(user, "用户不存在")
    else:
        user = await UserService.get_user_basic_by_id(query_db, int(user_id))
    url = user.avatar if user.avatar else WechatConfig.wechat_default_avatar
    return RedirectResponse(url=url, status_code=HTTPStatus.MOVED_PERMANENTLY.value)


@chatApi.get("/ws/service/user/{user_id}", summary="客服基础信息", response_model=PageRespModel[dict])
async def get_user(
        query_db: AsyncSession = Depends(get_db),
        user_id: int = Path(..., description="用户ID")
):
    user = await UserService.get_user_basic_by_id(query_db, user_id)
    AssertUtil.true_service(user, "用户不存在")
    return ResponseUtil.success(data={
        "avatar": user.avatar,
        "username": user.nick_name,
        "id": user.user_id
    })

#用户选专家后消息加载
@chatApi.get("/sse/listen", summary="监听会话消息")
async def sse_chat(
        request: Request,
        user: CurrentUserModel = Depends(LoginService.get_current_user)
):
    p, g = await customer_sse_generator(str(user.user.user_id), request=request, **request.query_params)
    return EventSourceResponse(
        g,
        ping_message_factory=lambda: ServerSentEvent(data='{"type":"ping"}', sep='\n\n'),
        background=p
    )

@chatApi.get("/sse/listen2/{user_id}", summary="监听会话消息")
async def sse_chat(
        request: Request,
        user_id: int = Path(description="用户id")
):
    logger.debug(f"user_id:{user_id}")
    p, g = await customer_sse_generator(str(user_id), request=request, **request.query_params)
    return EventSourceResponse(
        g,
        ping_message_factory=lambda: ServerSentEvent(data='{"type":"ping"}', sep='\n\n'),
        background=p
    )


@chatApi.post("/sse/send", summary="发送会话消息")
async def sse_chat_send(
        request: Request,
        user: CurrentUserModel = Depends(LoginService.get_current_user),
        message: MessageSendModel = Body(..., description="消息"),
):
    if message.type == 'ping':
        AssertUtil.true_service(message.to_user_id, "目标用户不能为空")
        online = await is_channel_listened(
            f"{ONLINE_USER_PREFIX}:{message.to_user_id}",
            request.app.state.redis,
            simple=True
        )
        return ResponseUtil.success(msg="发送成功", dict_content={"code": 200 if online else 204})
    AssertUtil.true_service(message.to_user_id or message.session_id, "目标用户ID不能为空")
    AssertUtil.true_service(message.content, "消息内容不能为空")
    AssertUtil.true_service(message.to_user_id != str(user.user.user_id), "目标用户不能是自己")
    if message.type == 'REPORT_AUTH':
        try:
            async with AsyncSessionLocal() as query_db:
                auth_request_id = await AppCompanyService.create_auth_request(
                    query_db,
                    user_id=user.user.user_id,
                    report_id=message.content['reportId']
                )
                message.content['authRequestId'] = auth_request_id
        except ServiceException as e:
            logger.exception(f"创建授权申请异常,message={e.message}")

    await send_message(message, str(user.user.user_id), user.user.nick_name, "service")
    return ResponseUtil.success(msg="发送成功")


@chatApi.post("/sse/send2/{user_id}", summary="专家在app发送会话消息")
async def sse_chat_send(
        request: Request,
        # user: CurrentUserModel = Depends(LoginService.get_current_user),
        message: MessageSendModel = Body(..., description="消息"),
        user_id: int = Path(description="用户id")
):
    if message.type == 'ping':
        AssertUtil.true_service(message.to_user_id, "目标用户不能为空")
        online = await is_channel_listened(
            f"{ONLINE_USER_PREFIX}:{message.to_user_id}",
            request.app.state.redis,
            simple=True
        )
        return ResponseUtil.success(msg="发送成功", dict_content={"code": 200 if online else 204})
    AssertUtil.true_service(message.to_user_id or message.session_id, "目标用户ID不能为空")
    AssertUtil.true_service(message.content, "消息内容不能为空")
    AssertUtil.true_service(message.to_user_id != str(user_id), "目标用户不能是自己")
    if message.type == 'REPORT_AUTH':
        try:
            async with AsyncSessionLocal() as query_db:
                auth_request_id = await AppCompanyService.create_auth_request(
                    query_db,
                    user_id=user_id,
                    report_id=message.content['reportId']
                )
                message.content['authRequestId'] = auth_request_id
        except ServiceException as e:
            logger.exception(f"创建授权申请异常,message={e.message}")

    # 如果申请授权没获取到授权id，就返回异常，不发送信息
    if message.type == 'REPORT_AUTH' and message.content.get('authRequestId', '') == '':
        return ResponseUtil.success(msg="授权申请异常，请重试")

    await send_message(message, str(user_id), "", "service")
    return ResponseUtil.success(msg="发送成功")


@chatApi.get("/sse/ping", summary="ping用户是否在线,code=200在线,code=204不在线")
async def sse_chat_send(
        request: Request,
        _: CurrentUserModel = Depends(LoginService.get_cache_user),
        to_user_id: str = Query(..., description="用户"),
):
    AssertUtil.true_service(to_user_id, "目标用户不能为空")
    online = await is_channel_listened(
        f"{ONLINE_USER_PREFIX}:{to_user_id}",
        request.app.state.redis,
        simple=True
    )
    return ResponseUtil.success(dict_content={"code": 200 if online else 204})
