import json
import random
from datetime import datetime
from http import HTTPStatus
from logging import Logger
from typing import Optional, Literal

from openai import BaseModel
from pydantic import Field
from starlette.websockets import WebSocket

from config.database import AsyncSessionLocal
from module_admin.entity.vo.common_vo import BasePageModel
from module_admin.entity.vo.user_vo import UserModel, UserInfoModel
from module_app.entity.vo.app_user_vo import AppUserModel
from utils.common_util import get_uuid
from utils.page_util import PageRespModel


class WebsocketClient:
    # 客户端列表 key=user_id:str,value=websocket:Websockt
    customers = {}
    services = {}
    usernames = {}
    session_map = {}

    def put_client(self, user_id: str, websocket: WebSocket, is_customer: bool) -> None:
        if type(user_id) is not str:
            user_id = str(user_id)
        if is_customer:
            self.customers[user_id] = websocket
        else:
            self.services[user_id] = websocket

    def put_user(self, user: AppUserModel | UserInfoModel):

        if isinstance(user, AppUserModel):
            if user.id not in self.usernames:
                self.usernames[user.id] = user.user_name
        else:
            if str(user.user_id) not in self.usernames:
                self.usernames[str(user.user_id)] = user.nick_name

    def get_user(self, user_id: str) -> str:
        if user_id in self.usernames:
            return self.usernames[user_id]
        return ""

    def remove_session(self, user_id: str, is_customer: bool):
        # 整理列表防止内存溢出,用时间换空间
        for session_id in self.session_map.keys():
            if is_customer and user_id == self.session_map[session_id]['customer']:
                self.session_map[session_id]['customer'] = None
            elif user_id == self.session_map[session_id]['service']:
                self.session_map[session_id]['service'] = None
        empty_keys = []
        for session_id in self.session_map.keys():
            if self.session_map[session_id]['customer'] is None and self.session_map[session_id]['service'] is None:
                empty_keys.append(session_id)
        for x in empty_keys:
            self.session_map.pop(x)
        del empty_keys
        del x

    def remove_user(self, user_id: str):
        if user_id in self.usernames:
            del self.usernames[user_id]

    def remove_client(self, user_id: str, is_customer: bool) -> None:
        if type(user_id) is int:
            user_id = str(user_id)
        if is_customer:
            self.customers[user_id] = None
            del self.customers[user_id]
        else:
            self.services[user_id] = None
            del self.services[user_id]

    def get_client(self, user_id: str, is_customer: bool) -> WebSocket | None:
        if not user_id:
            return None
        if type(user_id) is not str:
            user_id = str(user_id)
        if is_customer:
            return self.customers.get(user_id)
        else:
            return self.services.get(user_id)

    def get_client_random(self):
        if not self.services:
            return None
        return self.services.get(self.get_random_service())

    def get_random_service(self) -> str | None:
        if not self.services:
            return None
        return random.choice(tuple(self.services.keys()))

    def update_session(self, session_id, user_id, is_customer):
        """
        按会话保存 用户和客服的关系

        @param session_id:会话ID
        @param user_id: 用户ID
        @param is_customer: 是否客户
        """
        if type(user_id) is not str:
            user_id = str(user_id)
        if session_id not in self.session_map:
            self.session_map[session_id] = {}
        if is_customer:
            self.session_map[session_id]['customer'] = user_id
            return
        self.session_map[session_id]['service'] = user_id

    def get_session(self, session_id, is_customer):
        """
        按会话获取对端用户
        @param session_id: 会话ID
        @param is_customer: 是否客户
        """
        if session_id not in self.session_map:
            return None
        if is_customer:
            return self.session_map[session_id]['service']
        if "customer" not in self.session_map[session_id]:
            return None
        return self.session_map[session_id]['customer']


websocket_clients = WebsocketClient()


def datetime_serializer(obj):
    if isinstance(obj, datetime):
        return obj.isoformat()
    raise TypeError(f"Type {type(obj)} not serializable")


class MessageSendModel(BaseModel):
    to_user_id: Optional[str] = Field(default=..., description='目标用户ID')
    session_id: Optional[str] = Field(default=None, description='会话ID')
    type: Optional[str] = Field(default=..., description='消息类型,md,file,notice,REPORT_AUTH,control:close')
    content: Optional[str|dict] = Field(default=None,
                                          description='内容,md时为markdown文本,file时为附件,notice时为通知')



class MessageModel(MessageSendModel):
    id: Optional[str] = Field(default=None, description='消息ID')
    from_user_id: Optional[str] = Field(default=None, description='来源用户ID')
    from_user_name: Optional[str] = Field(default=None, description='来源用户名称')
    create_time: Optional[datetime] = Field(default=None, description='创建时间')
    sender_type: Optional[Literal["user", "service","system"]]

    def to_string(self) -> str:
        return json.dumps(self.__dict__, default=datetime_serializer)

    @classmethod
    def notice(cls, content: str):
        return json.dumps(
            (MessageModel.model_construct(type="notice", content=content)).__dict__,
            default=datetime_serializer
        )

    @classmethod
    def ping(cls, content: str):
        return json.dumps(
            (MessageModel.model_construct(type="ping", content=content)).__dict__,
            default=datetime_serializer
        )

    @classmethod
    def md(cls, content: str, from_user_id: str, from_username, session_id: str, to_user_id: str):
        return json.dumps(
            (
                MessageModel.model_construct(
                    type="md",
                    content=content,
                    from_user_id=from_user_id,
                    from_username=from_username,
                    session_id=session_id,
                    to_user_id=to_user_id
                )
            ).__dict__,
            default=datetime_serializer
        )


async def websocket_process(
        websocket: WebSocket,
        user: UserModel | AppUserModel,
        callback: callable,
        logger: Logger = None,
        message_store_callback: callable = None,
        **kwargs: dict
):
    # clients: WebsocketClient = websocket_clients
    is_customer = isinstance(user, AppUserModel)
    user_id = user.id if is_customer else str(user.user_id)
    if websocket_clients.get_client(user_id, is_customer=is_customer) is not None:
        logger.info(f"用户{user_id}已经接入,请先退出再接入")
        await websocket.accept()
        await websocket.send_text(
            json.dumps({
                'success': False,
                "code": HTTPStatus.CONFLICT.value,
                'msg': f"用户{websocket_clients.get_user(user_id)}已经接入,无法重复接入"
            })
        )
        await websocket.close()
        return
    websocket_clients.put_user(user)
    websocket_clients.put_client(user_id=user_id, websocket=websocket, is_customer=is_customer)
    logger.info(f"用户接入:{user_id},is_customer:{is_customer}")
    try:
        await websocket.accept()
        if is_customer:
            target_user_id = kwargs.get("to_user_id", "")
            if is_customer and target_user_id:
                await websocket.send_text(
                    MessageModel.md(
                        content="尊敬的客户，您好！很高兴为您服务，请问有什么可以为您效劳呢？尽管吩咐",
                        from_user_id=target_user_id,
                        from_username=websocket_clients.get_user(target_user_id),
                        to_user_id=user_id,
                        session_id=""
                    )
                )
        while True:
            message: MessageModel = None
            text = await websocket.receive_text()
            try:
                logger.info(("customer" if is_customer else "service") + f" message receive:{text}")
                json_content = json.loads(text)
                from_user_name = websocket_clients.get_user(user_id)
                message = MessageModel.model_construct(
                    **json_content,
                    from_user_name=from_user_name,
                    from_user_id=user_id
                )
                if message.type == "ping":
                    # 如果消息类型是ping 那么直接判断 to_user_id是否在线,在线返回200 不在返回404
                    await websocket.send_text(
                        MessageModel.ping(
                            "200" if websocket_clients.get_client(message.to_user_id, not is_customer) else "404")
                    )
                    continue
                message.create_time = datetime.now()
                if not message.session_id:
                    # 必须得有会话ID
                    await websocket.send_text(MessageModel.notice("session_id is required"))
                    continue
                if not is_customer and not message.to_user_id:
                    # 客服发送必须指定发给谁
                    await websocket.send_text(MessageModel.notice("to_user_id is required"))
                    continue
                # 设置会话的端信息
                websocket_clients.update_session(message.session_id, user_id, is_customer)
            except:
                logger.error(f"parse message error,message:{text}")
                await websocket.send_text(MessageModel.notice("parse message error"))
                continue
            try:
                message.id = get_uuid()
                target_user_id = message.to_user_id or websocket_clients.get_random_service()
                target_websocket = websocket_clients.get_client(target_user_id, not is_customer)
                await callback(
                    websocket_clients,
                    source_websocket=websocket,
                    target_websocket=target_websocket,
                    message=message,
                    source_user=user
                )
                async with AsyncSessionLocal() as query_db:
                    await message_store_callback(
                        query_db,
                        session_id=message.session_id,
                        user_id=user_id if is_customer else message.to_user_id,
                        id=message.id,
                        sender="user" if is_customer else "service",
                        message={
                            "content": message.content,
                            "customerInfo": {"id": user_id, "name": from_user_name},
                            "type": "MESSAGE" if message.type != "REPORT_AUTH" else message.type
                        },
                        message_type="text" if message.type == "md" else message.type,
                        create_time=message.create_time
                    )
            except:
                logger.exception(f"callback error,message:{text}")
    except:
        logger.error(f"用户断开链接:{user_id}")
        websocket_clients.remove_client(user_id=user_id, is_customer=is_customer)
        websocket_clients.remove_user(user_id=user_id)


def get_endpoint(
        model: BasePageModel, is_customer: bool, clients: WebsocketClient
) -> PageRespModel[dict]:
    start = (model.page_num - 1) * model.page_size
    keys = list(clients.customers.keys()) if is_customer else list(clients.services.keys())
    rows = [
        {
            "id": i,
            "username": clients.get_user(i)
        }
        for i in keys[start:model.page_size]
    ] if len(keys) >= start else []
    return PageRespModel.model_construct(**{
        "total": len(keys),
        "rows": rows,
        "page_num": model.page_num,
        "page_size": model.page_size,
        "has_next": True if len(clients.customers.keys() if is_customer else clients.services.keys()) >= (
                start + model.page_size) else False
    })
