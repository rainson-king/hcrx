from datetime import datetime
from fileinput import filename
from typing import Union

from sqlalchemy.ext.asyncio import AsyncSession

from config.env import get_config, OssConfig
from module_admin.service.common_service import CommonService
from module_app.dao.app_file_dao import AppFileDao
from module_app.entity.do.app_file_do import AppFile
from module_app.entity.vo.app_file_vo import AppFileModel, AppFileQueryModel
from utils.common_util import get_uuid, AssertUtil
from utils.log_util import logger
from utils.page_util import PageRespModel


class AppFileService:

    @classmethod
    async def upload_specify_path(cls, query_db: AsyncSession, file_name: str, content: bytes, user_id: str, file_type: str,
                     is_app: bool = True) -> AppFileModel:
        uuid = get_uuid()
        file_path = f"export-file/{get_config.rancher_env}/{file_type}/{user_id}/{uuid}_{file_name}"
        app_file = AppFile(
            id=uuid,
            user_id=user_id,
            file_name=file_name,
            file_path=file_path,
            file_size=len(content),
            create_time=datetime.now(),
            is_app=is_app
        )
        try:
            await AppFileDao.add(query_db, app_file)
            await CommonService.upload_oss(file_path, content)
            model = AppFileModel.model_construct(**app_file.__dict__)
            model.url = f"{OssConfig.oss_bucket_domain}/{file_path}"
            await query_db.commit()

            return model
        except Exception as e:
            await query_db.rollback()
            logger.exception(f"上传文件出错,file_name:{file_name}")
            raise e

    @classmethod
    async def upload(cls, query_db: AsyncSession, file_name: str, content: bytes, user_id: str,
                     is_app: bool = True) -> AppFileModel:
        uuid = get_uuid()
        file_path = f"backend/{get_config.run_env}/{user_id}/{uuid}_{file_name}"
        app_file = AppFile(
            id=uuid,
            user_id=user_id,
            file_name=file_name,
            file_path=file_path,
            file_size=len(content),
            create_time=datetime.now(),
            is_app=is_app
        )
        try:
            await AppFileDao.add(query_db, app_file)
            await CommonService.upload_oss(file_path, content)
            model = AppFileModel.model_construct(**app_file.__dict__)
            model.url = f"{OssConfig.oss_bucket_domain}/{file_path}"
            await query_db.commit()

            return model
        except Exception as e:
            await query_db.rollback()
            logger.exception(f"上传文件出错,file_name:{file_name}")
            raise e

    @classmethod
    async def file_upload(cls, query_db: AsyncSession, file_id: str, file_name: str, content: bytes, user_id: str,
                          is_app: bool = True) -> AppFileModel:

        file_path = f"backend/{get_config.run_env}/{user_id}/{file_id}_{file_name}"
        app_file = AppFile(
            id=file_id,
            user_id=user_id,
            file_name=file_name,
            file_path=file_path,
            file_size=len(content),
            create_time=datetime.now(),
            is_app=is_app
        )
        try:
            await AppFileDao.add(query_db, app_file)
            await CommonService.upload_oss(file_path, content)
            model = AppFileModel.model_construct(**app_file.__dict__)
            model.url = f"{OssConfig.oss_bucket_domain}/{file_path}"
            await query_db.commit()

            return model
        except Exception as e:
            await query_db.rollback()
            logger.exception(f"上传文件出错,file_name:{file_name}")
            raise e

    @classmethod
    async def get_by_id(cls, query_db: AsyncSession, file_id: str) -> Union[AppFileModel, None]:
        app_file = await AppFileDao.get_by_id(query_db, file_id)
        if app_file:
            model = AppFileModel.model_construct(**app_file.__dict__)
            model.url = f"{OssConfig.oss_bucket_domain}/{app_file.file_path}"
            return model
        else:
            return None

    @classmethod
    async def query_model(cls, query_db: AsyncSession, model: AppFileQueryModel, is_page: bool = True) \
            -> PageRespModel[
                   AppFileModel] | list[
                   AppFileModel] | None:
        return await AppFileDao.query_page(query_db, model, is_page)

    @classmethod
    async def get_by_userId_fileId(cls, query_db: AsyncSession, file_id: str, user_id: str) -> Union[
        AppFileModel, None]:
        app_file = await AppFileDao.get_by_userId_fileId(query_db, file_id, user_id)
        if app_file:
            model = AppFileModel.model_construct(**app_file.__dict__)
            model.url = f"{OssConfig.oss_bucket_domain}/{app_file.file_path}"
            return model
        else:
            return None
