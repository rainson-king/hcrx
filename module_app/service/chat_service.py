import asyncio
import json
from datetime import datetime, timedelta
from http import HTTPStatus

from fastapi.websockets import WebSocket
from starlette.websockets import WebSocketState

from config.database import AsyncSessionLocal
from exceptions.exception import ServiceException
from module_admin.dao.user_dao import UserDao
from module_admin.entity.do.user_do import SysUser
from module_admin.entity.vo.user_vo import UserInfoModel
from module_admin.service.sms_service import SmsService
from module_app.entity.vo.app_user_vo import AppUserModel
from utils.common_util import get_uuid, get_redis_config
from utils.log_util import logger
from utils.rate_util import rate_limiter
from utils.websokct_utils import websocket_clients, MessageModel, WebsocketClient

async def set_scope(websocket: WebSocket,key:str,value):
    if websocket is None:
        return
    if 'customer' not in websocket.scope:
        websocket.scope['customer']={}
    websocket.scope['customer'][key]=value
async def set_scope_if_not_exist(websocket: WebSocket,key:str,value):
    if websocket is None:
        return
    if 'customer' not in websocket.scope:
        websocket.scope['customer'] = {}
    if key not in websocket.scope['customer']:
        websocket.scope['customer'][key] = value
        return True
    return False
async def get_scope(websocket: WebSocket,key:str,default=None):
    if websocket is None:
        return default
    if 'customer' in websocket.scope and key in websocket.scope['customer']:
        return websocket.scope['customer'][key]
    return default


@rate_limiter(
    limit=1,
    period=timedelta(minutes=5),
    key_prefix="send_message_receive_notify_limit_5m",
    identifier_fn=lambda args, kwargs: kwargs["to_user_id"],
    exception_instance=ServiceException(message="短信验证码发送过于频繁，请稍后再试")
)
async def on_service_offline_callback(ws: WebSocket, to_user_id: str):
    to_user_id=str(to_user_id) if type(to_user_id) is int else to_user_id
    #设置此人的第一条消息时间
    await set_scope_if_not_exist(ws, "first_msg_"+to_user_id, datetime.now())
    if await get_scope(ws, "sms_notify_"+to_user_id, None):
        logger.error(f"发送通知短信:失败,已通知:{to_user_id}")
        return
    sleep_time=await get_redis_config("sys.customer.wait_for_notify")
    sleep_time=int(sleep_time) if sleep_time else 10
    await asyncio.sleep(sleep_time)
    if ws is None or ws.client_state != WebSocketState.CONNECTED:
        logger.error(f"发送通知短信:失败,用户离线:{to_user_id}")
        return
    if await get_scope(ws, "sms_notify_"+to_user_id, None):
        logger.error(f"发送通知短信:失败,已通知:{to_user_id}")
        return
    await set_scope(ws, "sms_notify_"+to_user_id, True)

    async with AsyncSessionLocal() as query_db:
        query_user: SysUser = await UserDao.get_user_basic_by_id(query_db, user_id=int(to_user_id))
        if not query_user:
            logger.error(f"发送通知短信:失败,用户不存在:{to_user_id}")
        elif not query_user.phonenumber:
            logger.error(f"发送通知短信:失败,用户手机号为空:{to_user_id}")
        else:
            try:
                first_time=await get_scope(ws, "first_msg_"+to_user_id, datetime.now())
                first_delta=datetime.now()-first_time
                m=int(first_delta.total_seconds()/60)+1
                await SmsService.send_message_arrived(query_user.phonenumber, m)
                logger.info(f"发送通知短信:成功,发送成功:{to_user_id}")
            except Exception as e:
                logger.error(f"发送通知短信:失败,发送失败:{to_user_id}")


async def send_welcome_message(websocket: WebSocket, wc: WebsocketClient, user: AppUserModel, **kwargs):
    target_user_id = kwargs.get("to_user_id", None)
    if not target_user_id:
        logger.info(f"发送欢迎消息:失败,用户未指定目标用户:{user.id}")
        return
    target_user_id = str(target_user_id)
    await websocket.send_text(
        MessageModel.md(
            content="尊敬的客户，您好！很高兴为您服务，请问有什么可以为您效劳呢？尽管吩咐",
            from_user_id=target_user_id,
            from_username=wc.get_user(target_user_id),
            to_user_id=user.id,
            session_id=kwargs.get("session_id", "")
        )
    )


async def on_customer_connect_callback(websocket: WebSocket, user: AppUserModel, **kwargs):
    await websocket.accept()
    logger.info(f"用户接入:{user.id},{user.user_name}")
    websocket_clients.put_user(user)
    websocket_clients.put_client(user_id=user.id, websocket=websocket, is_customer=True)
    await send_welcome_message(websocket, websocket_clients, user, **kwargs)


async def on_customer_message_callback(websocket: WebSocket, user: AppUserModel, __data: dict, **query_params):
    logger.info(f"customer message receive:{json.dumps(__data)}")
    message = MessageModel.model_construct(
        **__data,
        from_user_name=user.user_name,
        from_user_id=user.id
    )
    message.create_time = datetime.now()
    if not message.session_id:
        # 必须得有会话ID
        await websocket.send_text(MessageModel.notice("session_id is required"))
        return
    # 设置会话的端信息
    websocket_clients.update_session(message.session_id, user.id, True)
    message.id = get_uuid()
    to_user_id = message.to_user_id or query_params['to_user_id']
    target_websocket = websocket_clients.get_client(to_user_id or websocket_clients.get_client_random(), False)
    callback = query_params["callback"]
    if to_user_id and not target_websocket:
        asyncio.create_task(on_service_offline_callback(websocket, to_user_id=to_user_id))
    await callback(
        websocket_clients,
        source_websocket=websocket,
        target_websocket=target_websocket,
        message=message,
        source_user=user
    )
    message_store_callback = query_params["message_store_callback"]
    async with AsyncSessionLocal() as query_db:
        await message_store_callback(
            query_db,
            session_id=message.session_id,
            user_id=str(message.to_user_id),
            id=message.id,
            sender="user",
            message={
                "content": message.content,
                "customerInfo": {"id": user.id, "name": user.user_name},
                "type": "MESSAGE" if message.type != "REPORT_AUTH" else message.type
            },
            message_type="text" if message.type == "md" else message.type,
            create_time=message.create_time
        )


async def on_customer_disconnect_callback(_: WebSocket, user: AppUserModel):
    logger.info(f"用户主动断开:{user.id},{user.user_name}")
    websocket_clients.remove_client(user.id, True)


async def on_customer_error_callback(websocket: WebSocket, user: AppUserModel, error: Exception):
    logger.info(f"用户异常断开:{user.id},{user.user_name}")
    websocket_clients.remove_client(user.id, True)
    logger.exception(f"websocket错误,客户断开:{user.id}")
    await websocket.close(code=4001)


async def on_service_connect_callback(websocket: WebSocket, user: UserInfoModel, **_):
    await websocket.accept()
    if websocket_clients.get_client(user.user_id, False):
        logger.info(f"用户{user.user_id}已经接入,请先退出再接入")
        await websocket.send_text(
            json.dumps({
                'success': False,
                "code": HTTPStatus.CONFLICT.value,
                'msg': f"用户{websocket_clients.get_user(user.user_id)}已经接入,无法重复接入"
            })
        )
        raise ServiceException(message=f"用户{user.user_id}已经接入,请先退出再接入")
    logger.info(f"客服接入:{user.user_id},{user.nick_name}")
    websocket_clients.put_user(user)
    websocket_clients.put_client(user_id=user.user_id, websocket=websocket, is_customer=False)


async def on_ping(websocket: WebSocket, to_user_id: str):
    await websocket.send_text(
        MessageModel.ping(
            "200" if websocket_clients.get_client(to_user_id, True) else "404")
    )


async def on_service_message_callback(websocket: WebSocket, user: UserInfoModel, __data: dict, **query_params):
    if "type" in __data and __data["type"] == "ping":
        await on_ping(websocket, __data['to_user_id'])
        return
    logger.info(f"service message receive:{json.dumps(__data)}")
    from_user_name = user.nick_name
    user_id = user.user_id
    message = MessageModel.model_construct(
        **__data,
        from_user_name=from_user_name,
        from_user_id=user_id
    )
    message.create_time = datetime.now()
    if not message.session_id:
        # 必须得有会话ID
        await websocket.send_text(MessageModel.notice("session_id is required"))
        return
    if not message.to_user_id:
        # 客服发送必须指定发给谁
        await websocket.send_text(MessageModel.notice("to_user_id is required"))
        return
    websocket_clients.update_session(message.session_id, user_id, False)
    message.id = get_uuid()
    target_websocket = websocket_clients.get_client(message.to_user_id, True)
    callback = query_params["callback"]
    await callback(
        websocket_clients,
        source_websocket=websocket,
        target_websocket=target_websocket,
        message=message,
        source_user=user
    )
    message_store_callback = query_params["message_store_callback"]
    async with AsyncSessionLocal() as query_db:
        await message_store_callback(
            query_db,
            session_id=message.session_id,
            user_id=message.to_user_id,
            id=message.id,
            sender="service",
            message={
                "content": message.content,
                "customerInfo": {"id": user_id, "name": from_user_name},
                "type": "MESSAGE" if message.type != "REPORT_AUTH" else message.type
            },
            message_type="text" if message.type == "md" else message.type,
            create_time=message.create_time
        )


async def on_service_disconnect_callback(_: WebSocket, user: UserInfoModel):
    websocket_clients.remove_client(user.user_id, False)
    logger.info(f"service主动断开:{user.user_id}")


async def on_service_error_callback(websocket: WebSocket, user: UserInfoModel, error: Exception):
    websocket_clients.remove_client(user.user_id, False)
    logger.exception(f"websocket错误,service断开:{user.user_id}")
    await websocket.close(code=4001)
