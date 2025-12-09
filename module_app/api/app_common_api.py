import aiofiles
from fastapi import APIRouter, BackgroundTasks, Depends, Query, Request, UploadFile, Path, Body
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.util import await_only
from starlette.responses import JSONResponse
from starlette.responses import Response

from config.get_db import get_db
from module_admin.entity.vo.user_vo import CurrentUserModel
from module_admin.service.common_service import CommonService
from module_admin.service.login_service import LoginService
from module_app.service.app_user_service import AppUserService
from module_app.entity.vo.app_file_vo import AppFileQueryModel
from module_app.entity.vo.app_user_vo import AppUserModel
from module_app.entity.vo.app_common_vo import IdCardOcrResultModel, LicenceOcrRequestModel
from module_app.service.app_file_service import AppFileService
from module_app.service.app_common_service import AppCommonService
from utils.common_util import download_file_from_url, AssertUtil, get_uuid, delete_local_file
from utils.common_util import convert_doc_to_docx
from utils.log_util import logger
from utils.response_util import ResponseUtil
import tempfile
import os

appCommonApi = APIRouter(prefix='/app/common')


@appCommonApi.post('/upload', summary="上传文件")
async def common_upload(
        file: UploadFile = UploadFile(...),
        query_db: AsyncSession = Depends(get_db),
        user: AppUserModel = Depends(AppUserService.get_current_app_user),
):
    upload_result = await AppFileService.upload(
        query_db=query_db,
        file_name=file.filename,
        content=await file.read(),
        user_id=user.user_name,
        is_app=True
    )

    logger.info('上传成功')

    return ResponseUtil.success(data=upload_result)


@appCommonApi.post('/idcard_ocr', summary="身份证识别")
async def common_idcard_ocr(
        query_db: AsyncSession = Depends(get_db),
        user: AppUserModel = Depends(AppUserService.get_current_app_user),
        idcard_front_url: str = Body(description='身份证正面url'),
        idcard_back_url: str = Body(description='身份证背面url'),
):

    if idcard_front_url in ["", None] or idcard_back_url in ["", None]:
        return ResponseUtil.failure(msg='缺少图片路由', data=None)

    res_data = await AppCommonService.get_idcard_info_with_ocr(idcard_front_url, idcard_back_url)

    return ResponseUtil.success(data=res_data)


@appCommonApi.post('/licence_ocr', summary="营业执照识别")
async def common_licence_ocr(
        licence_data: LicenceOcrRequestModel,
        query_db: AsyncSession = Depends(get_db),
        user: AppUserModel = Depends(AppUserService.get_current_app_user),

):
    licence_url = licence_data.licence_url
    if licence_url in ["", None]:
        return ResponseUtil.failure(msg='缺少图片路由', data=None)

    res_data = await AppCommonService.get_licence_info_with_ocr(licence_url)

    return ResponseUtil.success(data=res_data)


@appCommonApi.get('/checkItemWithUserToken', summary="根据环境显示或隐藏某些环境（接口名只是用来迷惑的）")
async def check_item_with_user_token(
    # user: AppUserModel = Depends(AppUserService.get_current_app_user),
):
    show_item_config = os.getenv('SHOW_ITEM_CONFIG', 'hide')
    return ResponseUtil.success(data={"res": show_item_config})