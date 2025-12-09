import asyncio
import functools
import inspect
import time
from sqlalchemy.orm.exc import StaleDataError

from utils.log_util import logger


def cls_retry(retry_times: int = 3, retry_delay: int = 200, error_type=StaleDataError):
    """
    类方法重试装饰器工厂函数

    参数:
        retry_times: 最大重试次数，默认3
        retry_delay: 重试延迟时间（单位：毫秒），默认200ms
        error_type: 触发重试的异常类型，默认StaleDataError

    返回:
        decorator: 装饰器函数，用于装饰类方法
    """

    def decorator(func):
        is_coroutine = inspect.iscoroutinefunction(func)

        @functools.wraps(func)
        def sync_wrapper(*args, **kwargs):
            i = 0
            while True:
                try:
                    result = func(*args, **kwargs)
                    return result
                except Exception as err:
                    if not isinstance(err, error_type):
                        raise err
                    logger.error(f"执行方法失败,错误类型:{error_type.__name__},{func.__name__},重试:{i}")
                    time.sleep(retry_delay / 1000)
                    i += 1
                    if i >= retry_times:
                        raise err

        @functools.wraps(func)
        async def async_wrapper(*args, **kwargs):
            i = 0
            while True:
                try:
                    result = await func(*args, **kwargs)
                    return result
                except Exception as err:
                    if not isinstance(err, error_type):
                        raise err
                    logger.error(f"执行方法失败,错误类型:{error_type.__name__},{func.__name__},重试:{i}")
                    await asyncio.sleep(retry_delay / 1000)
                    i += 1
                    if i >= retry_times:
                        raise err

        return async_wrapper if is_coroutine else sync_wrapper

    return decorator


# @cls_retry(retry_times=3, retry_delay=2000)
def test(cls):
    print(f"test sync {cls}")
    raise StaleDataError("test sync error")


# @cls_retry(retry_times=3, retry_delay=2000)
async def test_async(cls):
    print(f"test async {cls}")
    raise StaleDataError("test async error")


if __name__ == '__main__':
    # try:
    #     test(1)
    # except Exception as e:
    #     print(str(e))
    # try:
    #     asyncio.run(test_async(1))
    # except Exception as e:
    #     print(str(e))
    cls_retry(retry_times=2, retry_delay=2000)(test)(2)

