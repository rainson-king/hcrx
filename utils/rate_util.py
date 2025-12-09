from datetime import timedelta
from functools import wraps
from typing import Callable, Optional

from utils.log_util import logger


def rate_limiter(
        limit: int = 5,
        period: timedelta = timedelta(minutes=1),
        key_prefix: str = "api_limit",
        identifier_fn: Callable[[tuple[any, ...], dict[str, any]], str] = lambda args, kwargs: kwargs['phonenumber'],
        exception_instance: Optional[Exception] = None
):
    """
    通用接口频率限制装饰器
    :param limit: 时间窗口内允许的最大请求数
    :param period: 时间窗口长度
    :param key_prefix: Redis键前缀
    :param identifier_fn: 获取请求标识的函数，默认使用客户端IP
    :param exception_instance: 异常类型
    """

    def decorator(func):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            # 获取请求唯一标识
            identifier = identifier_fn(args, kwargs)

            # 构建Redis键
            redis_key = f"{key_prefix}:{identifier}"
            from server import redis_instance as aioredis

            # 使用Redis管道保证原子操作
            async with aioredis.pipeline() as pipe:
                try:
                    await pipe.incr(redis_key)
                    await pipe.expire(redis_key, int(period.total_seconds()))
                    current_count, _ = await pipe.execute()
                except Exception as e:
                    logger.exception(f'发送验证码时redis操作异常: {e}')
                    raise exception_instance

            if current_count > limit:
                raise exception_instance
            return await func(*args, **kwargs)

        return wrapper

    return decorator
