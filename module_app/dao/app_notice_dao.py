from datetime import datetime
from typing import List
from sqlalchemy import and_, func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from module_app.entity.do.app_notice_do import AppNotice, AppNoticeHistoryLog
from module_app.entity.vo.app_notice_vo import AppNoticeEditReqModel, AppNoticeHistroyLogModel, AppNoticeListReqModel, AppNoticeListResModel
from utils.page_util import PageUtil

class AppNoticeDao:

    @classmethod
    async def query_user_app_notice_exist(cls, db: AsyncSession, appId: int):
        result = await db.execute(select(func.count(AppNotice.id)).where(
            and_(
                AppNotice.deleted == 0,
                AppNotice.status == 0,
                AppNotice.notice_mini == appId
            )
        ))
        count = result.scalar()
        return count

    @classmethod
    async def query_app_notice_info(cls, db: AsyncSession, appId: int ):
        result = await db.execute(select(AppNotice).where(
            and_(
                AppNotice.deleted == 0,
                AppNotice.status == 0,
                AppNotice.notice_mini == appId
            )
        ).order_by(
            AppNotice.create_time.desc()
        ).limit(1))
        notice_info = result.scalars().one_or_none()
        return notice_info

    # 以下为管理后台相关DAO处理

    @classmethod
    async def get_app_notice_info_by_id(cls, db: AsyncSession, id: int ):
        result = await db.execute(select(AppNotice).where(
            AppNotice.id == id
        ))
        notice_info = result.scalars().one_or_none()
        return notice_info

    @classmethod
    async def app_notice_info_exist_by_title(cls, db: AsyncSession, title: str, id: int):
        cond = [
            AppNotice.deleted == 0,
            AppNotice.notice_title == title
        ]

        if id:
            cond.append(AppNotice.id != id)

        result = await db.execute(select(func.count(AppNotice.id)).where(
            *cond
        ))
        count = result.scalar()
        return count

    @classmethod
    async def create_notice(cls, db: AsyncSession, model: AppNoticeEditReqModel, user_name: str):
        notice = AppNotice(
            **model.model_dump(),
            create_by=user_name, update_by=user_name,
            create_time=datetime.now()
        )
        notice.status = int(model.status)
        db.add(notice)
        await db.flush()

    @classmethod
    async def edit_notice(cls, db: AsyncSession, app_notice: dict) -> None:
        assert "id" in app_notice, "id is required"
        if "update_time" not in app_notice:
            app_notice["update_time"] = datetime.now()
        await db.execute(update(AppNotice), [app_notice])

    @classmethod
    async def query_app_notice_list(cls, db: AsyncSession, model: AppNoticeListReqModel, is_page: bool = True):
        assert model, "query model is required"
        cond = [
            AppNotice.deleted == 0
        ]
        if model.noticeTitle:
            cond.append(
                AppNotice.notice_title.like(f"%{model.noticeTitle}%")
            )
        if model.noticeMini:
            cond.append(
                AppNotice.notice_mini == model.noticeMini
            )
        if model.status:
            cond.append(
                AppNotice.status == int(model.status)
            )
        query = select(AppNotice).where(
            *cond
        ).order_by(AppNotice.create_time.desc())

        def callback(result: List[AppNotice]):

            noticeList = [AppNoticeListResModel.model_construct(**x.__dict__) for x in result]
            for item in noticeList:
                if item.notice_type == 1:
                    item.notice_type_value = "版本更新"
                else:
                    item.notice_type_value = "系统公告"
                if item.notice_mini == 1:
                    item.notice_mini_value = "企小叮小程序"
                elif item.notice_mini == 2:
                    item.notice_mini_value = "地推小程序"
                else:
                    item.notice_mini_value = "营销小程序"
                if item.status == 0:
                    item.status = "0"
                    item.status_value = "正常"
                else:
                    item.status = "1"
                    item.status_value = "停用"
                # 手动格式化 datetime 为字符串（如 "YYYY-MM-DD HH:MM:SS"）
                formatted_time = item.create_time.strftime("%Y-%m-%d %H:%M:%S")
                item.create_time = formatted_time
            return noticeList

        return await PageUtil.paginate(db, query, model.page_num, model.page_size, is_page, row_callback=callback)

    @classmethod
    async def del_notice(cls, db: AsyncSession, app_notice: dict) -> None:
        assert "id" in app_notice, "id is required"
        await db.execute(update(AppNotice), [app_notice])

    @classmethod
    async def save_notice_histroy_log(cls, db: AsyncSession, model: AppNoticeHistroyLogModel):
        notice_log = AppNoticeHistoryLog(
            **model.model_dump(),
            create_time=datetime.now()
        )
        db.add(notice_log)
        await db.flush()
