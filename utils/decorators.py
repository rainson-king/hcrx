import asyncio
import time
import functools

from utils.log_util import logger


def time_logger(func):
    """Log execution time for sync or async functions using project logger."""
    if asyncio.iscoroutinefunction(func):

        @functools.wraps(func)
        async def async_wrapper(*args, **kwargs):
            start_time = time.perf_counter()
            try:
                return await func(*args, **kwargs)
            finally:
                elapsed = time.perf_counter() - start_time
                logger.info(f"Method: {func.__name__} executed in {elapsed:.4f} seconds")

        return async_wrapper

    @functools.wraps(func)
    def sync_wrapper(*args, **kwargs):
        start_time = time.perf_counter()
        try:
            return func(*args, **kwargs)
        finally:
            elapsed = time.perf_counter() - start_time
            logger.info(f"Method: {func.__name__} executed in {elapsed:.4f} seconds")

    return sync_wrapper

