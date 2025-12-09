from datetime import datetime

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from module_admin.entity.do.role_do import SysRole, SysRoleDept, SysRoleMenu  # noqa: F401
from module_app.entity.do.app_agent_do import AppAgent
from module_app.entity.vo.app_agent_vo import AppAgentQueryModel
from utils.page_util import PageUtil


class AppAgentDao:
    @classmethod
    async def query(cls, db: AsyncSession, query_model: AppAgentQueryModel, is_page: bool = True):
        query = (
            select(AppAgent)
            .where(
                AppAgent.agent_name.like(f'%{query_model.agent_name}%') if query_model.agent_name else True,
                AppAgent.status == query_model.status if query_model.status is not None else True,
            )
            .order_by(AppAgent.sort)
        )
        return await PageUtil.paginate(db, query, query_model.page_num, query_model.page_size, is_page)

    @classmethod
    async def add(cls, db: AsyncSession, app_agent: AppAgent):
        if app_agent.create_time is None:
            app_agent.create_time = datetime.now()
        if app_agent.create_time is None:
            app_agent.update_time = datetime.now()
        db.add(app_agent)
        await db.flush()
        return app_agent

    @classmethod
    async def get_by_name(cls, db: AsyncSession, agent_name: str) -> AppAgent:
        assert agent_name, 'agent_name is required'
        return (await db.execute(select(AppAgent).where(AppAgent.agent_name == agent_name))).scalars().first()

    @classmethod
    async def get_by_id(cls, db: AsyncSession, agent_id: str) -> AppAgent:
        assert id, 'id is required'
        return (await db.execute(select(AppAgent).where(AppAgent.id == agent_id))).scalars().first()

    @classmethod
    async def edit(cls, db: AsyncSession, app_agent: dict) -> None:
        """
        编辑用户数据库操作

        :param db: orm对象
        :param app_agent: 需要更新的用户字典
        :return:
        """
        assert 'id' in app_agent, 'id is required'
        if 'update_time' not in app_agent:
            app_agent['update_time'] = datetime.now()
        await db.execute(update(AppAgent), [app_agent])
