from sqlalchemy.ext.asyncio import AsyncSession

from exceptions.exception import ServiceException
from module_app.dao.app_agent_dao import AppAgentDao
from module_app.entity.do.app_agent_do import AppAgent
from module_app.entity.vo.app_agent_vo import AppAgentQueryModel, AppAgentAddModel, AppAgentModel, AppAgentUpdateModel
from utils.common_util import get_uuid


class AppAgentService:
    @classmethod
    async def query(
            cls, query_db: AsyncSession, query: AppAgentQueryModel, is_page=True
    ):
        return await AppAgentDao.query(query_db, query, is_page)

    @classmethod
    async def add(cls, db: AsyncSession, add_agent: AppAgentAddModel, create_by: str) -> AppAgentModel:
        app_agent = AppAgent(**add_agent.model_dump())
        if await cls.check_name_unique(db, app_agent.agent_name):
            raise ServiceException(message="agent名称已存在")
        try:
            app_agent.id = get_uuid()
            app_agent.create_by = create_by
            app_agent.update_by = create_by
            await AppAgentDao.add(db, app_agent)
            app_agent_id = app_agent.id
            await db.commit()
            return await cls.get_model_by_id(db, app_agent_id)
        except Exception as e:
            await db.rollback()
            raise e

    @classmethod
    async def get_model_by_id(cls, db: AsyncSession, agent_id: str) -> AppAgentModel:
        return AppAgentModel().model_construct(**(await cls.get_by_id(db, agent_id)).__dict__)

    @classmethod
    async def get_by_id(cls, db: AsyncSession, agent_id: str) -> AppAgent:
        return await AppAgentDao.get_by_id(db, agent_id)

    @classmethod
    async def check_name_unique(cls, db:AsyncSession, agent_name:str, self_agent_id:str=None) -> bool:
        app_agent= await AppAgentDao.get_by_name(db, agent_name)
        if app_agent is not None:
            # 当查到相同名称的
            if self_agent_id is None or self_agent_id!=app_agent.id:
                #如果数据库中有一个不是此ID的
                return True
        return False

    @classmethod
    async def update(cls, db: AsyncSession, model: AppAgentUpdateModel, update_by: str) -> AppAgentModel:
        if model.agent_name is not None:
            #检查名称是否重复
            if await cls.check_name_unique(db, model.agent_name, model.id):
                raise ServiceException(message="agent名称已存在")
        update_agent=model.model_dump(exclude_unset=True)
        update_agent['update_by'] = update_by
        try:
            await AppAgentDao.edit(db, update_agent)
            await db.commit()
            return await cls.get_model_by_id(db, update_agent['id'])
        except Exception as e:
            await db.rollback()
            raise e
