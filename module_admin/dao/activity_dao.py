import json
from datetime import datetime, timedelta
from typing import Optional

from sqlalchemy import select, update, delete, cast, String, and_, text, func
from sqlalchemy.ext.asyncio import AsyncSession

from module_admin.entity.do.activities_do import ActivitiesDo
from module_admin.entity.vo.activities_vo import ActivitiesModel
from module_admin.entity.vo.common_vo import BasePageModel
from module_admin.entity.vo.user_vo import UserInfoModel
from module_app.entity.do.app_company_do import AppReport
from module_app.entity.do.app_session_do import AppChatSession
from module_app.entity.do.app_user_do import AppUser
from module_tool.util.function_data_util import logger
from utils.page_util import PageUtil


class ActivityDao:
    @classmethod
    async def add_activities(cls, query_db: AsyncSession, add_new_activities: ActivitiesModel):
        """
         新增活动记录到 activities 表
        """
        activity_data = add_new_activities.model_dump(exclude={'member_phone_numbers'})

        if add_new_activities.member_phone_numbers:
            activity_data["member_phone_numbers"] = json.dumps(
                add_new_activities.member_phone_numbers,
                ensure_ascii=False
            )
        else:
            activity_data["member_phone_numbers"] = json.dumps([])

        db_activity = ActivitiesDo(**activity_data)
        query_db.add(db_activity)
        await query_db.flush()

    @classmethod
    async def edit_activities(cls, query_db, edit_activities_models: dict, activity_id):
        """
         修改活动数据库操作
        """
        result = await query_db.execute(
            select(ActivitiesDo)
            .where(ActivitiesDo.id == activity_id)
        )
        db_activity = result.scalars().first()
        if db_activity:
            await query_db.execute(
                update(ActivitiesDo)
                .where(ActivitiesDo.id == activity_id)
                .values(
                    **edit_activities_models
                )
            )
            await query_db.commit()
            return True

    @classmethod
    async def delete_activities_by_id(cls, query_db: AsyncSession, activities_id: int):
        """
         根据id删除活动
        """
        await query_db.execute(
            delete(ActivitiesDo)
            .where(ActivitiesDo.id == activities_id)
        )

    @classmethod
    async def get_activities_list(cls, query_db: AsyncSession, page_model: BasePageModel, is_page: bool = True):
        query = (
            select(ActivitiesDo)
            .order_by(ActivitiesDo.create_time.desc())
        )
        activity_list = await PageUtil.paginate(query_db, query, page_model.page_num, page_model.page_size, is_page)
        return activity_list

    @classmethod
    async def get_activities_by_name(cls, query_db, activities_name):
        """
         根据用户名查询活动
        """
        result = await query_db.execute(
            select(ActivitiesDo)
            .where(ActivitiesDo.activities_name.like(f'%{activities_name}%'))
        )
        return result.scalars().first()

    @classmethod
    async def get_activities_by_phone_and_not_expired(cls, query_db: AsyncSession, phone: str, current_time: datetime):
        """
         根据手机号查询未过期活动
        """
        """
            根据手机号查询未过期活动
           """
        if not phone:
            return []

        result = await query_db.execute(
            select(ActivitiesDo)
            .where(
                cast(ActivitiesDo.member_phone_numbers, String).contains(phone),
                (ActivitiesDo.expire_time.is_(None)) | (ActivitiesDo.expire_time >= current_time)
            )
        )
        return result.scalars().all()

    @classmethod
    async def get_activities_by_id_and_not_expired(cls, query_db: AsyncSession, activity_id: int):
        """
        根据ID查询活动，并返回该活动中未在 AppUser 表中出现过的手机号列表。
        注意：只检查 status=1 的用户（已注销用户不算作“已注册”）
        """
        # Step 1: 查询活动信息
        result = await query_db.execute(
            select(ActivitiesDo).where(ActivitiesDo.id == activity_id)
        )
        activity = result.scalars().first()

        if not activity:
            return []

        # Step 2: 获取活动中的手机号列表
        phone_numbers = json.loads(activity.member_phone_numbers) if activity.member_phone_numbers else []
        if not phone_numbers:
            return []

        # Step 3: 查询 AppUser 表中 status == 1 的手机号
        result = await query_db.execute(
            select(AppUser.phonenumber).where(
                and_(
                    AppUser.phonenumber.in_(phone_numbers),
                    AppUser.status == 1
                )
            )
        )
        existing_phones = set(result.scalars().all())

        # Step 4: 筛选未注册的手机号
        not_registered_phones = list(set(phone_numbers) - existing_phones)

        return not_registered_phones

    @classmethod
    async def get_stats(cls, query_db: AsyncSession, current_user: UserInfoModel,
                        date: Optional[str] = None, granularity: str = 'day',
                        ):
        """
               获取统计报告数据和企服咨询师询问数
               返回格式:
               {
                   "finance_total": int,
                   "finance_authorized": int,
                   "finance_failed": int,
                   "finance_pending": int,
                   "business_total": int,
                   "eight_reports_total": int,
                   "eight_reports_failed": int,
                   "eight_reports_authorized": int,
                   "eight_reports_pending": int,
                   "consultation_count": int,
                   "stat_date": str  # 统计日期（根据粒度）

               }
               :param query_db: 数据库会话
               :param date: 日期字符串，格式为 'YYYY-MM-DD'，'YYYY-MM'，或 'YYYY'
               :param granularity: 查询粒度，可选值为 'year', 'month', 'day'
               :param current_user: 按用户查询
               """

        # 构造默认日期（今天）
        now = datetime.now()
        if not date:
            nowDay = now
            if granularity == 'year':
                date = str(nowDay.year)
            elif granularity == 'month':
                date = f"{nowDay.year}-{str(nowDay.month).zfill(2)}"
            else:
                date = nowDay.strftime('%Y-%m-%d')

        # 解析日期字符串为 datetime 对象
        try:
            if granularity == 'year':
                year = int(date)
                date_obj = datetime(year, 1, 1)
            elif granularity == 'month':
                year, month = map(int, date.split('-'))
                date_obj = datetime(year, month, 1)
            else:
                year, month, day = map(int, date.split('-'))
                date_obj = datetime(year, month, day)
        except Exception as e:
            raise ValueError(f"Invalid date format for granularity '{granularity}': {e}")

        # 构建时间区间
        if granularity == 'year':
            start_time = datetime(date_obj.year, 1, 1)
            end_time = datetime(date_obj.year + 1, 1, 1)
        elif granularity == 'month':
            next_month = date_obj.replace(day=28) + timedelta(days=4)
            last_day = next_month - timedelta(days=next_month.day)
            start_time = datetime(date_obj.year, date_obj.month, 1)
            end_time = datetime(date_obj.year, date_obj.month, last_day.day) + timedelta(days=1)
        else:
            start_time = datetime.combine(date_obj.date(), datetime.min.time())
            end_time = start_time + timedelta(days=1)

        # 修改查询条件，加入用户权限过滤
        report_conditions = [
            AppReport.cost_report_count == 1,
            AppReport.create_time >= start_time,
            AppReport.create_time < end_time
        ]

        chat_conditions = [
            AppChatSession.type.like("BANK"),
            AppChatSession.create_time >= start_time,
            AppChatSession.create_time < end_time
        ]

        # 如果不是管理员，则添加当前用户过滤条件
        if current_user and current_user.role_ids != '1':
            # 获取与当前咨询师有过BANK会话的用户列表
            bank_users = await query_db.execute(
                select(AppChatSession.user_id.distinct())
                .where(
                    AppChatSession.type == 'BANK',
                    AppChatSession.info['cs_id'].as_string() == str(current_user.user_id)
                )
            )
            bank_users = bank_users.scalars().all()

            if bank_users:
                report_conditions.append(
                    AppReport.user_id.in_(bank_users)
                )
            else:
                # 如果没有符合条件的用户，确保查询返回空结果
                report_conditions.append(False)
            chat_conditions.append(
                AppChatSession.info['cs_id'].as_string() == str(current_user.user_id)
            )
        # 查询主报表数据
        report_result = await query_db.execute(
            select(
                func.count().filter(AppReport.type == 0).label("finance_total"),
                func.count().filter(and_(AppReport.authorized >= 2, AppReport.type == 0)).label("finance_authorized"),
                func.count().filter(and_(AppReport.authorized == -1, AppReport.type == 0)).label("finance_failed"),
                func.count().filter(and_(AppReport.authorized == 0, AppReport.type == 0)).label("finance_pending"),
                func.count().filter(and_(AppReport.authorized == 0, AppReport.type == 1)).label("business_total"),
                func.count().filter(AppReport.type.in_([2, 3, 4, 5, 6, 7, 8, 9])).label("eight_reports_total"),
                func.count().filter(
                    and_(AppReport.authorized == -1, AppReport.type.in_([2, 3, 4, 5, 6, 7, 8, 9]))).label(
                    "eight_reports_failed"),
                func.count().filter(
                    and_(AppReport.authorized >= 2, AppReport.type.in_([2, 3, 4, 5, 6, 7, 8, 9]))).label(
                    "eight_reports_authorized"),
                func.count().filter(
                    and_(AppReport.authorized == 0, AppReport.type.in_([2, 3, 4, 5, 6, 7, 8, 9]))).label(
                    "eight_reports_pending")
            ).select_from(AppReport).where(
                *report_conditions
            )
        )

        report_stats = report_result.mappings().first() or {}

        # 查询咨询数量
        consultation_result = await query_db.execute(
            select(func.count(AppChatSession.id))
            .select_from(AppChatSession)
            .where(
                *chat_conditions
            )
        )

        consultation_count = consultation_result.scalar() or 0

        # 格式化 stat_date 输出
        if granularity == 'year':
            stat_date = f'{date_obj.year}年'
        elif granularity == 'month':
            stat_date = f'{date_obj.year}-{str(date_obj.month).zfill(2)}月'
        else:
            stat_date = date_obj.strftime('%Y-%m-%d')

        return {
            "finance_total": report_stats.get("finance_total", 0),
            "finance_authorized": report_stats.get("finance_authorized", 0),
            "finance_failed": report_stats.get("finance_failed", 0),
            "finance_pending": report_stats.get("finance_pending", 0),
            "business_total": report_stats.get("business_total", 0),
            "eight_reports_total": report_stats.get("eight_reports_total", 0),
            "eight_reports_failed": report_stats.get("eight_reports_failed", 0),
            "eight_reports_authorized": report_stats.get("eight_reports_authorized", 0),
            "eight_reports_pending": report_stats.get("eight_reports_pending", 0),
            "consultation_count": consultation_count,
            "stat_date": stat_date
        }

    @classmethod
    async def get_all_stats(cls, query_db: AsyncSession, current_user: UserInfoModel):

        report_conditions = [AppReport.cost_report_count == 1]
        chat_conditions = [AppChatSession.type.like("BANK")]
        # 如果不是管理员，则添加当前用户过滤条件
        if current_user and current_user.role_ids != '1':
            # 获取与当前咨询师有过BANK会话的用户列表
            bank_users = await query_db.execute(
                select(AppChatSession.user_id.distinct())
                .where(
                    AppChatSession.type == 'BANK',
                    AppChatSession.info['cs_id'].as_string() == str(current_user.user_id)
                )
            )
            bank_users = bank_users.scalars().all()

            if bank_users:
                report_conditions.append(AppReport.user_id.in_(bank_users))
            else:
                # 如果没有符合条件的用户，确保查询返回空结果
                report_conditions.append(False)

            chat_conditions.append(
                AppChatSession.info['cs_id'].as_string() == str(current_user.user_id)
            )

        # 查询主报表数据
        report_result = await query_db.execute(
            select(
                func.count().filter(AppReport.type == 0).label("finance_total"),
                func.count().filter(and_(AppReport.authorized >= 2, AppReport.type == 0)).label("finance_authorized"),
                func.count().filter(and_(AppReport.authorized == -1, AppReport.type == 0)).label("finance_failed"),
                func.count().filter(and_(AppReport.authorized == 0, AppReport.type == 0)).label("finance_pending"),
                func.count().filter(and_(AppReport.authorized == 0, AppReport.type == 1)).label("business_total"),
                func.count().filter(AppReport.type.in_([2, 3, 4, 5, 6, 7, 8, 9])).label("eight_reports_total"),
                func.count().filter(
                    and_(AppReport.authorized == -1, AppReport.type.in_([2, 3, 4, 5, 6, 7, 8, 9]))).label(
                    "eight_reports_failed"),
                func.count().filter(
                    and_(AppReport.authorized >= 2, AppReport.type.in_([2, 3, 4, 5, 6, 7, 8, 9]))).label(
                    "eight_reports_authorized"),
                func.count().filter(
                    and_(AppReport.authorized == 0, AppReport.type.in_([2, 3, 4, 5, 6, 7, 8, 9]))).label(
                    "eight_reports_pending")
            ).select_from(AppReport)
            .where(*report_conditions)
        )

        report_stats = report_result.mappings().first() or {}

        # 查询咨询数量
        consultation_result = await query_db.execute(
            select(func.count(AppChatSession.id))
            .select_from(AppChatSession)
            .where(*chat_conditions)
        )

        consultation_count = consultation_result.scalar() or 0

        return {
            "finance_total": report_stats.get("finance_total", 0),
            "finance_authorized": report_stats.get("finance_authorized", 0),
            "finance_failed": report_stats.get("finance_failed", 0),
            "finance_pending": report_stats.get("finance_pending", 0),
            "business_total": report_stats.get("business_total", 0),
            "eight_reports_total": report_stats.get("eight_reports_total", 0),
            "eight_reports_failed": report_stats.get("eight_reports_failed", 0),
            "eight_reports_authorized": report_stats.get("eight_reports_authorized", 0),
            "eight_reports_pending": report_stats.get("eight_reports_pending", 0),
            "consultation_count": consultation_count
        }
