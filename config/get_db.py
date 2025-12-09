import asyncio

from config.database import async_engine, AsyncSessionLocal, Base
from module_app.entity.do.app_company_do import ApiCostInfo
from module_tool.util.url_id_model_util import INITIAL_API_COST_DATA
from utils.log_util import logger


async def get_db():
    """
    每一个请求处理完毕后会关闭当前连接，不同的请求使用不同的连接

    :return:
    """
    async with AsyncSessionLocal() as current_db:
        yield current_db


async def check_api_cost_data():
    async with AsyncSessionLocal() as session:
        for data in INITIAL_API_COST_DATA:
            existing_record = await session.get(ApiCostInfo, data['app_call_id'])
            if existing_record is None:
                new_record = ApiCostInfo(
                    app_call_id=data['app_call_id'],
                    url_name=data['url_name'],
                    cost=data['cost']
                )
                session.add(new_record)
        await session.commit()

async def init_create_table():
    """
    应用启动时初始化数据库连接

    :return:
    """
    logger.info('初始化数据库连接...')
    async with async_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    logger.info('数据库连接成功')
    asyncio.create_task(check_api_cost_data())
    logger.info('初始化ApiCostInfo表')
