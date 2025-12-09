from sqlalchemy import select, update, func, case
from sqlalchemy.ext.asyncio import AsyncSession

from module_admin.entity.do.dept_do import SysDept
from module_admin.entity.do.partner_do import SysPartner, SysPartnerUser, SysPartnerProduct
from module_admin.entity.do.user_do import SysUser
from module_admin.entity.vo.partner_vo import PartnerQueryModel, PartnerModel, PartnerUserQueryModel, PartnerUserModel, \
    PartnerProductQueryModel, \
    PartnerProductModel, PartnerTagModel, PartnerCountModel
from utils.page_util import PageUtil, PageRespModel


class PartnerDao:
    @classmethod
    async def create_partner(cls, db: AsyncSession, **kwargs) -> SysPartner | None:
        sysPartner = SysPartner(**kwargs)
        db.add(sysPartner)
        await db.flush()
        return sysPartner

    @classmethod
    async def get_by_id(cls, db: AsyncSession, partner_id: str) -> SysPartner | None:
        return (
            await db.execute(
                select(
                    SysPartner
                ).where(
                    SysPartner.id == partner_id
                )
            )
        ).scalar()

    @classmethod
    async def query_partner(
            cls, db: AsyncSession,
            model: PartnerQueryModel,
            is_page: bool = True
    ) -> PageRespModel[PartnerModel] | list[PartnerModel] | None:
        """
        分页查询
        """
        query = select(
            SysPartner, SysDept
        ).join(
            SysDept, SysDept.dept_id == SysPartner.dept_id
        ).where(
            SysDept.dept_name == model.dept_name if model.dept_name else True,
            SysDept.status == model.status if model.status is not None else True,
            SysPartner.type == model.type if model.type is not None else True,
            SysPartner.id == model.id if model.id else True,
            SysPartner.bank_name == model.bank_name if model.bank_name else True,
        ).order_by(
            SysPartner.create_time.desc()
        )

        def row_callback(result):
            return [
                PartnerModel.model_construct(
                    **x[0].__dict__,
                    dept_name=x[1].dept_name,
                    status=x[1].status
                ) for x in result
            ]

        return await PageUtil.paginate(db, query, model.page_num, model.page_size, is_page, row_callback=row_callback)

    @classmethod
    async def update_partner(cls, db: AsyncSession, **kwargs) -> None:
        await db.execute(
            update(SysPartner), [kwargs]
        )

    @classmethod
    async def create_partner_user(
            cls,
            db: AsyncSession,
            **kwargs
    ):
        """
        创建合作商用户
        """
        user = SysPartnerUser(**kwargs)
        db.add(user)
        await db.flush()
        return user

    @classmethod
    async def get_model_by_id(cls, db: AsyncSession, partner_id: str) -> PartnerModel | None:
        row = (
            await db.execute(
                select(
                    SysPartner, SysDept
                ).join(
                    SysDept, SysDept.dept_id == SysPartner.dept_id
                ).where(
                    SysPartner.id == partner_id
                )
            )
        ).first()
        if row:
            return PartnerModel.model_construct(
                **row[0].__dict__,
                dept_name=row[1].dept_name,
                status=row[1].status
            )
        return None

    @classmethod
    async def query_partner_user(cls, query_db: AsyncSession, model: PartnerUserQueryModel, is_page):
        query = select(
            SysPartnerUser, SysUser, SysDept, SysPartner
        ).join(
            SysUser, SysUser.user_id == SysPartnerUser.user_id
        ).join(
            SysPartner, SysPartner.id == SysPartnerUser.partner_id
        ).join(
            SysDept, SysDept.dept_id == SysPartner.dept_id
        ).where(
            SysPartnerUser.employ_year == model.employ_year if model.employ_year else True,
            SysPartnerUser.customer_served == model.customer_served if model.customer_served else True,
            SysPartnerUser.partner_id == model.partner_id if model.partner_id else True,
            SysPartnerUser.id == model.id if model.id else True,
            SysUser.status == model.status if model.status else True,
            SysUser.nick_name == model.nick_name if model.nick_name else True,
            SysUser.phonenumber == model.phonenumber if model.phonenumber else True,
            SysPartnerUser.user_id == model.user_id if model.user_id else True,
            SysPartnerUser.user_id.in_(model.user_ids) if model.user_ids else True
        ).order_by(
            SysPartnerUser.create_time.desc()
        )

        def row_callback(result):
            return [
                PartnerUserModel.model_construct(
                    **x[0].__dict__,
                    nick_name=x[1].nick_name,
                    phonenumber=x[1].phonenumber,
                    status=x[1].status,
                    avatar=x[1].avatar,
                    dept_name=x[2].dept_name,
                ) for x in result
            ]

        return await PageUtil.paginate(
            query_db, query, model.page_num, model.page_size, is_page, row_callback=row_callback
        )

    @classmethod
    async def get_partner_user_model_by_id(
            cls,
            query_db: AsyncSession,
            partner_user_id: str
    ) -> PartnerUserModel | None:
        result = await cls.query_partner_user(query_db, PartnerUserQueryModel.model_construct(id=partner_user_id),
                                              False)
        return result[0] if result else None

    @classmethod
    async def get_partner_user_by_id(cls, query_db: AsyncSession, partner_user_id: str):
        return (await query_db.execute(
            select(
                SysPartnerUser
            ).where(
                SysPartnerUser.id == partner_user_id
            )
        )).scalars().first()

    @classmethod
    async def update_partner_user(
            cls,
            db: AsyncSession,
            **kwargs,
    ):
        await db.execute(
            update(SysPartnerUser), [kwargs]
        )

    @classmethod
    async def query_product(cls, query_db: AsyncSession, model: PartnerProductQueryModel, is_page: bool):
        query = select(
            SysPartnerProduct, SysDept
        ).join(
            SysDept, SysDept.dept_id == SysPartnerProduct.dept_id
        ).where(
            SysPartnerProduct.id == model.id if model.id else True,
            SysPartnerProduct.name == model.name if model.name else True,
            SysPartnerProduct.partner_id == model.partner_id if model.partner_id else True,
            SysPartnerProduct.name.like(model.keyword) or SysPartnerProduct.desc.like(
                model.keyword) if model.keyword else True,
            SysPartnerProduct.id.in_(model.partner_ids) if model.partner_ids else True,
            SysPartnerProduct.status == model.status if model.status else True,
        ).order_by(
            SysPartnerProduct.create_time.desc()
        )

        def removeTags(x):
            del x.tags
            return x

        def row_callback(result):
            return [
                PartnerProductModel.model_construct(
                    tags=[
                        PartnerTagModel(
                            **tag
                        ) for tag in x[0].tags
                    ],
                    **removeTags(x[0]).__dict__,
                    dept_name=x[1].dept_name
                ) for x in result
            ]

        return await PageUtil.paginate(
            query_db, query, model.page_num, model.page_size, is_page, row_callback=row_callback
        )

    @classmethod
    async def create_partner_product(cls, db: AsyncSession, **kwargs):
        product = SysPartnerProduct(**kwargs)
        db.add(product)
        await db.flush()
        return product

    @classmethod
    async def get_product_model_by_id(cls, db: AsyncSession, partner_product_id: str) -> PartnerProductModel | None:
        result = await cls.query_product(db, PartnerProductQueryModel(id=partner_product_id), False)
        return result[0] if result else None

    @classmethod
    async def get_product_by_id(cls, db: AsyncSession, partner_product_id: str):
        return (
            await db.execute(
                select(
                    SysPartnerProduct
                ).where(
                    SysPartnerProduct.id == partner_product_id
                )
            )
        ).scalars().first()

    @classmethod
    async def update_partner_product(cls, db: AsyncSession, partner_product_id: str, **kwargs):
        pro = await cls.get_product_by_id(db, partner_product_id)
        for k, v in kwargs.items():
            setattr(pro, k, v)

    @classmethod
    async def get_user_by_user_id(cls, query_db: AsyncSession, user_id: int) -> PartnerUserModel | None:
        result = await cls.query_partner_user(query_db, PartnerUserQueryModel.model_construct(user_id=user_id), False)
        return result[0] if result else None

    @classmethod
    async def get_partner_id_by_partner(cls, query_db: AsyncSession, partner_id: str):
        stmt = (
            select(
                SysPartner.bank_name,
                SysPartner.type,
                SysPartner.create_time,
                func.count(SysPartnerUser.id).label('total_users'),
                func.sum(case((SysUser.status == '0', 1), else_=0)).label('active_users')
            )
            .join(SysPartnerUser, SysPartner.id == SysPartnerUser.partner_id)
            .join(SysUser, SysPartnerUser.user_id == SysUser.user_id)
            .where(SysPartner.id == partner_id)
            .group_by(SysPartner.id)
        )

        result = await query_db.execute(stmt)
        row = result.first()

        if not row:
            return None

        return {
            "bank_name": row.bank_name,
            "type": row.type,
            "create_time": row.create_time,
            "total_users": row.total_users or 0,
            "active_users": row.active_users or 0,
        }

    @classmethod
    async def query_count_partner(
            cls, db: AsyncSession,
            model: PartnerQueryModel,
            is_page: bool = True
    ) -> PageRespModel[PartnerCountModel] | list[PartnerCountModel] | None:
        """
        分页查询供应商 + 总人数 + 激活人数 + 创建时间
        """
        user_subquery = (
            select(
                SysPartnerUser.partner_id,
                func.count(SysPartnerUser.id).label("total_users"),
                func.sum(case((SysUser.status == "0", 1), else_=0)).label("active_users")
            ).join(SysUser, SysPartnerUser.user_id == SysUser.user_id)
            .group_by(SysPartnerUser.partner_id)
            .subquery()
        )

        query = (select(
            SysPartner,
            SysDept,
            user_subquery.c.total_users,
            user_subquery.c.active_users
        ).join(
            SysDept, SysDept.dept_id == SysPartner.dept_id
        ).outerjoin(
            user_subquery, SysPartner.id == user_subquery.c.partner_id
        ).where(
            SysDept.dept_name == model.dept_name if model.dept_name else True,
            SysDept.status == model.status if model.status is not None else True,
            SysPartner.type == model.type if model.type is not None else True,
            SysPartner.id == model.id if model.id else True,
            SysPartner.bank_name == model.bank_name if model.bank_name else True,
        ).order_by(
            SysPartner.create_time.desc()
        ))

        def row_callback(result):
            return [
                PartnerCountModel.model_construct(
                    **x[0].__dict__,
                    dept_name=x[1].dept_name,
                    status=x[1].status,
                    all_count=x[2] or 0,
                    active_count=x[3] or 0
                ) for x in result
            ]

        return await PageUtil.paginate(db, query, model.page_num, model.page_size, is_page, row_callback=row_callback)

    # 入驻部分补充
    @classmethod
    async def get_partner_by_name(cls, db: AsyncSession, partner_name: str, partner_type: str) -> SysPartner | None:
        return (
            await db.execute(
                select(
                    SysPartner,
                    SysDept
                ).join(
                    SysDept, SysDept.dept_id == SysPartner.dept_id
                ).where(
                    SysDept.dept_name == partner_name,
                    SysPartner.type == partner_type,
                )
            )
        ).scalar()

    @classmethod
    async def get_partner_user_by_name(cls, query_db: AsyncSession, partner_user_name: str):
        return (await query_db.execute(
            select(
                SysPartnerUser,
                SysUser
            ).join(
                SysUser, SysPartnerUser.user_id == SysUser.user_id
            ).where(
                SysUser.user_name == partner_user_name
            )
        )).scalars().first()

    @classmethod
    async def update_sys_users(cls, query_db: AsyncSession, user_id, relation_app_user_id):
        stmt = update(SysUser).where(SysUser.user_id == user_id).values(relation_app_user_id=relation_app_user_id)
        await query_db.execute(stmt)

