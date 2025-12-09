from fastapi import APIRouter, Body, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from config.get_db import get_db
from module_admin.entity.vo.user_vo import CurrentUserModel
from module_admin.service.login_service import LoginService
from module_app.entity.vo.app_notice_vo import AppNoticeCheckResModel, AppNoticeEditReqModel, AppNoticeInfoReqModel, AppNoticeInfoResModel, AppNoticeListReqModel, AppNoticeListResModel, AppNoticeReqModel, AppNoticeResModel
from module_app.service.app_notice_service import AppNoticeService
from utils.page_util import PageRespModel
from utils.response_util import ResponseUtil


appNoticeApi = APIRouter(prefix='/app/notice')

"""
小程序端接口
"""

@appNoticeApi.post("/queryAppNoticeInfo", summary="查询通知公告信息（小程序端）", response_model=AppNoticeResModel)
async def query_app_notice_info(
    model: AppNoticeReqModel = Body(..., description='用户请求对象'),
    query_db: AsyncSession = Depends(get_db)
):
    noticeInfo = await AppNoticeService.query_app_notice_info(query_db, model)
    return ResponseUtil.success(data=noticeInfo)

@appNoticeApi.post("/checkAppNotice", summary="用户是否弹出通知公告信息（小程序端）", response_model=AppNoticeCheckResModel)
async def check_app_notice(
    model: AppNoticeReqModel = Body(..., description='用户请求对象'),
    query_db: AsyncSession = Depends(get_db)
):
    result = await AppNoticeService.check_app_notice(query_db, model)
    return ResponseUtil.success(data=result)

"""
后台管理接口
"""

@appNoticeApi.post("/saveAppNotice", summary="保存通知公告信息（后台）")
async def save_app_notice(
    model: AppNoticeEditReqModel = Body(..., description='保存通知公告对象'),
    query_db: AsyncSession = Depends(get_db),
    current_user: CurrentUserModel = Depends(LoginService.get_current_user)
):
    await AppNoticeService.save_app_notice(query_db, model, current_user.user.user_name)
    return ResponseUtil.success()

@appNoticeApi.post("/queryAppNoticeList", summary="查询通知公告信息列表（后台）", response_model=PageRespModel[AppNoticeListResModel])
async def query_app_notice_list(
    model: AppNoticeListReqModel = Body(..., description='通知公告列表对象'),
    _: CurrentUserModel = Depends(LoginService.get_current_user),
    query_db: AsyncSession = Depends(get_db)
):
    notice_list = await AppNoticeService.query_app_notice_list(query_db, model)
    return ResponseUtil.success(model_content=notice_list)

@appNoticeApi.post("/getAppNoticeInfo", summary="查询通知公告信息（后台）", response_model=AppNoticeInfoResModel)
async def get_app_notice_info(
    _: CurrentUserModel = Depends(LoginService.get_current_user),
    query_db: AsyncSession = Depends(get_db),
    model: AppNoticeInfoReqModel = Body(..., description='查询通知公告信息对象'),
):
    noticeInfo = await AppNoticeService.get_app_notice_info(query_db, model)
    return ResponseUtil.success(data=noticeInfo)

@appNoticeApi.post("/delAppNoticeInfo", summary="删除通知公告信息（后台）")
async def del_app_notice(
    current_user: CurrentUserModel = Depends(LoginService.get_current_user),
    query_db: AsyncSession = Depends(get_db),
    model: AppNoticeInfoReqModel = Body(..., description='删除通知公告信息对象'),
):
    await AppNoticeService.del_app_notice(query_db, model, current_user.user.user_name)
    return ResponseUtil.success()
