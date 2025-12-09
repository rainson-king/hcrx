from datetime import datetime, timedelta

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from config.constant import CommonConstant
from exceptions.exception import ServiceException
from module_admin.dao.activity_dao import ActivityDao
from module_admin.entity.vo.activities_vo import ActivitiesModel, DeleteActivitiesModel
from module_admin.entity.vo.common_vo import CrudResponseModel, BasePageModel
from module_admin.entity.vo.user_vo import CustomerPageQueryModel, UserInfoModel
from module_app.entity.do.app_user_do import AppUser
from utils.page_util import PageResponseModel


async def check_activities_name_unique_services(query_db: AsyncSession,
                                                add_new_activities: ActivitiesModel):
    customer = await ActivityDao.get_activities_by_name(query_db, add_new_activities.activities_name)

    if customer:
        return CommonConstant.NOT_UNIQUE
    return CommonConstant.UNIQUE


def to_midnight(dt):
    return dt.replace(hour=0, minute=0, second=0, microsecond=0)


class ActivitiesService:
    @classmethod
    async def query_activities_list(cls, query_db: AsyncSession,
                                    page_model: BasePageModel,
                                    is_page: bool = True):
        query_result = await ActivityDao.get_activities_list(query_db, page_model, is_page)

        if is_page:
            activity_list_result = PageResponseModel(
                **{
                    **query_result.model_dump(by_alias=True),
                    'rows': [{**row} for row in query_result.rows],
                }
            )
        else:
            activity_list_result = []
            if query_result:
                activity_list_result = [{**row} for row in query_result.rows]

        return activity_list_result

    @classmethod
    async def add_activities(cls, query_db: AsyncSession, activities_model: ActivitiesModel):
        # Step 1: 检查活动名称是否唯一
        if not await check_activities_name_unique_services(query_db, activities_model):
            raise ServiceException(message=f'新增活动{activities_model.activities_name}失败，活动名称已存在')

        # 获取参数
        benefit_types = activities_model.benefit_type
        phone_numbers = activities_model.member_phone_numbers

        # Step 2: 如果有手机号，更新用户表，并获取生效人数
        effective_count = 0
        if benefit_types and phone_numbers:
            effective_count = await cls._update_user_benefits(query_db, benefit_types, phone_numbers, activities_model)

        # 计算参与人数
        activities_model.activity_people_num = len(phone_numbers)

        # 计算活动总成本
        benefit_config = {
            1: {'key': 'vip', 'price': 9.9},
            2: {'key': 'business', 'price': 2.9},
            3: {'key': 'finance', 'price': 9.9},
            4: {'key': 'other', 'price': 9.9},
        }

        total_cost = 0.0
        for bt in benefit_types:
            if bt in benefit_config:
                config = benefit_config[bt]
                key = config['key']
                price = config['price']

                if bt == 1:
                    # 特殊处理：会员权益，根据天数判断是否走固定价 99 元
                    expire_date = activities_model.membership_expire_date
                    create_time = to_midnight(datetime.now() + timedelta(days=1))

                    if isinstance(expire_date, str):
                        parsed = False
                        for fmt in ('%Y-%m-%d', '%Y/%m/%d', '%Y%m%d'):
                            try:
                                expire_date = datetime.strptime(expire_date, fmt)
                                parsed = True
                                break
                            except ValueError:
                                continue
                        if not parsed:
                            raise ValueError(f"无法解析日期字符串: {expire_date}")

                    # 归一化为当日零点
                    expire_date = to_midnight(expire_date)
                    if not expire_date or expire_date <= create_time:
                        cost = 0.0
                    else:
                        delta_days = (expire_date - create_time).days

                        if delta_days >= 365:
                            # 精确 365 天 → 固定 99 元
                            cost = 99.0
                        else:
                            # 其他天数 → 按月计算（最多 12 个月）
                            month_count = max(1, min(delta_days // 30, 12))
                            cost = price * month_count

                    total_cost += cost * len(phone_numbers)
                else:
                    # 其他权益从 report_counts 获取数量
                    count = activities_model.report_counts.get(key, 0)
                    total_cost += price * count * len(phone_numbers)

        activities_model.activity_cost = round(total_cost, 2)

        # Step 5: 设置生效人数
        activities_model.effective_people_num = effective_count

        # 插入活动记录
        await ActivityDao.add_activities(query_db, activities_model)

        await query_db.commit()
        return CrudResponseModel(is_success=True, message='新增成功')

    @classmethod
    async def _update_user_benefits(
            cls,
            query_db: AsyncSession,
            benefit_types: list[int],
            phone_numbers: list[str],
            activities_model: ActivitiesModel
    ) -> int:
        result = await query_db.execute(
            select(AppUser).where(
                AppUser.phonenumber.in_(phone_numbers),
                AppUser.status == 1
            )
        )
        users = result.scalars().all()

        user_report_fields = {
            2: ('business_report_count', 'business'),
            3: ('report_count', 'finance'),
            4: ('other_report_count', 'other'),
        }

        effective_count = 0

        for user in users:
            for benefit_type in benefit_types:
                if benefit_type == 1:
                    expire_date = activities_model.membership_expire_date
                    if isinstance(expire_date, str):
                        parsed = False
                        for fmt in ('%Y-%m-%d', '%Y/%m/%d', '%Y%m%d'):
                            try:
                                expire_date = datetime.strptime(expire_date, fmt)
                                parsed = True
                                break
                            except ValueError:
                                continue
                        if not parsed:
                            raise ValueError(f"无法解析日期字符串: {expire_date}")

                    if not user.vip_expire_time or not user.create_time or user.vip_expire_time < datetime.now():
                        user.vip_expire_time = expire_date
                    else:
                        existing_duration = (user.vip_expire_time - user.create_time).days
                        new_expire_time = expire_date.date() + timedelta(days=existing_duration)
                        user.vip_expire_time = datetime.combine(new_expire_time, expire_date.time())
                elif benefit_type in user_report_fields:
                    user_field, report_key = user_report_fields[benefit_type]
                    count = activities_model.report_counts.get(report_key, 0)
                    setattr(user, user_field, getattr(user, user_field, 0) + count)

            effective_count += 1  # 成功更新一个用户，生效人数+1

        await query_db.flush()
        return effective_count

    @classmethod
    async def edit_activities(cls, query_db: AsyncSession, edit_activities_model: ActivitiesModel, activity_id):
        try:
            edit_activities_models = edit_activities_model.model_dump(exclude_unset=True)
            await ActivityDao.edit_activities(query_db, edit_activities_models, activity_id)
            await query_db.commit()
            return CrudResponseModel(is_success=True, message='修改成功')
        except Exception as e:
            await query_db.rollback()
            raise e

    @classmethod
    async def delete_activities(cls, query_db: AsyncSession, delete_activity: DeleteActivitiesModel):

        if delete_activity.activity_ids:
            activity_id_list = delete_activity.activity_ids.split(',')
            try:
                for activity_id in activity_id_list:
                    await ActivityDao.delete_activities_by_id(query_db, int(activity_id))
                await query_db.commit()
                return CrudResponseModel(is_success=True, message='删除成功')
            except Exception as e:
                await query_db.rollback()
                raise e
        else:
            raise ServiceException(message='传入客服id为空')

    @classmethod
    async def get_activities_by_name(cls, query_db: AsyncSession, activity_name: str):
        result = await ActivityDao.get_activities_by_name(query_db, activity_name)
        if result:
            return result
        else:
            return None

    @classmethod
    async def get_activities_by_id_and_not_expired(cls, query_db: AsyncSession, activity_id: int):
        if not activity_id:
            raise ServiceException(message='传入活动id为空')
        try:
            result = await ActivityDao.get_activities_by_id_and_not_expired(query_db, activity_id)

            if result:
                return result
            else:
                return []
        except Exception as e:
            return []

    @classmethod
    async def get_daily_stats_yesterday(cls, query_db: AsyncSession, current_user: UserInfoModel,  data: str = None,
                                        granularity: str = 'day'):
        try:
            result = await ActivityDao.get_stats(query_db, current_user, data, granularity)
            return result
        except Exception as e:
            return {}

    @classmethod
    async def get_daily_stats_all(cls, query_db,  current_user: UserInfoModel):
        try:
            result = await ActivityDao.get_all_stats(query_db, current_user)
            return result
        except Exception as e:
            return {}
