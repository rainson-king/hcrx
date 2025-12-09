# client.py
import asyncio
from contextlib import asynccontextmanager
import redis
import json
import time
import uuid
from typing import Dict, Any, Optional
from config.env import RedisConfig
from utils.log_util import logger
from utils.radis_stream.Settings import settings_redis


class RedisStreamClient:
    """Redis Stream客户端"""

    def __init__(self):
        self.stream_name = settings_redis.stream_name
        self.redis_client = None

    async def connect(self) -> redis.ConnectionPool:
        """连接Redis"""
        try:
            self.redis_client = redis.ConnectionPool.from_url(
                url=f'redis://{RedisConfig.redis_host}',
                port=RedisConfig.redis_port,
                username=RedisConfig.redis_username,
                password=RedisConfig.redis_password,
                db=RedisConfig.redis_database,
                encoding='utf-8',
                decode_responses=True,
                retry_on_timeout=True,
                max_connections=settings_redis.redis_max_connections,
                socket_connect_timeout=10,
            )
            # self.redis_client.ping()  # 测试连接
            async with self._get_client() as client:
                client.ping()

            logger.info("Redis连接成功")
            return self.redis_client
        except Exception as e:
            logger.error(f"Redis连接失败: {e}")
            raise e

    @asynccontextmanager
    async def _get_client(self) -> redis.Redis:
        """获取Redis客户端"""
        if not self.redis_client:
            await self.connect()

        client = redis.Redis(connection_pool=self.redis_client)
        try:
            yield client
        finally:
            client.close()

    async def publish_message(self, channel: str, data: Dict[str, Any],
                              message_type: str = "default",
                              metadata: Optional[Dict] = None) -> str:
        """
        发布消息到Redis Stream

        Args:
            channel: 消息频道（orders, notifications等）
            data: 消息数据
            message_type: 消息类型
            metadata: 元数据

        Returns:
            消息ID
        """

        try:
            async with self._get_client() as client:
                message_id = str(uuid.uuid4())[:8]  # 短ID用于日志
                message_data = {
                    'message_id': message_id,
                    'data': json.dumps(data, ensure_ascii=False),
                    'channel': channel,
                    'message_type': message_type,
                    'timestamp': str(time.time()),
                    'published_at': time.strftime('%Y-%m-%d %H:%M:%S'),
                    'metadata': json.dumps(metadata or {})
                }

                # 添加到Stream
                result = client.xadd(self.stream_name, message_data)
                logger.info(f"消息{message_id}发布成功 ID: {result}, 频道: {channel}")
                return result
        except Exception as e:
            logger.error(f"消息发布失败: {e}")
            raise

    async def publish_report(self, report_data: Dict[str, Any], message_type: str) -> str:
        """发布订单消息（便捷方法）

        报告类型:
            0 融资报告,
            1 工商报告,
            2 企业尽调报告,
            3 税务风险报告-税优版,
            4 投资尽调报告,"
            5 企业全景报告,
            6 供应商尽调报告,
            7 融资服务报告,
            8 财政补贴报告,
            9 经营参谋报告
        """
        return await self.publish_message('report', report_data, message_type)

    def close(self) -> None:
        """关闭连接"""
        if self.redis_client:
            self.redis_client.close()
            logger.info("Redis连接已关闭")

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()


async def test():
    # 创建客户端
    client = RedisStreamClient()
    await client.connect()
    # 发布订单消息
    order_data = {
        "order_id": f"ORD_{int(time.time())}",
        "user_id": "user_001",
        "amount": 199.99,
        "items": [
            {"product_id": "prod_1", "quantity": 2, "price": 99.99}
        ],
        "timestamp": time.time()
    }

    message_id = await client.publish_report(order_data)
    print(f"订单消息发布成功: {message_id}")


# 使用示例
if __name__ == "__main__":
    asyncio.run(test())
