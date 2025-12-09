from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from module_app.entity.do.app_file_do import AppFile
from module_app.entity.vo.app_file_vo import AppFileQueryModel, AppFileModel
from utils.page_util import PageUtil


class AppFileDao:
    @classmethod
    async def add(cls, db: AsyncSession, app_file: AppFile):
        db.add(app_file)
        await db.flush()

        return app_file

    @classmethod
    async def get_by_id(cls, query_db: AsyncSession, file_id: str) -> AppFile:
        return (await query_db.execute(select(AppFile).where(AppFile.id == file_id))).scalars().first()

    @classmethod
    async def query_page(cls, db: AsyncSession, model: AppFileQueryModel, is_page: bool = True):
        query = select(
            AppFile
        ).where(
            AppFile.id == model.id if model.id else True,
            AppFile.file_name.like(f"%{model.file_name}%") if model.file_name else True,
            AppFile.file_path.like(f"%{model.file_path}%") if model.file_path else True,
            AppFile.file_size == model.file_size if model.file_size is not None else True,
            AppFile.is_app == model.is_app if model.is_app is not None else True,
            AppFile.user_id == model.user_id if model.user_id is not None else True,
        ).order_by(AppFile.create_time.desc())
        def row_callback(result):
            return [
                AppFileModel.model_construct(
                    **x.__dict__,
                ) for x in result
            ]
        return await PageUtil.paginate(db, query, model.page_num, model.page_size, is_page,
                                       row_callback=row_callback)

    @classmethod
    async def get_by_userId_fileId(cls, db: AsyncSession, file_id: str, user_id: str) -> AppFile:
        result = await db.execute(select(AppFile).where(
            AppFile.id == file_id,
            AppFile.user_id == user_id
        ))
        return result.scalars().first()