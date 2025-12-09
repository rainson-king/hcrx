# main.py
# !/usr/bin/env python3
"""
Redis Stream 企业级消息处理服务
支持多实例部署，保证数据不丢失
"""

import asyncio
import logging
import signal
import sys
from contextlib import AsyncExitStack
# from utils.radis_stream.message_processor import message_processor
from utils.radis_stream.health_monitor import health_monitor
from utils.log_util import logger
from utils.radis_stream.message_processor import MessageProcessor
from utils.radis_stream.redis_manager import redis_manager


class MessageService:
    """消息服务主类"""

    def __init__(self):
        self.is_running = False
        self.tasks = []
        self.exit_stack = AsyncExitStack()
        self.stop_event = asyncio.Event()  # 添加停止事件

    async def start(self) -> None:
        """启动消息服务"""
        self.is_running = True
        logger.info("启动Redis Stream消息服务...")

        try:
            # 初始化Redis连接
            await redis_manager.initialize()
            logger.info("Redis连接初始化成功")

            # 创建消息处理包装器
            async def message_handler_wrapper(message_data):
                """包装消息处理器，包含监控统计"""
                try:
                    result = await MessageProcessor.process_message(message_data)
                    if result:
                        health_monitor.increment_processed()
                    else:
                        health_monitor.increment_error()
                    return result
                except Exception as e:
                    health_monitor.increment_error()
                    logger.error(f"消息处理包装器异常: {e}")
                    return False

            # 启动消息消费任务（带自动重启机制）
            async def consumer_with_restart():
                """带自动重启机制的消息消费任务"""
                while self.is_running and not self.stop_event.is_set():
                    try:
                        await redis_manager.consume_messages(message_handler_wrapper, self.stop_event)
                    except Exception as e:
                        logger.error(f"消息消费任务异常: {e}")
                        if self.is_running and not self.stop_event.is_set():  # 只有在服务运行时才重启
                            logger.info("5秒后尝试重启消息消费任务...")
                            await asyncio.sleep(5)
                        else:
                            break

            consumer_task = asyncio.create_task(consumer_with_restart())
            self.tasks.append(consumer_task)

            # 启动健康监控任务
            monitor_task = asyncio.create_task(health_monitor.start_monitoring_loop())
            self.tasks.append(monitor_task)

            logger.info("消息服务启动完成，开始处理消息...")
            
            # 不再等待所有任务完成，让服务在后台运行
            # 这样可以避免阻塞 FastAPI 应用的启动
            # await asyncio.gather(*self.tasks, return_exceptions=True)
        except Exception as e:
            logger.error(f"服务启动失败: {e}")
            await self.stop()
            raise

    async def stop(self) -> None:
        """优雅停止服务"""
        if not self.is_running:
            return

        self.is_running = False
        self.stop_event.set()  # 设置停止事件
        logger.info("正在停止消息服务...")

        # 取消所有任务
        for task in self.tasks:
            if not task.done():
                task.cancel()

        # 等待任务结束
        if self.tasks:
            await asyncio.gather(*self.tasks, return_exceptions=True)

        # 关闭Redis连接
        await redis_manager.close()

        logger.info("消息服务已停止")

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        await self.stop()
        
    def get_status(self) -> dict:
        """获取服务状态"""
        return {
            "is_running": self.is_running,
            "tasks_count": len(self.tasks),
            "tasks": [
                {
                    "task_id": id(task),
                    "done": task.done(),
                    "cancelled": task.cancelled()
                }
                for task in self.tasks
            ],
            "stop_event_set": self.stop_event.is_set()
        }


async def stop_service(signal_name: str, service: MessageService):
    """优雅关闭处理"""
    logger.info(f"收到信号 {signal_name}，正在关闭服务...")
    await service.stop()
    sys.exit(0)


async def start_service():
    """主函数"""
    # 注册信号处理
    service = MessageService()
    for sig in [signal.SIGTERM, signal.SIGINT]:
        signal.signal(sig, lambda s, f: asyncio.create_task(stop_service(sig.name, service)))

    try:
        async with service:
            await service.start()
    except KeyboardInterrupt:
        logger.info("收到键盘中断信号")
    except Exception as e:
        logger.error(f"服务运行异常: {e}")
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(start_service())
