import time
from datetime import datetime, timezone
from functools import wraps
from typing import Optional


class TimeUtils:
    @staticmethod
    def get_iso_time(use_utc: bool = False, timespec: str = 'microseconds') -> str:
        """
        获取 ISO 8601 格式的时间字符串

        Args:
            use_utc: 是否使用 UTC 时间
            timespec: 时间精度 ('auto', 'hours', 'minutes', 'seconds', 'milliseconds', 'microseconds')

        Returns:
            ISO 格式的时间字符串
        """
        if use_utc:
            dt = datetime.now(timezone.utc)
        else:
            dt = datetime.now()

        return dt.isoformat(timespec=timespec)

    @staticmethod
    def get_timestamp() -> str:
        """获取当前时间戳（兼容你的需求）"""
        return datetime.now().isoformat(timespec='microseconds')

    @staticmethod
    def format_specific_time(year: int, month: int, day: int,
                             hour: int, minute: int, second: int,
                             microsecond: int = 0) -> str:
        """格式化特定时间为 ISO 格式"""
        dt = datetime(year, month, day, hour, minute, second, microsecond)
        return dt.isoformat(timespec='microseconds')
