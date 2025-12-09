from config.get_db import get_db
from module_app.service.app_monney_service import AppMoneyService


async def notify_feishu_money_alert(*args, **kwargs):
    '''
    通知飞书金额预警
    '''
    async for db in get_db():
        level = 1
        if kwargs.get('level'):
            level = kwargs['level']
        await AppMoneyService.getApiCallCostSum(db, level=level)


async def notify_feishu_money_alert_two(*args, **kwargs):
    '''
    通知飞书金额预警
    '''
    async for db in get_db():
        level = 2
        if kwargs.get('level'):
            level = kwargs['level']
        await AppMoneyService.getApiCallCostSum(db, level=level)


async def notify_feishu_money_alert_three(*args, **kwargs):
    '''
    通知飞书金额预警
    '''
    async for db in get_db():
        level = 3
        if kwargs.get('level'):
            level = kwargs['level']
        await AppMoneyService.getApiCallCostSum(db, level=level)


async def notify_feishu_high_Call(*args, **kwargs):
    '''
    通知飞书高频调用
    '''
    async for db in get_db():
        await AppMoneyService.get_high_calls(db)


async def notify_feishu_hour_Call(*args, **kwargs):
    '''
    通知飞书每小时预警
    '''
    async for db in get_db():

        hours = 1
        if kwargs.get('hour'):
            hours = kwargs['hour']
        await AppMoneyService.get_hour_calls(db, hours=hours)


async def notify_feishu_days_Call(*args, **kwargs):
    '''
    通知飞书每天预警
    '''
    async for db in get_db():
        await AppMoneyService.get_days_calls(db)
