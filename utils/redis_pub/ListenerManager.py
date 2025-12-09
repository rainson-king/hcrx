import asyncio
from typing import Dict, Any, Optional
from utils.log_util import logger
from utils.redis_pub.RedisPubSubConsumer import RedisPubSubConsumer
from utils.redis_pub.message_processor import MessageProcessor


class ListenerManager:
    """监听器管理器 - 只负责管理监听器，不处理具体业务逻辑"""

    def __init__(self, redis_config: Dict = None):
        """
        初始化监听器管理器
        """
        # 使用更兼容的 Redis 配置
        self.redis_config = redis_config or {
            'host': 'localhost',
            'port': 6379,
            'db': 0,
            'decode_responses': True,
            'socket_connect_timeout': 5,
            'socket_keepalive': True,
            'retry_on_timeout': True,
            'max_connections': 10
        }

        # 监听器实例
        self.consumer: Optional[RedisPubSubConsumer] = None
        self.is_running = False

        # 消息处理器实例
        self.message_processor = MessageProcessor()

        logger.info("🎯 监听器管理器初始化完成")

    async def start_listening(self) -> bool:
        """启动 Redis 监听器"""
        try:
            if self.is_running:
                logger.warning("⚠️ 监听器已经在运行中")
                return True

            # # 1. 创建 RedisPubSubConsumer 实例
            # channels = ['orders', 'notifications', 'system_events']
            # self.consumer = RedisPubSubConsumer(channels, self.redis_config)
            #
            # # 2. 注册消息处理器
            # self.consumer.register_handler('orders', self.message_processor.process_order_message)
            # self.consumer.register_handler('notifications', self.message_processor.process_notification_message)
            # self.consumer.register_handler('system_events', self.message_processor.process_system_event)

            register_handler_list = [
                {
                    'report_data': self.message_processor.process_report_data_message,  # 处理报表数据
                },
                # {
                #     'notifications': self.message_processor.process_notification_message,
                # },
                # {
                #     'system_events': self.message_processor.process_system_event
                # }
            ]

            self.consumer = RedisPubSubConsumer([key for handler in register_handler_list for key in handler.keys()],
                                                self.redis_config)

            for handler in register_handler_list:
                for channel, callback in handler.items():
                    self.consumer.register_handler(channel, callback)

            # 3. 启动监听
            success = await self.consumer.start_listening()

            if success:
                self.is_running = True
                logger.info("✅ Redis 监听器启动成功")
            else:
                logger.error("❌ Redis 监听器启动失败")
            return success

        except Exception as e:
            logger.error(f"💥 启动监听器失败: {e}")
            return False

    async def stop_listening(self):
        """停止监听器"""
        logger.info("🛑 [stop_listening]正在停止监听器...")
        if not self.is_running or not self.consumer:
            return

        logger.info("🛑 正在停止监听器...")

        try:
            await self.consumer.stop_listening()
            self.is_running = False
            logger.info("✅ 监听器已停止")
        except Exception as e:
            logger.error(f"❌ 停止监听器失败: {e}")

    async def publish_message(self, channel: str, message: Dict[str, Any]) -> bool:
        """发布消息到指定频道"""
        if not self.consumer or not self.is_running:
            logger.error("❌ 监听器未运行，无法发布消息")
            return False

        return await self.consumer.publish_message(channel, message)

    def get_status(self) -> Dict[str, Any]:
        """获取监听器状态"""
        if not self.consumer:
            return {
                'is_running': False,
                'status': 'not_initialized',
                'consumer_status': None,
                'processor_stats': self.message_processor.get_stats()
            }

        consumer_status = self.consumer.get_status()
        processor_stats = self.message_processor.get_stats()

        return {
            'is_running': self.is_running,
            'manager_status': 'running' if self.is_running else 'stopped',
            'consumer_status': consumer_status,
            'processor_stats': processor_stats
        }

    async def health_check(self) -> Dict[str, Any]:
        """健康检查 - 修复版本"""
        try:
            # 基础状态检查
            status = self.get_status()

            if not self.is_running:
                return {
                    'status': 'unhealthy',
                    'reason': '监听器未运行',
                    'details': status
                }

            # 检查 Redis 连接
            if not await self._check_redis_connection():
                return {
                    'status': 'unhealthy',
                    'reason': 'Redis 连接失败',
                    'details': status
                }

            # 检查消费者状态
            if not self.consumer or not self.consumer.is_running:
                return {
                    'status': 'unhealthy',
                    'reason': '消费者未运行',
                    'details': status
                }

            return {
                'status': 'healthy',
                'details': status
            }

        except Exception as e:
            logger.error(f"❌ 健康检查失败: {e}")
            return {
                'status': 'unhealthy',
                'reason': f'健康检查异常: {str(e)}',
                'details': self.get_status()
            }

    async def _check_redis_connection(self) -> bool:
        """检查 Redis 连接状态"""
        try:
            if not self.consumer or not self.consumer.redis_client:
                return False

            # 测试 Redis 连接
            return self.consumer.redis_client.ping()
        except Exception as e:
            logger.error(f"❌ Redis 连接检查失败: {e}")
            return False

    async def detailed_health_check(self) -> Dict[str, Any]:
        """详细健康检查"""
        try:
            base_status = self.get_status()
            health_result = await self.health_check()

            # 添加更多健康指标
            detailed_status = {
                'timestamp': asyncio.get_event_loop().time(),
                'base_health': health_result,
                'performance_metrics': await self._get_performance_metrics(),
                'resource_usage': await self._get_resource_usage(),
                'message_throughput': await self._get_message_throughput()
            }

            return detailed_status

        except Exception as e:
            logger.error(f"❌ 详细健康检查失败: {e}")
            return {
                'status': 'unhealthy',
                'reason': f'详细健康检查异常: {str(e)}',
                'error': str(e)
            }

    async def _get_performance_metrics(self) -> Dict[str, Any]:
        """获取性能指标"""
        return {
            'processed_count': self.message_processor.processed_count,
            'error_count': self.message_processor.error_count,
            'success_rate': self.message_processor.get_stats().get('success_rate', 0),
            'uptime_seconds': getattr(self, '_start_time', 0)  # 可以添加启动时间记录
        }

    async def _get_resource_usage(self) -> Dict[str, Any]:
        """获取资源使用情况"""
        import psutil
        import os

        process = psutil.Process(os.getpid())
        memory_info = process.memory_info()

        return {
            'memory_usage_mb': memory_info.rss / 1024 / 1024,
            'cpu_percent': process.cpu_percent(),
            'thread_count': process.num_threads()
        }

    async def _get_message_throughput(self) -> Dict[str, Any]:
        """获取消息吞吐量"""
        # 这里可以添加更复杂的吞吐量计算
        return {
            'messages_processed': self.message_processor.processed_count,
            'messages_per_minute': 0,  # 可以添加时间窗口计算
            'average_processing_time': 0  # 可以添加处理时间统计
        }


# 全局监听器管理器实例
listener_manager = None


async def start_radis_listener():
    """启动监听器"""
    global listener_manager
    try:
        # 如果监听器已存在，先停止它
        if listener_manager and listener_manager.is_running:
            logger.info("🔄 检测到现有监听器，先停止它...")
            await listener_manager.stop_listening()
        
        # 创建新的监听器管理器
        listener_manager = ListenerManager()
        
        # 启动 Redis 监听器
        success = await listener_manager.start_listening()
        if not success:
            raise Exception("监听器启动失败")
        logger.info("✅ FastAPI 应用启动完成")
        
        # 启动定期健康检查任务
        asyncio.create_task(_periodic_health_check())
        
    except Exception as e:
        logger.error(f"❌ 应用启动失败: {e}")
        raise


async def stop_radis_listener():
    """停止监听器"""
    global listener_manager
    # ========== 关闭阶段 ==========
    try:
        if listener_manager:
            await listener_manager.stop_listening()
            listener_manager = None  # 清除全局引用
            logger.info("✅ 监听器已停止")
    except Exception as e:
        logger.error(f"❌ 停止监听器失败: {e}")
        raise


async def _periodic_health_check():
    """
    定期健康检查任务
    每隔一段时间检查监听器状态，如果发现问题则尝试恢复
    """
    global listener_manager
    
    while True:
        try:
            # 等待60秒
            await asyncio.sleep(60)
            
            # 检查监听器是否存在
            if not listener_manager:
                logger.warning("⚠️ 监听器管理器不存在，尝试重新创建...")
                listener_manager = ListenerManager()
                await listener_manager.start_listening()
                continue
                
            # 检查监听器是否运行
            if not listener_manager.is_running:
                logger.warning("⚠️ 监听器未运行，尝试重新启动...")
                await listener_manager.start_listening()
                continue
                
            # 检查健康状态
            health_status = await listener_manager.health_check()
            if health_status.get('status') != 'healthy':
                logger.warning(f"⚠️ 监听器状态不健康: {health_status.get('reason')}")
                # 尝试重启
                await listener_manager.stop_listening()
                await asyncio.sleep(2)  # 等待一段时间
                await listener_manager.start_listening()
                
        except Exception as e:
            logger.error(f"❌ 定期健康检查出错: {e}")
            # 出错时等待一段时间再重试
            await asyncio.sleep(30)

