# redis_manager.py
import redis.asyncio as redis
import logging
import json
import time
import asyncio
from typing import Dict, Any, Optional, Callable
from contextlib import asynccontextmanager

from config.env import RedisConfig
from config.get_redis import RedisUtil
from utils.radis_stream.Settings import settings_redis
from utils.log_util import logger


class RedisStreamManager:
    """企业级Redis Stream管理器"""

    def __init__(self):
        self.redis_pool: Optional[redis.ConnectionPool] = None
        self.consumer_name = f"{settings_redis.consumer_id}_{id(self)}"
        self._is_connected = False
        self.redisutil = RedisUtil()

    async def initialize(self) -> None:
        """初始化Redis连接池和消费者组"""
        try:
            # 创建连接池
            self.redis_pool = redis.ConnectionPool.from_url(
                # settings_redis.redis_url,
                # password=settings_redis.redis_password,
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
            # 测试连接
            async with self._get_client() as client:
                await client.ping()

            # self.redis_pool =  self.redisutil.create_redis_Connectionpool()

            # 初始化消费者组
            await self._initialize_consumer_group()
            self._is_connected = True

            logger.info("Redis Stream管理器初始化成功")
        except Exception as e:
            logger.error(f"Redis初始化失败: {e}")
            raise

    @asynccontextmanager
    async def _get_client(self) -> redis.Redis:
        """获取Redis客户端"""
        if not self.redis_pool:
            await self.initialize()

        client = redis.Redis(connection_pool=self.redis_pool)
        try:
            yield client
        finally:
            await client.aclose()

    async def _initialize_consumer_group(self) -> None:
        """初始化消费者组"""
        async with self._get_client() as client:
            try:
                # 创建主Stream消费者组
                await client.xgroup_create(
                    settings_redis.stream_name,
                    settings_redis.consumer_group,
                    id="0",  # 从开头开始消费
                    mkstream=True  # 如果流不存在则创建
                )
                logger.info(f"创建消费者组: {settings_redis.consumer_group}")
            except Exception as e:
                if "BUSYGROUP" in str(e):
                    logger.info("消费者组已存在")
                else:
                    logger.warning(f"创建消费者组警告: {e}")

            try:
                # 创建死信队列消费者组
                await client.xgroup_create(
                    settings_redis.dead_letter_stream,
                    settings_redis.consumer_group,
                    id="0",
                    mkstream=True
                )
            except Exception:
                pass  # 死信队列创建失败可忽略

    async def consume_messages(self, message_handler: Callable, stop_event: Optional[asyncio.Event] = None) -> None:
        """
        消费消息主循环
        message_handler: 异步函数，接收消息数据，返回bool表示处理成功与否
        stop_event: 可选的停止事件，用于优雅停止消费循环
        """
        if not self._is_connected:
            await self.initialize()

        logger.info(f"开始消费消息，消费者: {self.consumer_name}")

        while True:
            try:
                # 检查是否收到停止信号
                if stop_event and stop_event.is_set():
                    logger.info("收到停止信号，退出消费循环")
                    break
                    
                async with self._get_client() as client:
                    # 读取新消息（阻塞式，但设置较短的超时以便检查停止信号）
                    messages = await client.xreadgroup(
                        groupname=settings_redis.consumer_group,
                        consumername=self.consumer_name,
                        streams={settings_redis.stream_name: '>'},  # '>' 表示只读新消息
                        count=settings_redis.batch_size,
                        block=min(settings_redis.block_time_ms, 1000)  # 限制最大阻塞时间为1秒
                    )

                    if messages:
                        for stream_name, stream_messages in messages:
                            for message_id, message_data in stream_messages:
                                await self._process_single_message(
                                    client, message_id, message_data, message_handler
                                )

            except redis.ConnectionError as e:
                logger.error(f"Redis连接错误: {e}")
                await self._handle_connection_error()
            except Exception as e:
                logger.error(f"消费消息异常: {e}")
                await asyncio.sleep(1)  # 异常时暂停

    async def _process_single_message(self, client: redis.Redis, message_id: str,
                                      message_data: Dict[str, Any],
                                      message_handler: Callable) -> None:
        """处理单个消息，包含完整的重试和死信逻辑"""
        retry_count = 0
        parsed_message = None

        try:
            # 解析消息
            parsed_message = self._parse_message_data(message_data)
            parsed_message['message_id'] = message_id
            parsed_message['retry_count'] = retry_count
        except Exception as e:
            logger.error(f"消息解析失败 {message_id}: {e}")
            # 无法解析的消息直接确认，避免阻塞
            await client.xack(settings_redis.stream_name, settings_redis.consumer_group, message_id)
            return

        while retry_count <= settings_redis.max_retry_count:
            try:
                # 调用业务处理器
                success = await message_handler(parsed_message)

                if success:
                    # 处理成功，确认消息
                    ack_result = await client.xack(settings_redis.stream_name, settings_redis.consumer_group,
                                                   message_id)
                    logger.info(f"消息处理成功: {message_id}")
                    # 删除已处理的消息
                    if ack_result == 1:
                        logger.info(f"消息已确认删除: {message_id}")
                        await client.xdel(settings_redis.stream_name, message_id)
                    return
                else:
                    # 业务逻辑处理失败
                    retry_count += 1
                    parsed_message['retry_count'] = retry_count

                    if retry_count <= settings_redis.max_retry_count:
                        delay = settings_redis.retry_delay_base ** retry_count
                        logger.warning(f"消息处理失败，{delay}秒后重试 {message_id} (第{retry_count}次)")
                        await asyncio.sleep(delay)
                    else:
                        break

            except Exception as e:
                retry_count += 1
                parsed_message['retry_count'] = retry_count
                logger.error(f"消息处理异常 {message_id} (第{retry_count}次): {e}")

                if retry_count <= settings_redis.max_retry_count:
                    delay = settings_redis.retry_delay_base ** retry_count
                    await asyncio.sleep(delay)
                else:
                    break

        # 达到最大重试次数，进入死信队列
        await self._move_to_dead_letter(client, message_id, message_data, parsed_message)

    def _parse_message_data(self, message_data: Dict[str, Any]) -> Dict[str, Any]:
        """解析消息数据"""
        try:
            return {
                'data': json.loads(message_data.get('data', '{}')),
                'channel': message_data.get('channel', 'unknown'),
                'timestamp': float(message_data.get('timestamp', time.time())),
                'message_type': message_data.get('message_type', 'default'),
                'metadata': json.loads(message_data.get('metadata', '{}'))
            }
        except json.JSONDecodeError as e:
            logger.error(f"消息数据JSON解析错误: {e}")
            return {
                'data': {},
                'channel': 'parse_error',
                'timestamp': time.time(),
                'raw_data': message_data
            }

    async def _move_to_dead_letter(self, client: redis.Redis, message_id: str,
                                   original_data: Dict[str, Any],
                                   parsed_message: Dict[str, Any]) -> None:
        """移动消息到死信队列"""
        try:
            dead_letter_data = {
                'original_message_id': message_id,
                'original_data': json.dumps(original_data),
                'parsed_message': json.dumps(parsed_message),
                'failed_at': time.time(),
                'reason': f'Max retries exceeded: {settings_redis.max_retry_count}'
            }

            # 添加到死信队列
            await client.xadd(settings_redis.dead_letter_stream, dead_letter_data)

            # 确认原消息（从待处理列表移除）
            await client.xack(settings_redis.stream_name, settings_redis.consumer_group, message_id)

            logger.error(f"消息进入死信队列: {message_id}")
        except Exception as e:
            logger.error(f"死信队列处理失败 {message_id}: {e}")
            # 即使死信队列失败也要确认原消息，避免阻塞
            await client.xack(settings_redis.stream_name, settings_redis.consumer_group, message_id)

    async def _handle_connection_error(self) -> None:
        """处理连接错误"""
        self._is_connected = False
        logger.warning("等待5秒后尝试重连...")
        await asyncio.sleep(5)

        try:
            await self.initialize()
            logger.info("Redis连接恢复成功")
        except Exception as e:
            logger.error(f"Redis重连失败: {e}")

    async def get_stream_info(self) -> Dict[str, Any]:
        """获取Stream统计信息"""
        try:
            async with self._get_client() as client:
                # 主Stream信息
                main_info = await client.xinfo_stream(settings_redis.stream_name)
                # 待处理消息
                pending_info = await client.xpending(settings_redis.stream_name, settings_redis.consumer_group)
                # 死信队列信息
                try:
                    dead_letter_info = await client.xinfo_stream(settings_redis.dead_letter_stream)
                    dead_letter_count = dead_letter_info['length']
                except:
                    dead_letter_count = 0

                return {
                    'main_stream': {
                        'length': main_info['length'],
                        'first_id': main_info.get('first-entry', [{}])[0] if main_info.get('first-entry',
                                                                                           [{}]) else None,
                        'last_id': main_info.get('last-entry', [{}])[0] if main_info.get('last-entry', [{}]) else None,
                    },
                    'pending_messages': pending_info['pending'],
                    'consumers': pending_info['consumers'],
                    'dead_letter_count': dead_letter_count,
                    'consumer_group': settings_redis.consumer_group
                }
        except Exception as e:
            logger.error(f"获取Stream信息失败: {e}")
            return {}

    async def close(self) -> None:
        """关闭连接"""
        if self.redis_pool:
            await self.redis_pool.disconnect()
            self._is_connected = False
            logger.info("Redis连接已关闭")


# 全局实例
redis_manager = RedisStreamManager()
