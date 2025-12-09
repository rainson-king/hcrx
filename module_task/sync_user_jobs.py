from config.get_db import get_db

from module_app.service.app_common_service import SyncUserJobService


async def sync_user_interval(*args, **kwargs):
    """
    间隔同步数据
    :param args:
    :param kwargs:
    :return:
    """
    async for db in get_db():
        await SyncUserJobService.sync_user_interval(db, interval=5)

async def sync_user_all(*args, **kwargs):
    """
    同步全量数据
    :param args:
    :param kwargs:
    :return:
    """
    async for db in get_db():
        await SyncUserJobService.sync_user_all(db)


async def sync_user_second(*args, **kwargs):
    """
    二次同步失败数据
    :param args:
    :param kwargs:
    :return:
    """
    async for db in get_db():
        await SyncUserJobService.sync_user_second(db)
