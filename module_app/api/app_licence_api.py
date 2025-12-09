from fastapi import APIRouter, Depends, Request, Query
from sqlalchemy.ext.asyncio import AsyncSession

from config.get_db import get_db
from module_app.entity.vo.app_user_vo import AppUserModel
from module_app.service.app_license_service import AppLicenseService
from module_app.service.app_user_service import AppUserService
from utils.response_util import ResponseUtil

appLicenseApi = APIRouter(prefix='/app/license')


@appLicenseApi.post('/verify', response_model=dict,
                    summary='用户输入授权码,进行激活')
async def verify_license(
        request: Request,
        license_code: str = Query(..., description='授权码'),
        query_db: AsyncSession = Depends(get_db),
        user: AppUserModel = Depends(AppUserService.get_current_app_user)
):
    await AppLicenseService.active_license(
        db=query_db,
        license_code=license_code,
        user_id=user.id
    )
    return ResponseUtil.success()
