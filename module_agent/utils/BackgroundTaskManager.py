import asyncio
from typing import Dict, Any, Optional
from dataclasses import dataclass


@dataclass
class BackgroundTaskManager:
    """后台任务管理器"""
    tasks: Dict[str, asyncio.Task] = None

    def __post_init__(self):
        if self.tasks is None:
            self.tasks = {}

    def start_task(self, name: str, coroutine) -> asyncio.Task:
        """启动后台任务"""
        task = asyncio.create_task(coroutine)
        self.tasks[name] = task
        return task

    async def wait_for_task(self, name: str, timeout: Optional[float] = None) -> Any:
        """等待特定任务完成"""
        if name not in self.tasks:
            raise ValueError(f"任务 {name} 不存在")

        try:
            return await asyncio.wait_for(self.tasks[name], timeout=timeout)
        except asyncio.TimeoutError:
            raise TimeoutError(f"任务 {name} 执行超时")
        finally:
            if name in self.tasks and self.tasks[name].done():
                del self.tasks[name]

    def get_task_status(self, name: str) -> str:
        """获取任务状态"""
        if name not in self.tasks:
            return "不存在"

        task = self.tasks[name]
        if task.done():
            return "已完成" if not task.cancelled() else "已取消"
        else:
            return "运行中"
