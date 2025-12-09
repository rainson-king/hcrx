from typing import Dict

from fastapi.websockets import WebSocket

from utils.log_util import logger


class ConnectionManager:
    def __init__(self):
        """
        活动的链接
        """
        self.connections: Dict[str, WebSocket] = {}
        self.params: Dict[str, dict] = {}

    async def connect(self, websocket: WebSocket, user_id: str, **kwargs):
        """
        当用户连接
        """
        await websocket.accept()
        if type(user_id) == int:
            user_id = str(user_id)
        self.connections[user_id] = websocket
        self.params = {user_id: kwargs}
        await self.on_connect(websocket, user_id, **kwargs)

    async def disconnect(self, websocket: WebSocket | None, user_id: str):
        """
        用户断开
        """
        if user_id not in self.connections:
            return
        wb = self.connections[user_id]
        try:
            await wb.close()
        except Exception as e:
            logger.warning(f"用户断开连接失败:{user_id},{str(e)}")
        del self.connections[user_id]
        await self.on_disconnect(user_id)

    async def send_personal_message(self, to_user_id: str, message: dict) -> bool:
        """
        给用户的websocket发送消息,如果命中返回 True否则返回False
        """
        ws = self.connections.get(to_user_id, None)
        if not ws:
            logger.error(f"发送消息失败,用户未接入:{to_user_id}")
            return False
        await ws.send_json(message)
        return True

    async def broadcast(self, message: dict):
        """
        广播 给所有在线客户端
        """
        for connection in self.connections.values():
            await connection.send_json(message)

    async def websocket_exists(self, user_id: str) -> bool:
        """
        判断用户是否已接入
        """
        return user_id in self.connections

    async def kick_user(self, user_id: str):
        """
        踢掉用户
        """
        await self.disconnect(None, user_id)

    async def on_connect(self, websocket: WebSocket, user_id: str, **kwargs):
        """
        扩展写法
        """
        pass

    async def on_disconnect(self, user_id: str):
        """
        扩展写法
        """
        pass

    async def report_client(self):
        """
        上报客户端
        """
        for x in self.connections.keys():
            yield x, self.params[x]


manager = ConnectionManager()
