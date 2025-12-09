from config.get_db import get_db

from module_app.service.app_company_service import AppCompanyService


async def notify_node_sever(*args, **kwargs):
    '''
    通知node端 授权数据拉取成功
    '''
    async for db in get_db():
        await AppCompanyService.notify_node_server(db, *args, **kwargs)


async def repull_wfq_data(*args, **kwargs):
    '''
    重新拉取微风企数据
    '''
    async for db in get_db():
        await AppCompanyService.repull_wfq_data(db, *args, **kwargs)


async def repull_wfq_report(*args, **kwargs):
    '''
    重新拉取微风企报告
    '''
    async for db in get_db():
        await AppCompanyService.repull_report_generated(db, *args, **kwargs)