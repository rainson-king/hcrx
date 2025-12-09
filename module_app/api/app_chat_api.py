import asyncio

from fastapi import APIRouter, Depends, Query, Body, File, UploadFile, Form, Path, Request
from sqlalchemy.ext.asyncio import AsyncSession
from sse_starlette import EventSourceResponse, ServerSentEvent
from starlette.responses import RedirectResponse, StreamingResponse
from starlette.status import HTTP_302_FOUND
from starlette.websockets import WebSocket, WebSocketDisconnect

from config.get_db import get_db
from exceptions.exception import ServiceException
from module_admin.entity.vo.common_vo import BasePageModel
from module_admin.entity.vo.partner_vo import PartnerUserModel
from module_admin.entity.vo.user_vo import CustomerPageQueryModel
from module_admin.service.partner_service import PartnerService
from module_admin.service.user_service import UserService
from module_app.entity.vo.app_chat_vo import AppSessionModel, AppMessageModel, AppSessionUpdateModel, \
    AppSessionQueryModel, AppMessageQueryModel, TtsModel, ListenUnreadRequest, AppSessionWithExpertModel
from module_app.entity.vo.app_file_vo import AppFileModel
from module_app.entity.vo.app_user_vo import AppUserModel
from module_app.service.app_chat_service import AppChatService
from module_app.service.app_file_service import AppFileService
from module_app.service.app_user_service import AppUserService
from module_app.service.chat_service import on_customer_connect_callback, on_customer_message_callback, \
    on_customer_disconnect_callback, on_customer_error_callback
from module_app.service.sse_chat_service import customer_sse_generator, send_message, on_customer_online
from module_app.service.tts_service import TTS
from utils.common_util import get_uuid, AssertUtil
from utils.log_util import logger
from utils.page_util import PageResponseModel, PageRespModel
from utils.response_util import ResponseUtil
from utils.websokct_utils import WebsocketClient, get_endpoint, websocket_clients, MessageSendModel
from utils.wechat_util import voice_to_text as vtt, get_wechat_gongzhonghao

appChatApi = APIRouter(prefix='/app/chat')


@appChatApi.get("/query", summary="搜索当前用户的会话,rows中的模型是AppSessionModel",
                response_model=PageRespModel[AppSessionModel])
async def query_session_list(
        model: AppSessionQueryModel = Depends(AppSessionQueryModel.as_query),
        query_db: AsyncSession = Depends(get_db),
        user: AppUserModel = Depends(AppUserService.get_current_app_user)
):
    return ResponseUtil.success(
        data=await AppChatService.query_session_list(
            db=query_db,
            user_id=user.id,
            model=model,
            is_page=True
        )
    )


@appChatApi.get("/queryChatHistory", summary="查询会话历史记录", response_model=PageResponseModel)
async def query_chat_history(
        model: AppMessageQueryModel = Depends(AppMessageQueryModel.as_query),
        query_db: AsyncSession = Depends(get_db),
        user: AppUserModel = Depends(AppUserService.get_current_app_user)
):
    return ResponseUtil.success(
        data=await AppChatService.query_chat_history(
            db=query_db,
            model=model,
            user_id=user.id,
            is_page=False
        ),
        msg="success"
    )


@appChatApi.get("/queryAppChatHistory", summary="App查询会话历史记录", response_model=PageResponseModel)
async def query_chat_history(
        model: AppMessageQueryModel = Depends(AppMessageQueryModel.as_query),
        query_db: AsyncSession = Depends(get_db),
        user: AppUserModel = Depends(AppUserService.get_current_app_user),
        expertId: str | None = Query(default=None, description="专家ID"),
        userId: str | None = Query(default=None, description="用户ID"),
):

    if userId is None:
        userId = user.id
    return ResponseUtil.success(
        data=await AppChatService.query_app_chat_history(
            db=query_db,
            model=model,
            user_id=userId,
            is_page=False,
            expert_id=expertId
        ),
        msg="success"
    )


@appChatApi.post("/create", summary="创建会话", response_model=AppSessionModel)
async def create_session(
        app_session: AppSessionModel = Body(..., description="session_name和agent_id必填,company_id选填,其余不填"),
        query_db: AsyncSession = Depends(get_db),
        user: AppUserModel = Depends(AppUserService.get_current_app_vip_user)
):
    assert app_session, "app_session不能为空"
    if app_session.info in ["null", None, ""]:
        app_session.info = {}
    if not app_session.type:
        app_session.type = "NORMAL"
    app_session.user_id = user.id
    return ResponseUtil.success(
        data=await AppChatService.create_session(
            db=query_db,
            model=app_session
        ),
        msg="success"
    )


@appChatApi.post("/createWithExpert", summary="专家主动创建会话", response_model=AppSessionModel)
async def create_session(
        app_session: AppSessionWithExpertModel = Body(..., description="session_name和agent_id必填,company_id选填,其余不填"),
        query_db: AsyncSession = Depends(get_db),
        user: AppUserModel = Depends(AppUserService.get_current_app_vip_user)
):
    assert app_session, "app_session不能为空"
    if app_session.info in ["null", None, ""]:
        app_session.info = {}
    if not app_session.type:
        app_session.type = "NORMAL"

    if not app_session.to_user_id:
        return ResponseUtil.error(msg="缺少必填参数：to_user_id")
    app_session.user_id = app_session.to_user_id
    expert_id = user.expert_id
    if expert_id == 0:
        return ResponseUtil.error(msg="当前用户非专家用户")

    return ResponseUtil.success(
        data=await AppChatService.create_session_with_expert(
            db=query_db,
            model=app_session,
            expert_id=expert_id
        ),
        msg="success"
    )


@appChatApi.delete("/session/{session_id}", summary="删除会话", response_model=None)
async def delete_session(
        session_id: str = Path(..., description="session_id必填"),
        query_db: AsyncSession = Depends(get_db),
        user: AppUserModel = Depends(AppUserService.get_current_app_user)
):
    await AppChatService.delete_session(query_db, session_id, user.id)
    return ResponseUtil.success()


@appChatApi.post("/updateSession", summary="更新会话",
                 response_model=AppSessionModel)
async def update_session_company(
        model: AppSessionUpdateModel = Body(..., description="session_id必填,其余选填"),
        query_db: AsyncSession = Depends(get_db),
        _: AppUserModel = Depends(AppUserService.get_current_app_vip_user)
):
    await AppChatService.update_session(query_db, model)
    return ResponseUtil.success()


@appChatApi.get("/updateSessionName/{session_id}", summary="更新会话名称",
                response_model=PageRespModel[AppSessionModel])
async def update_session_name(
        session_id: str = Path(..., description="session_id必填"),
        session_name: str = Query(..., description="session_name必填"),
        query_db: AsyncSession = Depends(get_db),
        _: AppUserModel = Depends(AppUserService.get_current_app_vip_user)
):
    model = AppSessionUpdateModel.model_construct(id=session_id, session_name=session_name)
    await AppChatService.update_session(query_db, model)
    return ResponseUtil.success()


@appChatApi.get("/SelectSession/{session_id}", summary="查询会话",
                response_model=AppSessionModel)
async def select_session(
        session_id: str = Path(..., description="session_id必填"),
        query_db: AsyncSession = Depends(get_db),
        _: AppUserModel = Depends(AppUserService.get_current_app_vip_user)
):
    return ResponseUtil.success(
        data=await AppChatService.get_session_model_by_id(query_db, session_id),
        msg="success"
    )

#手机端创建会话，node-service里的run
@appChatApi.post("/createMessage", summary="给会话新增消息,session_id必须属于登录用户", response_model=AppMessageModel)
async def create_message(
        app_message: AppMessageModel = Body(..., description="都必填"),
        query_db: AsyncSession = Depends(get_db),
        user: AppUserModel = Depends(AppUserService.get_current_app_vip_user)
):
    result = await AppChatService.create_message(query_db, app_message, user.id)
    return ResponseUtil.success(data=result)


@appChatApi.post("/updateMessage", summary="更新消息,session_id必须属于登录用户", response_model=AppMessageModel)
async def create_message(
        app_message: AppMessageModel = Body(..., description="都必填"),
        query_db: AsyncSession = Depends(get_db),
        _: AppUserModel = Depends(AppUserService.get_current_app_vip_user)
):
    await AppChatService.update_message(query_db, app_message)
    return ResponseUtil.success()


@appChatApi.post("/uploadSessionFile",
                 summary="上传会话中的附件文件,这里需要产品确认文件大小限制",
                 response_model=AppFileModel)
async def upload_file(
        file: UploadFile = File(..., description="文件"),
        query_db: AsyncSession = Depends(get_db),
        user: AppUserModel = Depends(AppUserService.get_current_app_vip_user)
):
    upload_result = await AppFileService.upload(
        query_db=query_db,
        file_name=file.filename,
        content=await file.read(),
        user_id=user.id,
        is_app=True
    )
    logger.info('上传成功')

    return ResponseUtil.success(data=upload_result)


@appChatApi.get("/getUserFile", summary="查询当前用户的会话中的附件文件URL,必须是登录用户的",
                response_model=AppFileModel)
async def get_user_file(
        file_id: str = Query(..., description='文件ID'),
        query_db: AsyncSession = Depends(get_db)
):
    return ResponseUtil.success(data=await AppFileService.get_by_id(query_db=query_db, file_id=file_id))


@appChatApi.get("/redirectUserFile", summary="直接302到用户的文件URL上,必须是登录用户的")
async def redirect_user_file(
        file_id: str = Query(..., description='文件ID'),
        query_db: AsyncSession = Depends(get_db),
        _: AppUserModel = Depends(AppUserService.get_current_app_user)
):
    model = await AppFileService.get_by_id(query_db=query_db, file_id=file_id)
    if model:
        return RedirectResponse(url=model.url, status_code=HTTP_302_FOUND)
    raise ServiceException(message='文件不存在')


@appChatApi.post("/voiceToText", summary="语音转文字", response_model=str)
async def voice_to_text(
        file: UploadFile = File(..., description="文件"),
        lang: str = Form("zh_CN", description='语言'),
        _: AppUserModel = Depends(AppUserService.get_current_app_user)
):
    text = vtt(bytes=await file.read(), voice_id=get_uuid(), lang=lang)
    return ResponseUtil.success(data=text)


@appChatApi.websocket("/textToVoice")
async def text_to_voice(
        websocket: WebSocket,
        text: str = Query(..., description='文字'),
        voice_type: str = Query("zh_male_yangguangqingnian_emo_v2_mars_bigtts", description='语音类型'),
        encoding: str = Query("mp3", description='编码'),
        _: AppUserModel = Depends(AppUserService.get_current_app_user_by_token)
):
    logger.info(websocket.headers)
    if not text:
        await websocket.close()
    """
    voice_type 列表 https://www.volcengine.com/docs/6561/1257544
    """
    await websocket.accept()
    async for x in TTS.submit(text=text, voice_type=voice_type, encoding=encoding):
        await websocket.send_bytes(x)
    await websocket.close()


@appChatApi.post("/postTextToVoiceMp3")
async def text_to_voice_mp3(
        model: TtsModel = Body(..., description='tts参数'),
        _: AppUserModel = Depends(AppUserService.get_current_app_vip_user)
):
    """
    voice_type 列表 https://www.volcengine.com/docs/6561/1257544
    """
    assert model.text, "text不能为空"
    return StreamingResponse(
        TTS.submit(
            text=model.text,
            voice_type=model.voice_type or "zh_male_yangguangqingnian_emo_v2_mars_bigtts",
            encoding=model.encoding or "mp3"
        ),
        media_type="audio/mp3"
    )


@appChatApi.get("/materialList", summary="文章列表", response_model=dict)
async def material_list(
        model: BasePageModel = Depends(BasePageModel.as_query),
):
    client = get_wechat_gongzhonghao()
    return ResponseUtil.success(data=client.freepublish.batchget(
        no_content=1,
        offset=(model.page_num - 1) * model.page_size,
        count=model.page_size
    ))


@appChatApi.get("/material", summary="文章详情", response_model=dict)
async def material_list(
        article_id: str = Query(..., description='要获取的素材的article_id'),
):
    client = get_wechat_gongzhonghao()
    return ResponseUtil.success(data=client.freepublish.getarticle(article_id))


@appChatApi.websocket("/ws")
async def websocket_endpoint(
        websocket: WebSocket,
        user: AppUserModel = Depends(AppUserService.get_current_app_user_by_token)
):
    query_params = dict(websocket.query_params)
    try:
        await on_customer_connect_callback(websocket, user=user, **query_params)
        while True:
            data = await websocket.receive_json()
            await on_customer_message_callback(
                websocket,
                user=user,
                __data=data,
                **query_params,
                callback=AppChatService.on_customer_message,
                message_store_callback=AppChatService.add_message
            )
    except WebSocketDisconnect:
        await on_customer_disconnect_callback(websocket, user=user)
    except Exception as e:
        await on_customer_error_callback(websocket, user=user, error=e)


@appChatApi.get("/ws/online", summary="查询在线客服", response_model=PageRespModel[dict])
async def query_online_service(
        _: AppUserModel = Depends(AppUserService.get_current_app_user),
        page_model: BasePageModel = Depends(BasePageModel.as_query)
):
    clients: WebsocketClient = websocket_clients
    return ResponseUtil.success(
        data=get_endpoint(page_model, is_customer=False, clients=clients)
    )


@appChatApi.get("/ws/customerInfoList", summary="小程序查询当前客服列表信息", response_model=PageResponseModel)
async def query_customer_service(
        request: Request,
        customer_page_query: CustomerPageQueryModel = Depends(CustomerPageQueryModel.as_query),
        query_db: AsyncSession = Depends(get_db),
        current_user: AppUserModel = Depends(AppUserService.get_current_app_user)
):
    customer_page_query_result = await UserService.get_sysCustomer_list(query_db, customer_page_query,
                                                                        is_page=True)

    return ResponseUtil.success(data=customer_page_query_result)


@appChatApi.post('/getByUserId/{user_id}', summary="获取银行服务商人员/聊天对象信息", response_model=PartnerUserModel)
async def get_partner_user_by_user_id(
        query_db: AsyncSession = Depends(get_db),
        # _: AppUserModel = Depends(AppUserService.get_current_app_user),
        user_id: int | str = Path(..., description="主键ID")
):
    if str(user_id).isdigit():

        partner_user = await PartnerService.get_user_by_user_id(query_db, int(user_id))
        return ResponseUtil.success(data=partner_user)
    else:
        partner_user = await PartnerService.get_app_user_by_user_id(query_db, user_id)
        return ResponseUtil.success(data=partner_user)





@appChatApi.get("/sse/listen", summary="监听会话消息")
async def sse_chat(
        request: Request,
        user: AppUserModel = Depends(AppUserService.get_current_app_user)
):
    p, g = await customer_sse_generator(user.id, is_customer=True, **request.query_params)
    asyncio.create_task(on_customer_online(user, **request.query_params))
    return EventSourceResponse(
        g,
        ping_message_factory=lambda: ServerSentEvent(data='{"type":"ping"}', sep='\n\n'),
        background=p
    )


@appChatApi.post("/sse/send", summary="发送会话消息")
async def sse_chat_send(
        _: Request,
        user: AppUserModel = Depends(AppUserService.get_current_app_user),
        message: MessageSendModel = Body(..., description="消息"),
):
    AssertUtil.true_service(message.to_user_id or message.session_id, "目标用户ID不能为空")
    AssertUtil.true_service(message.content, "消息内容不能为空")
    AssertUtil.true_service(message.to_user_id != user.id, "目标用户不能为自己")
    await send_message(message, user.id, user.user_name, "user")
    return ResponseUtil.success(msg="发送成功")


@appChatApi.get("/agentChat/list",summary="查询个人会话列表")
async def query_chat_list(
        user: AppUserModel = Depends(AppUserService.get_current_app_user),
        db: AsyncSession = Depends(get_db),
        query_model: BasePageModel = Depends(BasePageModel.as_query)
):
    data = await AppChatService.query_session_agent_list(db, user.id,query_model,True)
    return ResponseUtil.success(data=data)


@appChatApi.get("/cleanUnreadWithUser", summary="清空与某用户的未读消息")
async def clean_unread_with_user(
    from_user_id: str = Query(description="聊天会话对方用户id"),
    db: AsyncSession = Depends(get_db),
    user: AppUserModel = Depends(AppUserService.get_current_app_user),
):
    try:
        await AppChatService.clean_unread(db, user, from_user_id)
    except Exception as e:
        logger.error(f"清空与{from_user_id}未读信息失败：{e}")
    return ResponseUtil.success(data="success")


@appChatApi.get("/cleanUnreadAll", summary="清空所有未读消息")
async def clean_unread_with_user(
    db: AsyncSession = Depends(get_db),
    user: AppUserModel = Depends(AppUserService.get_current_app_user),
):
    try:
        await AppChatService.clean_unread(db, user)
    except Exception as e:
        logger.error(f"清空所有未读信息失败：{e}")
    return ResponseUtil.success(data="success")


@appChatApi.post("/listenUnread", summary="监听未读消息数量")
async def listen_unread(
    request: Request,
    params: ListenUnreadRequest,
    user: AppUserModel = Depends(AppUserService.get_current_app_user)
):
    return EventSourceResponse(
        AppChatService.event_generator(request, user, params.interval or 10),
        media_type="text/event-stream",  # 必须正确
        ping_message_factory=lambda: ServerSentEvent(data='{"type":"ping"}', sep='\n\n'),
        headers={
            "Cache-Control": "no-cache",  # 禁用缓存
            "Connection": "keep-alive",  # 保持长连接
        }

    )

