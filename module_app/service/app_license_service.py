from datetime import datetime, timedelta
from typing import Any, Union

from dateutil.relativedelta import relativedelta
from fastapi import Request
from sqlalchemy import select, update, func
from sqlalchemy.ext.asyncio import AsyncSession

from module_app.entity.do.app_license_do import AppLicense, AppLicenseActive
from module_app.entity.do.app_user_do import AppUser
from module_app.entity.vo.app_license_vo import AppLicenseCreateModel, AppLicenseModel, AppLicenseQueryModel, \
    AppLicenseExchangeModel, AppLicenseActiveQueryModel
from module_app.service.app_user_service import AppUserService
from utils.common_util import get_sysconfig, AssertUtil
from utils.common_util import get_uuid
from utils.log_util import logger
from utils.page_util import PageUtil



class AppLicenseDao:

    @classmethod
    async def create(
            cls,
            db: AsyncSession,
            model: AppLicenseCreateModel,
            user_id: str,
            create_by: str
    ) -> AppLicense:
        app_license = AppLicense(
            id=get_uuid(),
            create_by=create_by,
            update_by=create_by,
            user_id=user_id,
            license_code=get_uuid().upper(),
            create_time=datetime.now(),
            update_time=datetime.now(),
            **model.model_dump(exclude_unset=True)
        )
        db.add(app_license)
        await db.flush()
        return app_license

    @classmethod
    async def get_by_id(cls, db: AsyncSession, license_id: str) -> AppLicense:
        AssertUtil.true_service(license_id, "id is require")
        return (await db.execute(select(AppLicense).where(AppLicense.id == license_id))).scalars().first()

    @classmethod
    async def update(cls, db: AsyncSession, param: dict):
        AssertUtil.true_service('id' in param, "param must contain 'id'")
        if 'update_time' not in param:
            param['update_time'] = datetime.now()
        await db.execute(update(AppLicense), [param])

    @classmethod
    async def query(
            cls,
            db: AsyncSession,
            model: AppLicenseQueryModel,
            is_page: bool = True,
            order_by: callable = AppLicense.create_time.desc
    ):
        assert model, 'model is required'
        query = select(AppLicense, AppUser).join(
            AppUser, AppUser.id == AppLicense.user_id
        ).where(
            AppLicense.phonenumber == model.phonenumber if model.phonenumber else True,
            AppLicense.status == model.status if model.status is not None else True,
            AppLicense.is_delete == model.is_delete if model.is_delete is not None else True,
            AppLicense.license_code == model.license_code if model.license_code else True,
        ).order_by(order_by())
        return await PageUtil.paginate(db, query, model.page_num, model.page_size, is_page)

    @classmethod
    async def query_user_license(cls, db: AsyncSession, user_id: str, license_id: str):
        """
        取用户 处于激活的到期时间最晚的授权码
        """
        assert license_id, "license_id is required"
        assert user_id, "user_id is required"
        return (
            await db.execute(
                select(AppLicense).where(
                    AppLicense.user_id == user_id,
                    AppLicense.status == 1,
                    AppLicense.is_delete == 0,
                    AppLicense.id != license_id
                ).order_by(
                    AppLicense.end_time.desc()
                ).offset(0).limit(1)
            )
        ).scalars().first()

    @classmethod
    async def get_by_license_code(cls, db: AsyncSession, license_code: str) -> AppLicense:
        AssertUtil.true_service(license_code, "license_code is require")
        return (await db.execute(select(AppLicense).where(AppLicense.license_code == license_code))).scalars().first()

    @classmethod
    async def add_active(cls, db: AsyncSession, **kwargs):
        app_license_active = AppLicenseActive(**kwargs)
        db.add(app_license_active)
        await db.flush()
        return app_license_active

    @classmethod
    async def query_active(
            cls,
            db: AsyncSession,
            model: AppLicenseActiveQueryModel,
            is_page: bool = True,
            order_by: callable = AppLicenseActive.create_time.desc
    ):
        query = select(AppLicenseActive).where(
            AppLicenseActive.license_id == model.license_id if model.license_id else True,
            AppLicenseActive.user_id == model.user_id if model.user_id else True,
            AppLicenseActive.license_id != model.not_license_id if model.not_license_id else True,
        ).order_by(order_by())
        return await PageUtil.paginate(db, query, model.page_num, model.page_size, is_page)

    @classmethod
    async def get_active_by_id(cls, db: AsyncSession, active_id: str) -> AppLicenseActive:
        return (await db.execute(select(AppLicenseActive).where(AppLicenseActive.id == active_id))).scalars().first()


class AppLicenseService:
    @classmethod
    async def create(
            cls,
            db: AsyncSession,
            model: AppLicenseCreateModel,
            create_by: str
    ) -> AppLicenseModel:
        AssertUtil.true_service(model.phonenumber, "手机号不能为空")
        AssertUtil.true_service(model.duration_day > 0 or model.duration_month > 0 or model.duration_year > 0,
                                "授权日期必须大于0")
        AssertUtil.true_service(model.duration_day >= 0 and model.duration_month >= 0 and model.duration_year >= 0,
                                "授权天数必须大于0")
        app_user = await  AppUserService.get_by_phone(db, model.phonenumber)
        AssertUtil.true_service(app_user, "手机号不存在")
        AssertUtil.true_service(app_user.status == 1, "用户已禁用,请启用后重试")
        try:
            app_license = await AppLicenseDao.create(db, model, app_user.id, create_by)
            license_id = app_license.id
            await db.commit()
            return await cls.get_model_by_id(db, license_id)
        except Exception as e:
            await db.rollback()
            logger.exception("生成授权码异常")
            raise e

    @classmethod
    async def get_model_by_id(cls, db: AsyncSession, license_id: str) -> AppLicenseModel:
        return await cls.to_model(await AppLicenseDao.get_by_id(db, license_id))

    @classmethod
    async def to_model(cls, app_license: AppLicense) -> AppLicenseModel:
        return AppLicenseModel.model_construct(**app_license.__dict__)

    @classmethod
    # @lock(key='license', kwargs_key='license_id')
    async def void_license(cls, db: AsyncSession, license_id: str, update_by: str):
        # 针对同一个用户的解除授权,激活授权码,转移绑定都是互斥的
        app_license = await AppLicenseDao.get_by_id(db, license_id)
        AssertUtil.true_service(app_license, "授权码不存在")
        AssertUtil.true_service(app_license.status == 0, "授权码已激活,无法解除")
        try:
            app_license.is_delete = 1
            app_license.update_by = update_by
            app_license.update_time = datetime.now()
            # await AppLicenseDao.update(db, {"is_delete": 1, "id": license_id, "update_by": update_by})
            await db.commit()
        except Exception as e:
            await db.rollback()
            logger.exception("解除授权码异常")
            raise e

    @classmethod
    async def query(cls, db: AsyncSession, model: AppLicenseQueryModel, is_page: bool = False):
        return await AppLicenseDao.query(db, model, is_page)

    @classmethod
    async def active_license(
            cls,
            db: AsyncSession,
            license_code: str,
            user_id: str,
            create_by: str = None,
            append: bool = False
    ) -> None:
        """

        """
        # 针对同一个用户的解除授权,激活授权码,转移绑定都是互斥的
        app_license = await AppLicenseDao.get_by_license_code(db, license_code)
        AssertUtil.true_service(app_license, "授权码不存在")
        AssertUtil.true_service(app_license.status == 0, "授权码已激活")
        AssertUtil.true_service(app_license.user_id == user_id, "授权码不正确")
        AssertUtil.true_service(app_license.is_delete == 0, "授权码已解除授权")
        # 进入加锁方法重查一遍
        await cls.verify_license(db, license_id=app_license.id, user_id=user_id, create_by=create_by, append=append)

    @classmethod
    # @lock(key='license', kwargs_key='license_id')
    async def verify_license(
            cls,
            db: AsyncSession,
            license_id: str,
            user_id: str,
            create_by: str = None,
            append: bool = False
    ) -> None:
        # 针对同一个用户的解除授权,激活授权码,转移绑定都是互斥的
        app_license = await AppLicenseDao.get_by_id(db, license_id)
        AssertUtil.true_service(app_license, "授权码不存在")
        AssertUtil.true_service(app_license.status == 0, "授权码已激活")
        AssertUtil.true_service(app_license.user_id == user_id, "授权码符合")
        AssertUtil.true_service(app_license.is_delete == 0, "授权码已解除授权")
        try:
            app_user = await AppUserService.get_by_id(db, user_id)

            start_time = datetime.now()
            if append:
                # 如果是append 模式 那么授权时间是在max(原来过期时间,当前时间)上累加
                start_time = max(app_user.vip_expire_time, start_time)

            end_time = start_time + relativedelta(
                days=app_license.duration_day,
                months=app_license.duration_month,
                years=app_license.duration_year
            )
            app_license.status = 1
            app_license.start_time = start_time
            app_license.end_time = end_time

            # 插入激活记录
            await AppLicenseDao.add_active(
                db=db,
                id=get_uuid(),
                user_id=user_id,
                license_id=app_license.id,
                start_time=start_time,
                create_time=start_time,
                end_time=end_time,
                create_by=create_by
            )
            app_user = await AppUserService.get_by_id(db, user_id)
            if app_user.vip_user == 0:
                app_user.vip_user = 1
            if app_user.vip_expire_time < end_time:
                app_user.vip_expire_time = end_time
            await db.commit()
        except Exception as e:
            await db.rollback()
            logger.exception(f"激活授权码异常,license_id:{license_id},user_id:{user_id}")
            raise e

    @classmethod
    async def auto_expire_license(cls, db: AsyncSession):
        result = await db.execute(
            update(
                AppLicense
            ).where(
                AppLicense.end_time < func.now(),
                AppLicense.status == 1,
                AppLicense.is_delete == 0
            ).values(
                status=2
            )
        )
        await db.commit()
        logger.info(f"定时任务执行成功,影响{result.rowcount}")

    @classmethod
    # @lock(key='license', kwargs_key='user_id')
    async def exchange_license(cls, request: Request, db: AsyncSession, model: AppLicenseExchangeModel, create_by: str):

        AssertUtil.true_service(model.id, "授权码id不能为空")
        AssertUtil.true_service(model.phonenumber, "手机号不能为空")
        app_license = await AppLicenseDao.get_by_id(db, model.id)
        AssertUtil.true_service(app_license, "授权码不存在")
        AssertUtil.true_service(app_license.status == 1, "授权码未激活")
        AssertUtil.true_service(app_license.phonenumber != model.phonenumber, "用户相同")

        target_user = await AppUserService.get_by_phone(db, model.phonenumber)
        AssertUtil.true_service(target_user.vip_user == 0, "仅支持对未激活的用户换绑")

        src_user = await  AppUserService.get_by_id(db, app_license.user_id)
        AssertUtil.true_service(src_user, "用户不存在")
        start_time = datetime.now()
        try:
            # 获取原用户的此授权码激活记录
            actives = await AppLicenseDao.query_active(
                db,
                AppLicenseActiveQueryModel(
                    license_id=app_license.id,
                    user_id=src_user.id,
                    page_num=1,
                    page_size=1
                ),
                is_page=False,
                order_by=AppLicenseActive.start_time.desc
            )
            AssertUtil.true_service(actives, "系统错误,激活记录为空")
            max_active = await AppLicenseDao.get_active_by_id(db, actives[0]['id'])
            # 把激活记录的终止时间改成 此时
            max_active.end_time = start_time
            # 添加新的激活记录
            await AppLicenseDao.add_active(
                db=db,
                id=get_uuid(),
                user_id=target_user.id,
                license_id=app_license.id,
                start_time=start_time,
                create_time=start_time,
                create_by=create_by,
                end_time=app_license.end_time
            )
            app_license.user_id = target_user.id
            app_license.phonenumber = target_user.phonenumber
            app_license.update_time = start_time
            app_license.update_by = create_by

            if target_user.vip_user == 0:
                target_user.vip_user = 1
            if target_user.vip_expire_time < app_license.end_time:
                target_user.vip_expire_time = app_license.end_time
            # 获取原用户有效的license
            result = await AppLicenseDao.query_user_license(db, src_user.id, app_license.id)
            license_time = start_time
            if result:
                license_time = result.end_timef
            register_time = src_user.create_time + timedelta(
                days=await get_sysconfig(request, 'sys.wechat.defaultVipExpireTime') or 30)
            # 从 当前时间,用户注册送的vip时间,用户结束期最晚的license时间,取最大值 赋值为用户VIP过期时间
            src_user.vip_expire_time = max(license_time, start_time, register_time)
            await db.commit()
        except Exception as e:
            await db.rollback()
            logger.exception(f"换绑授权码异常,license_id:{model.id},user_id:{model.phonenumber}")
            raise e

    @classmethod
    async def renew_license(cls, db: AsyncSession, model: AppLicenseCreateModel, create_by: str):
        app_license_model = await cls.create(db=db, model=model, create_by=create_by)
        await cls.active_license(
            db=db,
            license_code=app_license_model.license_code,
            user_id=app_license_model.user_id,
            create_by=create_by,
            append=True
        )
