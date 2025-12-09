import base64
import json
import os
from datetime import timedelta

from fastapi import APIRouter, Depends, Request, Query, Body, Path
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Optional
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials


from config.env import JwtConfig
from config.get_db import get_db
from exceptions.exception import LoginException, ServiceException, AuthException
from module_admin.entity.vo.common_vo import BasePageModel
from module_admin.entity.vo.login_vo import Token
from module_admin.entity.vo.user_vo import SmsLoginModel, WxRelSmsModel
from module_app.entity.vo.app_user_vo import EditAppUserModel, AppUserModel, EditAppUserProfileModel, InviteModel, \
    AppUserReportModel, CurrentAppUserModel
from module_app.entity.vo.app_user_vo import AppUserEnterCheckModel, AppUserEnterCompany, AppUserEnterPerson
from module_app.service.app_user_service import AppUserService
from utils.log_util import logger
from utils.page_util import PageRespModel
from utils.rate_util import rate_limiter
from utils.response_util import ResponseUtil
from utils.wechat_util import get_wechat_client, get_wechat_open_client

appUserEnterApi = APIRouter(prefix='/app/user/enter')
oauth2_scheme = HTTPBearer(description="小程序调用python需要提供")

@appUserEnterApi.get('/checkEnter', response_model=AppUserEnterCheckModel, summary="根据token查询是否需要提醒入驻")
async def check_enter(
        user: AppUserModel = Depends(AppUserService.get_current_app_user),
        query_db: AsyncSession = Depends(get_db)
):
    result = await AppUserService.check_enter(query_db, user.id)
    return ResponseUtil.success(
        msg='success', data=result,
    )

@appUserEnterApi.post('/refuseEnter', response_model=None, summary="暂不入驻，更新状态和下次提醒时间")
async def set_enter(
        user: AppUserModel = Depends(AppUserService.get_current_app_user),
        query_db: AsyncSession = Depends(get_db)
):
    await AppUserService.refuse_enter(query_db, user.id)
    return ResponseUtil.success(msg='success', data=None)

@appUserEnterApi.post('/completelyCompany', response_model=None, summary="完善公司信息")
async def completely_company(
        company_data: AppUserEnterCompany,
        user: AppUserModel = Depends(AppUserService.get_current_app_user),
        query_db: AsyncSession = Depends(get_db),
        credentials: Optional[HTTPAuthorizationCredentials] = Depends(oauth2_scheme),

):
    token = credentials.credentials
    if token.startswith("Bearer") is False:
        token = f"Bearer {token}"
    company_data.wechatAppId = os.getenv('WECHAT_APP_ID')
    await AppUserService.completely_company(query_db, user.id, company_data, token)

    return ResponseUtil.success(msg='success', data=None)


@appUserEnterApi.post('/completelyUser', response_model=None, summary="完善个人信息")
async def completely_company(
        person_data: AppUserEnterPerson,
        user: AppUserModel = Depends(AppUserService.get_current_app_user),
        query_db: AsyncSession = Depends(get_db),
        credentials: Optional[HTTPAuthorizationCredentials] = Depends(oauth2_scheme),

):
    token = credentials.credentials
    if token.startswith("Bearer") is False:
        token = f"Bearer {token}"
    person_data.wechatAppId = os.getenv('WECHAT_APP_ID')
    await AppUserService.completely_person(query_db, user.id, person_data, token)

    return ResponseUtil.success(msg='success', data=None)


@appUserEnterApi.get("/getMobile", summary="根据用户token获取手机号")
async def get_mobile(
    user: AppUserModel = Depends(AppUserService.get_current_app_user),
):
    return ResponseUtil.success(msg='success', data={"mobile": user.phonenumber or ""})


@appUserEnterApi.post('/systemRegion/getListAll/{type}', summary="区域列表-透传")
async def get_system_region(
        user: AppUserModel = Depends(AppUserService.get_current_app_user),
        credentials: Optional[HTTPAuthorizationCredentials] = Depends(oauth2_scheme),
        type: int = Path(..., description="区域类型（1-省市，2-省市县）"),
):
    token = credentials.credentials
    if token.startswith("Bearer") is False:
        token = f"Bearer {token}"

    if type in [None, ""]:
        return ResponseUtil.failure(msg="缺少参数")

    result = await AppUserService.get_region(type, token)

    return ResponseUtil.success(msg='success', data=result)


@appUserEnterApi.post('/systemBusiness/getListAll/{type}', summary="获取业务-行业范围列表-透传")
async def get_system_business(
        user: AppUserModel = Depends(AppUserService.get_current_app_user),
        credentials: Optional[HTTPAuthorizationCredentials] = Depends(oauth2_scheme),
        type: int = Path(..., description="业务类型（1-业务范围，2-行业类型）"),
):
    token = credentials.credentials
    if token.startswith("Bearer") is False:
        token = f"Bearer {token}"

    if type in [None, ""]:
        return ResponseUtil.failure(msg="缺少参数")

    result = await AppUserService.get_business(type, token)

    return ResponseUtil.success(msg='success', data=result)


@appUserEnterApi.post('/enterprise/getEnterpriseInfo', summary="查询入驻信息")
async def get_system_business(
        user: AppUserModel = Depends(AppUserService.get_current_app_user),
        credentials: Optional[HTTPAuthorizationCredentials] = Depends(oauth2_scheme)
):
    token = credentials.credentials
    if token.startswith("Bearer") is False:
        token = f"Bearer {token}"

    result = await AppUserService.select_enter_info(token)

    return ResponseUtil.success(msg='success', data=result)
