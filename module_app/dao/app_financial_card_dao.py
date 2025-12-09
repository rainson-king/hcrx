import json
from datetime import datetime
from typing import Union, List, Tuple, Any, Sequence

from sqlalchemy import select, update, desc, and_, or_,func, Row, RowMapping, String, Integer
from sqlalchemy.ext.asyncio import AsyncSession

from module_app.entity.do.app_financial_card_do import AppFinancialCard, AppUserClickProductRecord
from module_app.entity.vo.app_financial_card_vo import AppFinancialCardQueryModel, ClickProductReqModel, CreateAppFinancialCardModel
from utils.common_util import get_uuid
from utils.page_util import PageUtil


class AppFinancialCardDao:
    @classmethod
    async def get_by_id(cls, db: AsyncSession, card_id: str) -> AppFinancialCard:
        """
        根据ID查询融资卡片信息

        :param db: 异步数据库会话对象
        :param card_id: 融资卡片ID
        :return: 匹配的 AppFinancialCard 对象
        """
        return (
            await db.execute(
                select(AppFinancialCard).where(
                    AppFinancialCard.id == card_id,
                    AppFinancialCard.status == 1
                )
            )
        ).scalars().first()

    #根据用户id查询融资卡片信息
    @classmethod
    async def get_by_user_id(cls, db: AsyncSession, user_id: str) -> List[AppFinancialCard]:
        """
        根据用户ID查询融资卡片信息

        :param db: 异步数据库会话对象
        :param user_id: 用户ID
        :return: 匹配的 AppFinancialCard 对象列表
        """
        return (
            await db.execute(
                select(AppFinancialCard).where(
                    AppFinancialCard.user_id == user_id,
                    AppFinancialCard.status == 1
                ).order_by(
                    desc(AppFinancialCard.create_time)#根据创建时间降序排列
                ).limit(1)
            )
        ).scalars().all()
    
    #查询推荐用户融资卡片信息
    @classmethod
    async def get_by_user_all(cls, db: AsyncSession, topN: int, exclude_user_list=None) -> List[AppFinancialCard]:
        """
        根据用户ID查询融资卡片信息
        :param db: 异步数据库会话对象
        :param user_id: 用户ID
        :param exclude_user_list: 排除的用户列表
        :return: 匹配的 AppFinancialCard 对象列表
        """
        # 基础查询条件：状态为1（正常）
        query = select(AppFinancialCard).where(AppFinancialCard.status == 1)

        # 如果排除用户列表不为空，添加排除条件（user_id NOT IN exclude_user_list）
        if exclude_user_list and isinstance(exclude_user_list, list) and len(exclude_user_list) > 0:
            query = query.where(AppFinancialCard.user_id.not_in(exclude_user_list))

        # 排序（创建时间降序）+ 限制数量（topN）
        query = query.order_by(desc(AppFinancialCard.create_time)).limit(topN)
        # 执行查询并返回结果
        result = await db.execute(query)
        return result.scalars().all()
    
    @classmethod
    async def add_financial_card(
            cls,
            db: AsyncSession,
            user_id: str,
            card_info: dict,
            create_time: datetime = None,
            update_time: datetime = None,
            status: int = 1,
            isComplete: int = 0
    ) -> AppFinancialCard:
        """
        添加融资卡片信息

        :param db: 异步数据库会话对象
        :param user_id: 用户ID
        :param card_info: 融资卡片信息
        :param create_time: 创建时间，默认为当前时间
        :param update_time: 更新时间，默认为当前时间
        :param status: 状态，默认为1
        :param isComplete: 是否完成，默认为0
        :return: 新创建的 AppFinancialCard 对象
        """
        if create_time is None:
            create_time = datetime.now()
        if update_time is None:
            update_time = datetime.now()

        # 紧急情况拿出来存放
        if card_info.get("urgency_state") == True:
            urgency_state = 1
        else:
            urgency_state = 0

        # 查询是否已存在该 user_id 的数据
        query = select(AppFinancialCard).where(
            AppFinancialCard.user_id == user_id,
            AppFinancialCard.status == 1  # 只查询正常状态的数据
        )
        result = await db.execute(query)
        existing_card = result.scalar_one_or_none()

        if existing_card:
            # 更新现有数据
            existing_card.card_info = card_info
            existing_card.update_time = update_time
            existing_card.urgency_state = urgency_state
            existing_card.version += 1  # 乐观锁版本号递增
            existing_card.is_complete = isComplete  # 乐观锁版本号递增
            return existing_card
        else:
            new_card = AppFinancialCard(
                id=get_uuid(),
                user_id=user_id,
                card_info=card_info,
                create_time=create_time,
                update_time=update_time,
                status=status,
                urgency_state=urgency_state,
                is_complete=isComplete,
            )
            db.add(new_card)
            return new_card

    @classmethod
    async def get_financial_card_by_user_id(
            cls,
            db: AsyncSession,
            user_id: str
    ) -> AppFinancialCard:
        """
        根据 user_id 查询金融卡片数据
        """
        query = select(AppFinancialCard).where(
            AppFinancialCard.user_id == user_id,
            AppFinancialCard.status == 1
        )
        result = await db.execute(query)
        return result.scalar_one_or_none()

    @classmethod
    async def add_financial_card_by_model(
            cls,
            db: AsyncSession,
            financial_card_model: CreateAppFinancialCardModel
    ) -> AppFinancialCard:
        """
        根据模型添加融资卡片信息

        :param db: 异步数据库会话对象
        :param financial_card_model: 融资卡片创建模型
        :return: 新创建的 AppFinancialCard 对象
        """
        return await cls.add_financial_card(
            db=db,
            user_id=financial_card_model.user_id,
            company_name=financial_card_model.company_name,
            phone_number=financial_card_model.phone_number,
            money_need=financial_card_model.money_need,
            company_debt=financial_card_model.company_debt,
            legal_person_debt=financial_card_model.legal_person_debt,
            money_use=financial_card_model.money_use,
            company_profit=financial_card_model.company_profit
        )

    @classmethod
    async def query(cls, db: AsyncSession, model: AppFinancialCardQueryModel, is_page: bool = False):
        """
        查询融资卡片信息

        :param db: 异步数据库会话对象
        :param model: 查询模型
        :param is_page: 是否分页
        :return: 查询结果
        """
        assert model, 'query is required'
        # 基础查询条件
        conditions = [
            AppFinancialCard.user_id == model.user_id if model.user_id else True,
            AppFinancialCard.company_name == model.company_name if model.company_name else True,
            AppFinancialCard.status == model.status if model.status is not None else True
        ]

        # 初始化查询
        query = select(AppFinancialCard).where(*conditions).order_by(AppFinancialCard.create_time.desc())

        return await PageUtil.paginate(db, query, model.page_num, model.page_size, is_page)

    @classmethod
    async def edit(cls, db: AsyncSession, financial_card: dict) -> None:
        """
        编辑融资卡片信息

        :param db: 异步数据库会话对象
        :param financial_card: 需要更新的融资卡片字典
        :return: None
        """
        if 'id' not in financial_card:
            raise ValueError("financial_card must contain 'id'")
        if 'update_time' not in financial_card:
            financial_card['update_time'] = datetime.now()
        await db.execute(update(AppFinancialCard), [financial_card])

    @classmethod
    async def delete(cls, db: AsyncSession, card_id: str) -> None:
        """
        删除融资卡片信息（逻辑删除）

        :param db: 异步数据库会话对象
        :param card_id: 融资卡片ID
        :return: None
        """
        financial_card = await cls.get_by_id(db, card_id)
        if financial_card:
            financial_card.status = 0
            financial_card.update_time = datetime.now()
            await db.flush()

    @classmethod
    async def delete_by_user_id(cls, db: AsyncSession, user_id: str) -> None:
        """
        删除指定用户的所有融资卡片信息（逻辑删除）

        :param db: 异步数据库会话对象
        :param user_id: 用户ID
        :return: None
        """
        financial_cards = await cls.get_by_user_id(db, user_id)
        if financial_cards:
            for card in financial_cards:
                card.status = 0
                card.update_time = datetime.now()
            await db.flush()
    
    @classmethod
    async def saveClickProduct(cls, db: AsyncSession, 
                               model: ClickProductReqModel, 
                               userId: str,
                               mobile: str):
        clickProductInfo = AppUserClickProductRecord(
            **model.model_dump(),
            mobile=mobile,
            user_id=userId,
            create_by=userId,
            create_time=datetime.now()
        )
        db.add(clickProductInfo)
        await db.flush()