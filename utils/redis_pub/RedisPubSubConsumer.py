import asyncio
import redis
from utils.log_util import logger
from typing import Callable, Dict, Any, List, Optional
import json
import signal


class RedisPubSubConsumer:
    """基于 Redis Pub/Sub 的实时消息消费者"""

    def __init__(self, channels: List[str], redis_config: Dict = None):
        """
        初始化 Redis Pub/Sub 消费者

        Args:
            channels: 监听的频道列表
            redis_config: Redis 连接配置
        """
        self.is_running = False
        self.channels = channels

        # 使用兼容的 Redis 配置
        self.redis_config = redis_config or {
            'host': 'localhost',
            'port': 6379,
            'db': 0,
            'decode_responses': True,
            'socket_connect_timeout': 5,
            'socket_keepalive': True,
            'retry_on_timeout': True
        }

        self.message_handlers: Dict[str, Callable] = {}
        self.redis_client: Optional[redis.Redis] = None
        self.pubsub: Optional[redis.client.PubSub] = None
        self.consumer_task: Optional[asyncio.Task] = None

        # 设置信号处理
        self._setup_signal_handlers()

        logger.info(f"📡 Redis 消费者初始化完成，监听频道: {channels}")

    def _setup_signal_handlers(self):
        """设置信号处理"""
        try:
            signal.signal(signal.SIGINT, self._signal_handler)
            signal.signal(signal.SIGTERM, self._signal_handler)
        except (ValueError, RuntimeError):
            # 在子线程中可能无法设置信号处理
            pass

    def _signal_handler(self, signum, frame):
        """信号处理函数"""
        logger.info(f"收到信号 {signum}，准备关闭消费者...")
        asyncio.create_task(self.stop_listening())

    def register_handler(self, channel: str, handler: Callable):
        """注册消息处理器"""
        if not asyncio.iscoroutinefunction(handler):
            # 将同步函数包装为异步函数
            async def async_handler(ch, data):
                return handler(ch, data)

            self.message_handlers[channel] = async_handler
        else:
            self.message_handlers[channel] = handler

        logger.info(f"📝 注册处理器到频道: {channel}")

    def register_default_handler(self, handler: Callable):
        """注册默认消息处理器"""
        self.message_handlers['default'] = handler
        logger.info("注册默认处理器")

    async def start_listening(self) -> bool:
        """开始监听消息"""
        try:
            if self.is_running:
                logger.warning("⚠️ 消费者已经在运行中")
                return True

            # 创建 Redis 连接
            self.redis_client = redis.Redis(**self.redis_config)

            # 测试连接
            if not self.redis_client.ping():
                raise ConnectionError("Redis 连接测试失败")

            logger.info("🔗 Redis 连接成功")

            # 创建 PubSub 对象并订阅频道
            self.pubsub = self.redis_client.pubsub()
            self.pubsub.subscribe(*self.channels)

            logger.info(f"📡 订阅频道成功: {self.channels}")

            self.is_running = True

            # 在后台启动消息处理任务
            self.consumer_task = asyncio.create_task(self._process_messages())

            logger.info("✅ Redis Pub/Sub 消费者已启动")
            return True
        except Exception as e:
            logger.error(f"❌ 启动消费者失败: {e}")
            return False

    async def _process_messages(self):
        """处理接收到的消息"""
        reconnect_attempts = 0
        max_reconnect_attempts = 5

        while self.is_running:
            try:
                # 重置重连计数
                reconnect_attempts = 0
                # 处理消息 - 使用非阻塞方式
                while self.is_running:
                    try:
                        # 使用 get_message 非阻塞获取消息，设置超时
                        message = self.pubsub.get_message(timeout=1.0)
                        if message:
                            await self._handle_redis_message(message)
                        else:
                            # 没有消息时短暂休眠，避免CPU占用过高
                            await asyncio.sleep(0.1)
                    except redis.ConnectionError:
                        break  # 跳出内层循环，触发重连逻辑
            except redis.ConnectionError as e:
                reconnect_attempts += 1
                logger.error(f"🔌 Redis 连接错误 (尝试 {reconnect_attempts}/{max_reconnect_attempts}): {e}")

                if reconnect_attempts >= max_reconnect_attempts:
                    logger.error("🚨 达到最大重连次数，停止消费者")
                    break

                # 等待后重试
                await asyncio.sleep(min(2 ** reconnect_attempts, 30))
                await self._reconnect()
            except Exception as e:
                logger.error(f"💥 处理消息时发生未知错误: {e}")
                await asyncio.sleep(1)

    async def _reconnect(self):
        """重新连接 Redis"""
        logger.info("尝试重新连接 Redis...")

        if self.pubsub:
            try:
                self.pubsub.close()
            except:
                pass

        if self.redis_client:
            try:
                self.redis_client.close()
            except:
                pass

        # 重新初始化连接
        self.redis_client = redis.Redis(**self.redis_config)
        self.pubsub = self.redis_client.pubsub()
        self.pubsub.subscribe(*self.channels)

        logger.info("Redis 重连成功")

    async def _handle_redis_message(self, message: Dict[str, Any]):
        """处理 Redis 消息"""
        try:
            message_type = message.get('type')
            if message_type == 'message':
                await self._handle_message(message)
            elif message_type == 'subscribe':
                channel = message.get('channel')
                count = message.get('data')
                logger.info(f"成功订阅频道: {channel} (订阅数: {count})")
            elif message_type == 'unsubscribe':
                channel = message.get('channel')
                count = message.get('data')
                logger.info(f"取消订阅频道: {channel} (剩余订阅数: {count})")
            elif message_type == 'psubscribe':
                pattern = message.get('pattern')
                count = message.get('data')
                logger.info(f"成功模式订阅: {pattern} (订阅数: {count})")
        except Exception as e:
            logger.error(f"处理 Redis 消息失败: {e}")


    async def _handle_message(self, message: Dict[str, Any]):
        """处理消息数据"""
        try:
            channel = message['channel']
            data = message['data']

            logger.info(f"收到频道 '{channel}' 的消息:{data}")

            # 解析消息数据
            message_data = await self._parse_message_data(data)

            # 调用对应的处理器
            handler = self.message_handlers.get(channel)

            if handler:
                # 直接调用处理器，不使用 create_task
                await handler(channel, message_data)
            else:
                logger.warning(f"频道 '{channel}' 没有注册处理器")
                await self._default_handler(channel, message_data)
        except Exception as e:
            logger.error(f"处理消息数据失败: {e}")


    async def _parse_message_data(self, data: Any) -> Any:
        """解析消息数据"""
        if isinstance(data, str):
            try:
                return json.loads(data)
            except json.JSONDecodeError:
                # 不是 JSON，返回原始字符串
                return data
        return data

    async def _safe_execute_handler(self, handler: Callable, channel: str, data: Any):
        """安全执行处理器"""
        try:
            await handler(channel, data)
        except Exception as e:
            logger.error(f"处理器执行失败: {e}")

    async def _default_handler(self, channel: str, data: Any):
        """默认消息处理器"""
        logger.info(f"默认处理器 - 频道: {channel}, 数据: {data}")

    async def publish_message(self, channel: str, data: Any) -> bool:
        """发布消息到频道"""
        try:
            if not self.redis_client:
                logger.error("Redis 客户端未初始化")
                return False

            # 序列化数据
            if isinstance(data, (dict, list)):
                message = json.dumps(data)
            else:
                message = str(data)

            result = self.redis_client.publish(channel, message)
            logger.info(f"发布消息到频道 '{channel}'，接收者数量: {result}")
            return result > 0
        except Exception as e:
            logger.error(f"发布消息失败: {e}")
            return False

    async def stop_listening(self):
        """停止监听"""
        logger.info("🛑 [stop_listening]正在停止监听...")
        if not self.is_running:
            return

        logger.info("正在停止 Pub/Sub 消费者...")
        self.is_running = False

        # 取消订阅
        if self.pubsub:
            try:
                self.pubsub.unsubscribe()
                self.pubsub.close()
                self.pubsub = None  # 清除引用
            except Exception as e:
                logger.error(f"取消订阅失败: {e}")

        # 关闭连接
        if self.redis_client:
            try:
                self.redis_client.close()
                self.redis_client = None  # 清除引用
            except Exception as e:
                logger.error(f"关闭 Redis 连接失败: {e}")

        # 取消任务
        if self.consumer_task:
            if not self.consumer_task.done():
                self.consumer_task.cancel()
                try:
                    await self.consumer_task
                except asyncio.CancelledError:
                    pass
                except Exception as e:
                    logger.error(f"等待任务结束时出错: {e}")
            self.consumer_task = None  # 清除引用

        logger.info("Pub/Sub 消费者已停止")

    def get_status(self) -> Dict[str, Any]:
        """获取消费者状态"""
        return {
            'is_running': self.is_running,
            'channels': self.channels,
            'registered_handlers': list(self.message_handlers.keys()),
            'task_running': self.consumer_task is not None and not self.consumer_task.done()
        }