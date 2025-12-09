# health_monitor.py
import asyncio
import logging
import time
from typing import Dict, Any, Optional
from utils.radis_stream.redis_manager import redis_manager
from utils.log_util import logger


class HealthMonitor:
    def __init__(self):
        self._monitoring_task: Optional[asyncio.Task] = None
        self._is_running = False
        self._shutdown_event = asyncio.Event()
        self.start_time = time.time()
        self.processed_count = 0
        self.error_count = 0

    async def get_health_status(self) -> Dict[str, Any]:
        """获取健康状态"""
        try:
            stream_info = await redis_manager.get_stream_info()

            return {
                'status': 'healthy',
                'uptime': int(time.time() - self.start_time),
                'processed_messages': self.processed_count,
                'error_count': self.error_count,
                'stream_info': stream_info,
                'timestamp': time.time()
            }
        except Exception as e:
            logger.error(f"获取健康状态失败: {e}")
            return {'status': 'unhealthy', 'error': str(e)}

    def increment_processed(self):
        """增加处理计数"""
        self.processed_count += 1

    def increment_error(self):
        """增加错误计数"""
        self.error_count += 1

    async def start_monitoring_loop(self):
        """启动监控循环"""
        # return
        if self._is_running:
            logger.warning("Monitoring loop is already running")
            return

        self._is_running = True
        self._shutdown_event.clear()

        while not self._shutdown_event.is_set():
            try:
                health_status = await self.get_health_status()

                # 记录监控日志（生产环境可推送到监控系统）
                if health_status['status'] == 'healthy':
                    logger.debug(f"系统健康状态: {health_status}")
                else:
                    logger.error(f"系统异常: {health_status}")
                    # 可以添加告警逻辑
                    await self._send_alert(health_status)

                # 使用 asyncio.wait_for 添加超时控制
                try:
                    await asyncio.wait_for(
                        self._shutdown_event.wait(),
                        timeout=10
                    )
                    break
                except asyncio.TimeoutError:
                    continue

            except asyncio.CancelledError:
                logger.info("Monitoring loop cancelled")
                break
            except Exception as e:
                logger.error(f"监控循环异常: {e}")
                # 异常时等待，但要检查是否收到关闭信号
                try:
                    await asyncio.wait_for(
                        self._shutdown_event.wait(),
                        timeout=60
                    )
                    break
                except asyncio.TimeoutError:
                    continue

    async def stop_monitoring(self):
        """停止监控循环"""
        self._shutdown_event.set()
        self._is_running = False
        if self._monitoring_task:
            self._monitoring_task.cancel()
            try:
                await self._monitoring_task
            except asyncio.CancelledError:
                pass

    async def _send_alert(self, health_status: dict):
        """发送告警（可选实现）"""
        # 实现告警逻辑
        pass


health_monitor = HealthMonitor()
