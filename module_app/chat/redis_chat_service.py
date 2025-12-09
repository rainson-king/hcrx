import json
from datetime import datetime

from fastapi.websockets import WebSocket
from redis.asyncio import Redis

from module_app.chat.connect_manager import ConnectionManager
from module_app.chat.enums import MessageType
from utils.log_util import logger


async def on_connect_callback(user_id: str, **kwargs):
    pass


async def on_disconnect_callback(user_id: str):
    pass


class RedisChatService:
    redis: Redis = None
    private_channel = "CHAT_MESSAGE_PUB"
    client_key = 'ONLINE_USER_SET'
    websocket_manager: ConnectionManager = None

    def __init__(self, redis: Redis, connection_manager: ConnectionManager):
        self.redis = redis
        self.websocket_manager = connection_manager
        self.websocket_manager.on_connect = self.on_connection
        self.websocket_manager.on_disconnect = self.on_disconnect

    async def broadcast_private_message(self, sender_id: str, to_id: str, content: str):
        """
        发送消息到
        """
        message = json.dumps({
            "type": MessageType.PRIVATE.name,
            "sender": sender_id,
            "receiver": to_id,
            "content": content,
            "timestamp": datetime.now().isoformat()
        })
        await self.redis.publish(self.private_channel, message)

    async def kick_user(self, user_id: str):
        """
        踢掉用户
        """
        await self.redis.publish(self.private_channel, json.dumps({
            "type": MessageType.KICK.name,
            "receiver": user_id
        }))

    async def listen_for_redis_broadcast(self):
        """
        监听 Redis 的消息广播,针对消息类型执行不同操作
        """
        pubsub = self.redis.pubsub()
        await pubsub.subscribe(self.private_channel)
        async for message in pubsub.listen():
            if message["type"] == MessageType.PRIVATE.name:
                to_user_id = message["receiver"]
                await self.websocket_manager.send_personal_message(to_user_id, message['content'])
            elif message["type"] == MessageType.BROADCAST.name:
                await self.websocket_manager.broadcast(message['content'])
            elif message["type"] == MessageType.KICK.name:
                await self.websocket_manager.kick_user(message['receiver'])
            elif message["type"] == MessageType.CONNECT.name:
                await on_connect_callback(message['receiver'], **message['content'])
            elif message["type"] == MessageType.DISCONNECT.name:
                await on_disconnect_callback(message['receiver'])
            elif message["type"] == MessageType.REPORT_CLIENT.name:
                async for x, params in self.websocket_manager.report_client():
                    await self.redis.publish(self.private_channel, json.dumps({
                        "type": MessageType.REPORT_CONNECT.name,
                        "receiver": x,
                        "content": params
                    }))

    async def save_for_redis_broadcast(self):
        """
        监听 redis的广播频道,并将收到的消息持久化
        """
        logger.info("启动一个持久化监听")
        pubsub = self.redis.pubsub()
        await pubsub.subscribe(self.private_channel)
        # 先清除所有在线用户
        await self.redis.delete(self.client_key)
        # 再让所有机器上报在线客户端
        await self.redis.publish(self.private_channel, json.dumps({
            "type": MessageType.REPORT_CLIENT.name
        }))
        async for message in pubsub.listen():
            if message["type"] == MessageType.PRIVATE.name:
                # todo 持久化
                pass
            if message['type'] == MessageType.CONNECT.name or message['type'] == MessageType.REPORT_CONNECT.name:
                await self.redis.sadd(self.client_key, message['receiver'])
            if message['type'] == MessageType.DISCONNECT.name:
                await self.redis.srem(self.client_key, message['receiver'])

    async def on_connection(self, websocket: WebSocket, user_id: str, **kwargs):
        """
        通知所有机器 用户连接
        """
        await self.redis.publish(self.private_channel, json.dumps({
            "type": MessageType.CONNECT.name,
            "receiver": user_id,
            "content": kwargs
        }))

    async def on_disconnect(self, user_id: str):
        """
        用户断开,通知其他机器 用户断连
        """
        await self.redis.publish(self.private_channel, json.dumps({
            "type": MessageType.DISCONNECT.name,
            "receiver": user_id
        }))
