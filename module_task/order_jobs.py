from datetime import timedelta

from config.get_db import get_db
from module_app.service.app_order_service import AppOrderService


async def auto_cancel_expire_order(*args, **kwargs):
    async for db in get_db():
        delay_time = timedelta(minutes=15)
        if kwargs:
            delay_time = timedelta(**kwargs)
        await AppOrderService.cancel_order_by_expire_time(db, delay_time=delay_time)
