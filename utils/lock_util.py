import asyncio
import functools
import os

from jinja2 import Template
from redlock import RedLock, RedLockError

from config.env import RedisConfig
from utils.log_util import logger

connection_details = [{
    'host': RedisConfig.redis_host,
    'port': RedisConfig.redis_port,
    'db': RedisConfig.redis_database,
    'password': RedisConfig.redis_password
}]


def lock(key, ttl=30000, kwargs_key=None, retry_times=3, retry_delay=200, template: Template|str = None):
    """
    redis分布式锁，基于redlock
   :param key: 唯一key，确保所有任务一致，但不与其他任务冲突
   :param ttl: 最长
   :param kwargs_key: 参数中的值
   :param retry_times: 获取锁重试次数,默认3次
   :param retry_delay: 获取锁重试延迟时间,默认200毫秒
   :param template: jinja2的模板
   :return:
   """

    def decorator(func):
        if asyncio.iscoroutinefunction(func):
            logger.info(f"执行了异步lock")
            @functools.wraps(func)
            async def wrapper(*args, **kwargs):
                try:
                    param_key = None
                    if kwargs_key:
                        assert kwargs_key in kwargs, f"lock error kwargs_key:{kwargs_key} not in kwargs"
                        param_key = kwargs[kwargs_key]
                    elif template:
                        if isinstance(template, Template):
                            param_key = template.render(args=args, kwargs=kwargs)
                        else:
                            param_key = Template(template).render(args=args, kwargs=kwargs)
                    lock_key = f"distributed_lock:{key}:{'default' if not param_key else param_key}"
                    with RedLock(
                            lock_key,
                            connection_details=connection_details,
                            ttl=ttl,
                            retry_times=retry_times,
                            retry_delay=retry_delay
                    ):
                        logger.info(f"Lock acquired for key: {lock_key}")
                        return await func(*args, **kwargs)
                except RedLockError:
                    logger.exception(f"进程: {os.getpid()}获取锁失败")

        else:
            logger.info(f"执行了同步lock")

            @functools.wraps(func)
            def wrapper(*args, **kwargs):
                try:
                    param_key = None
                    if kwargs_key:
                        assert kwargs_key in kwargs, f"lock error kwargs_key:{kwargs_key} not in kwargs"
                        param_key = kwargs[kwargs_key]
                    elif template:
                        if isinstance(template, Template):
                            param_key = template.render(args=args, kwargs=kwargs)
                        else:
                            param_key = Template(template).render(args=args, kwargs=kwargs)
                    lock_key = f"distributed_lock:{key}:{'default' if not param_key else param_key}"
                    with RedLock(
                            lock_key,
                            connection_details=connection_details,
                            ttl=ttl,
                            retry_times=retry_times,
                            retry_delay=retry_delay
                    ):
                        logger.info(f"Lock acquired for key: {lock_key}")
                        return func(*args, **kwargs)
                except RedLockError:
                    logger.error(f"Failed to acquire lock for key: {lock_key}")
                    print(f"进程: {os.getpid()}获取任务失败")
        return wrapper

    return decorator
