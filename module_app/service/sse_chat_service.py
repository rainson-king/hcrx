
import asyncio
import json
import os
from datetime import datetime, timedelta
from typing import Literal

from redis.asyncio.client import Redis
from redis.client import PubSub
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.background import BackgroundTask

from config.database import AsyncSessionLocal
from exceptions.exception import ServiceException
from module_admin.service.user_service import UserService
from module_app.entity.vo.app_chat_vo import AppSessionQueryModel
from module_app.entity.vo.app_user_vo import AppUserModel
from module_app.service.app_chat_service import AppChatService
from utils.common_util import get_uuid, get_redis_config
from utils.log_util import logger
from utils.rate_util import rate_limiter
from utils.websokct_utils import MessageModel, MessageSendModel
from module_admin.service.sms_service import SmsService

# 所有sse都监听这个pubsub
SSE_CHAT_CHANNEL_KEY = os.getenv("RUN_ENV", "") + "sse_chat_message_pub"
# 每人都监听自己的pubsub 判断是否在线
ONLINE_USER_PREFIX = os.getenv("RUN_ENV", "") + "sse_online_user"

# 判断是否在线
SIMPLE_PING_CHANNEL_PREFIX = "simple_sse_ping_channel"

# 也是判断是否在线,但是这个必须回复个消息
PING_CHANNEL_PREFIX = "sse_ping_channel"

# 通知客服赶快上线 的redis key,存的是用户发送的第一条消息
NOTIFY_SERVICE_ARRIVE = "notify_service_message_arrived"


async def customer_sse_generator(user_id: str, is_customer=False, **kwargs):
    """
    订阅redis中sse_chat_message_pub 所有的消息,并且判断消息是否和当前登录用户相关,是则转发,否则抛弃消息
    维护一个session_list为了更快的分辩消息是否需要转发到当前sse
    """
    from server import redis_instance
    pubsub = redis_instance.pubsub()
    await pubsub.subscribe(SSE_CHAT_CHANNEL_KEY)
    # 监听session列表,如果发送的session_id在监听的session列表中那么转发消息到sse
    async with AsyncSessionLocal() as db:
        if is_customer:
            listen_sessions = await AppChatService.query_session_list(
                db,
                user_id,
                model=AppSessionQueryModel.model_construct(is_delete=0),
                is_page=False
            )
            listen_sessions = [session['id'] for session in listen_sessions]
        else:
            listen_sessions = await AppChatService.query_chat_session_list(db, user_id)
    # 监听
    await pubsub.subscribe(f'{ONLINE_USER_PREFIX}:{user_id}')
    # 返回一个取消监听的任务,和一个生成器
    return BackgroundTask(cancel_sub, pubsub), message_generator(
        listen_sessions,
        pubsub,
        redis_instance,
        user_id,
        query_params=kwargs
    )


async def listen_temp_channel(channel: str, redis: Redis):
    # logger.info(f"监听临时频道:{channel}")
    if channel.startswith(SIMPLE_PING_CHANNEL_PREFIX):
        return
    pubsub = redis.pubsub()
    await pubsub.subscribe(channel)
    await asyncio.sleep(1)
    # logger.info(f"取消监听临时频道:{channel}")
    await pubsub.unsubscribe(channel)


async def message_generator(
        listen_sessions: list,
        pubsub: PubSub,
        redis_instance: Redis,
        user_id: str,
        query_params
):
    yield {"data": '{"type":"ping"}'}
    async for message in pubsub.listen():
        logger.info(f"收到消息:{message}")
        if message["type"] != "message":
            continue
        if message["channel"] != SSE_CHAT_CHANNEL_KEY:
            asyncio.create_task(listen_temp_channel(message['data'], redis_instance))
            continue
        model = MessageModel.model_construct(**json.loads(message["data"]))
        # try:
        #     inner_type = None
        #     content_obj = None
        #     if isinstance(model.content, str):
        #         try:
        #             content_obj = json.loads(model.content)
        #         except Exception:
        #             content_obj = None
        #     elif isinstance(model.content, dict):
        #         content_obj = model.content

        #     if isinstance(content_obj, dict):
        #         inner_type = content_obj.get('type') or (content_obj.get('payload') or {}).get('type')

        #     if inner_type == 'image':
        #         # 内容为图片
        #         model.content = '收到一张图片'
        #     elif model.type == 'file' or inner_type == 'file':
        #         # 文件类型
        #         model.content = '收到一个文件'
        # except Exception as e:
        #     logger.debug(f"[message_generator] adjust content/type error: {e}")
        if model.type == 'control:close':
            # 如果是控制命令则关闭sse
            if str(model.to_user_id) == user_id:
                model.type = 'notice'
                yield {"data": model.to_string()}
                await pubsub.unsubscribe()
                return
            continue
        if query_params.get("to_user_id") and query_params.get("from_user_id"):
            if str(model.to_user_id) == query_params.get("to_user_id") and str(model.from_user_id) == query_params.get("from_user_id"):
                yield {"data": model.to_string()}
                if model.session_id and model.session_id not in listen_sessions:
                    listen_sessions.append(model.session_id)
                continue
        elif query_params.get("to_user_id") and query_params.get("sign") == "all":
            if str(model.to_user_id) == query_params.get("to_user_id"):
                yield {"data": model.to_string()}
                if model.session_id and model.session_id not in listen_sessions:
                    listen_sessions.append(model.session_id)
                continue
        else:
            if str(model.to_user_id) == user_id:
                yield {"data": model.to_string()}
                if model.session_id and model.session_id not in listen_sessions:
                    listen_sessions.append(model.session_id)
                continue
            if str(model.from_user_id) == user_id:
                yield {"data": model.to_string()}
                if model.session_id and model.session_id not in listen_sessions:
                    listen_sessions.append(model.session_id)
                continue
            # 如果不在监听列表中 并且用户也不是自己那么忽略消息
            if model.session_id in listen_sessions:
                yield {"data": model.to_string()}
                continue


async def send_message(message: MessageSendModel, from_user_id: str, from_user_name: str,
                       sender: Literal["user", "service", "system"], record: bool = True):
    """
    发送消息给sse
    :param message: 消息
    :param from_user_id: 发送人
    :param from_user_name: 发送人姓名
    :param sender: 发送方
    :param record: 是否入库
    """
    from server import redis_instance as redis
    model = MessageModel.model_construct(**message.model_dump())
    model.id = get_uuid()
    model.from_user_id = from_user_id
    model.from_user_name = from_user_name
    model.sender_type = sender
    model.create_time = datetime.now()
    await redis.publish(SSE_CHAT_CHANNEL_KEY, model.to_string())
    if model.type == "notice" or model.sender_type == "system":
        return
    if record:
        asyncio.create_task(handle_record_message(model, redis))
    # 离线消息处理
    asyncio.create_task(offline_callback(model, redis))

    if model.type in ["md", "REPORT_AUTH", "file"] and sender in ["user", "service"]:
        await add_not_read_score(redis, model.to_user_id, from_user_id)

async def add_not_read_score(redis, to_user_id, from_user_id):
    """
    设置未读消息数量
    :param redis: redis句柄
    :param to_user_id: 接收者id
    :param from_user_id: 发送者id
    """

    key = f"chat:not_read_message:{to_user_id}"
    await redis.zadd(key, {from_user_id: 1}, incr=True)

async def clear_not_read_score(redis, to_user_id, from_user_id):
    """
    清空某个对话的未读消息数量
    :param redis: redis句柄
    :param to_user_id: 接收者id
    :param from_user_id: 发送者id
    """
    key = f"chat:not_read_message:{to_user_id}"
    await redis.zadd(key, {from_user_id: 0})

async def clear_not_read_all_score(redis, to_user_id):
    """
    清空所有对话的未读消息数量
    :param redis: redis句柄
    :param to_user_id: 接收者id
    """
    key = f"chat:not_read_message:{to_user_id}"
    await redis.delete(key)

async def get_user_not_read_nums(redis, to_user_id):
    """
    获取该key下所有未读消息数量
    :param redis: redis句柄
    :param to_user_id: 接收者id
    """
    zset_key = f"chat:not_read_message:{to_user_id}"

    try:
        # 1. 检查 key 是否存在（避免对不存在的 key 执行后续操作）
        key_exists = await redis.exists(zset_key)
        if not key_exists:
            return {
                "total": 0
            }

        # 2. 获取 ZSet 中所有成员的分数（未读消息数）并求和
        # ZRANGE 命令获取所有成员和分数（withscores=True）
        all_members_with_scores = await redis.zrange(zset_key, 0, -1, withscores=True)

        res_dict = {}
        # 3. 累加所有分数（score 是 float 类型，需转换为整数后求和）
        total_unread = 0
        for member, score in all_members_with_scores:
            res_dict[member] = int(score)
            total_unread += int(score)
        res_dict["total"] = total_unread
        return res_dict

    except Exception as e:
        # 异常处理（例如 Redis 连接失败等，根据业务需求调整）
        print(f"查询未读消息数量失败: {str(e)}")
        return {
                "total": 0
            }


async def is_channel_listened(channel: str, redis: Redis, simple=False) -> bool:
    """
    判断频道是否被监听
    第一步 发送给对方一个临时channel名称
    第二步 对方监听临时channel名称
    第三步 发送给临时channel一个消息
    第四步 判断临时channel有几个消费者,大于0才判定对方在线
    """
    if simple:
        temp_channel = f"{SIMPLE_PING_CHANNEL_PREFIX}:{get_uuid()}"
    else:
        temp_channel = f"{PING_CHANNEL_PREFIX}:{get_uuid()}"
    abc = await redis.publish(channel, temp_channel)
    if abc <= 0:
        return False
    if simple:
        return True
    await asyncio.sleep(0.3)
    abc = await redis.publish(temp_channel, "1")
    return abc > 0

@rate_limiter(
    limit=1,
    period=timedelta(minutes=5),
    key_prefix="send_call_sms_rate_limit_5m",
    identifier_fn=lambda args, kwargs: kwargs["to_user_id"],
    exception_instance=ServiceException(message="短信验证码发送过于频繁，请稍后再试")
)
@rate_limiter(
    limit=3,
    period=timedelta(hours=24),
    key_prefix="send_call_sms_rate_limit_1d",
    identifier_fn=lambda args, kwargs: kwargs["to_user_id"],
    exception_instance=ServiceException(message="短信验证码发送过于频繁，请稍后再试")
)
async def notify_service_online(from_user_id: str, to_user_id: str, redis: Redis):
    """
    如果form_user_id不在线那么不通知
    如果 to_user_id在线那么不通知
    """
    #睡之前检查客服是否在线
    if await is_user_online(to_user_id, redis):
        logger.info(f"发送短信通知:失败,客服在线{to_user_id}")
        return

    sleep_time = await get_redis_config("sys.customer.wait_for_notify")
    sleep_time = int(sleep_time) if sleep_time else 10
    await asyncio.sleep(sleep_time)
    #睡完之后检查用户是否在线等待
    if not await is_user_online(from_user_id, redis):
        logger.info(f"发送短信通知:失败,用户离线{from_user_id}")
        return
    if await is_user_online(to_user_id, redis):
        logger.info(f"发送短信通知:失败,客服在线{to_user_id}")
        return
    #准备发短信
    async with AsyncSessionLocal() as db:
        sys_user = await UserService.get_user_basic_by_id(db, int(to_user_id))
        if not sys_user:
            logger.error(f"发送通知短信:失败,用户不存在:{to_user_id}")
            return
        if not sys_user.phonenumber:
            logger.error(f"发送通知短信:失败,用户手机号为空:{to_user_id}")
            return
        # 用户发的第一条消息
        first_msg_time = await redis.get(f"{NOTIFY_SERVICE_ARRIVE}:{to_user_id}:{from_user_id}")
        if not first_msg_time:
            m = int(sleep_time / 60) + 1
            await redis.set(f"{NOTIFY_SERVICE_ARRIVE}:{to_user_id}:{from_user_id}",
                            int(datetime.now().timestamp()) - sleep_time,
                            ex=timedelta(hours=1))
        else:
            m = int(int(datetime.now().timestamp() - first_msg_time) / 60) + 1

        await SmsService.send_message_arrived(sys_user.phonenumber, m)


async def is_user_online(user_id: str, redis_instance: Redis):
    return await is_channel_listened(f"{ONLINE_USER_PREFIX}:{user_id}", redis_instance)


async def offline_callback(model: MessageModel, redis_instance: Redis):
    if model.type == "broadcast" or model.type == "notice" or model.type == "control:close":
        return
    if await is_channel_listened(f"{ONLINE_USER_PREFIX}:{model.to_user_id}", redis_instance):
        # 用户在线
        return
    # 用户没在线
    if model.sender_type == "service":
        pass
        # await send_message(
        #     MessageSendModel.model_construct(
        #         content="客户已离线",
        #         type="notice",
        #         session_id=model.session_id,
        #         to_user_id=model.from_user_id
        #     ), model.to_user_id, "", "system")
    if model.sender_type == "user":
        msg = "企服咨询师当前业务繁忙，请耐心等待"
        if datetime.now().hour > 19 or datetime.now().hour < 8:
            msg = "温馨提示: 当前非人工服务时段(08:00-19:00),您可以留下联系方式企服顾问会在第一时间给您回电"
        # await send_message(
        #     MessageSendModel.model_construct(
        #         content=msg,
        #         type="notice",
        #         session_id=model.session_id,
        #         to_user_id=model.from_user_id
        #     ), model.to_user_id, "", "system")
        # 开始给客服发通知
        asyncio.create_task(
            notify_service_online(from_user_id=model.from_user_id, to_user_id=model.to_user_id, redis=redis_instance))


async def user_id_name_map(user_id: str, redis_instance: Redis, db: AsyncSession) -> str:
    username = await redis_instance.get(f"sse_chat_service_name_map:ids:{user_id}")
    if username:
        return username
    user_info = await UserService.get_user_basic_by_id(db, int(user_id))
    if user_info:
        # 缓存6小时
        await redis_instance.set(f"sse_chat_service_name_map:ids:{user_id}", user_info.nick_name, ex=3600 * 6)
        return user_info.nick_name
    return ""


async def handle_record_message(model: MessageModel, redis_instance: Redis):
    try:
        if not model.session_id:
            logger.error(f"session_id为空的消息:{model.to_string()}")
            return
        async with AsyncSessionLocal() as db:
            session = await AppChatService.get_session_model_by_id(db, model.session_id)
            if not session:
                logger.error(f"会话不存在:{model.to_string()}")
                return
            service_id = model.from_user_id if model.sender_type == "service" else model.to_user_id
            customer_info = {
                "id": service_id,
                "name": await user_id_name_map(service_id, redis_instance, db)
            }
            await AppChatService.add_message(
                db,
                session_id=model.session_id,
                user_id=model.to_user_id,
                id=model.id,
                sender=model.sender_type,
                message={
                    "content": model.content,
                    "customerInfo": customer_info,
                    "type": "MESSAGE" if model.type != "REPORT_AUTH" else model.type
                },
                message_type="text" if model.type == "md" else model.type,
                create_time=model.create_time
            )
            await AppChatService.update_session_time(db, model.session_id)
    except Exception as e:
        logger.exception(f"记录日志出错,msg:{model}")


async def message_record():
    """
    当收到用户消息后的一些处理
    """
    from server import redis_instance
    pubsub = redis_instance.pubsub()
    await pubsub.subscribe(SSE_CHAT_CHANNEL_KEY)
    async for message in pubsub.listen():
        if message["type"] != "message":
            continue
        try:
            model = MessageModel.model_construct(**json.loads(message["data"]))
            if model.type == "broadcast" or model.type == "notice" or model.type == "control:close":
                continue
            await offline_callback(model, redis_instance)
        except Exception as e:
            logger.exception(f"记录日志出错,msg:{message}")


async def on_customer_online(user: AppUserModel, to_user_id: str = None, session_id: str = None, **kwargs):
    if not to_user_id or not session_id:
        return
    await asyncio.sleep(0.5)
    async with AsyncSessionLocal() as db:
        if to_user_id.isdigit() is True:
            user_basic = await UserService.get_user_basic_by_id(db, int(to_user_id))
            if not user_basic:
                return
            await AppChatService.check_cs_id(db, session_id, int(to_user_id))

            need_send = await AppChatService.check_send_say_hello(db, session_id)
            if need_send:
                await send_message(
                    MessageSendModel.model_construct(
                        to_user_id=user.id,
                        session_id=session_id,
                        content=f"尊敬的客户，您好！很高兴为您服务，请问有什么可以为您效劳呢？尽管吩咐",
                        type="md"
                    ),
                    to_user_id,
                    user_basic.nick_name,
                    "service"
                )
        else:
            pass


async def cancel_sub(pubsub: PubSub):
    logger.info(f"取消订阅:{pubsub.channels}")
    await pubsub.unsubscribe()
