from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from config.get_db import get_db
from module_admin.entity.vo.user_vo import CurrentUserModel
from module_app.service.app_monney_service import AppMoneyService
from utils.response_util import ResponseUtil

appMoneyToolApi = APIRouter(prefix='/app/appMoneyToolApi')


# 金额预警工具接口,通过webhook触发，发送到飞书
@appMoneyToolApi.post('/getApiCallCostSum')
async def getApiCallCostSum(
        query_db: AsyncSession = Depends(get_db),
        level: int = Query(..., description="预警等级"),
):
    return ResponseUtil.success(
        data=await AppMoneyService.getApiCallCostSum(query_db,
                                                     level),
        msg="success"
    )


@appMoneyToolApi.post('/getHighCallCost')
async def getHighCallCost(
        query_db: AsyncSession = Depends(get_db),
):
    return ResponseUtil.success(
        data=await AppMoneyService.get_high_calls(query_db),
        msg="success"
    )


@appMoneyToolApi.post('/getHourCalls')
async def getHourCalls(
        query_db: AsyncSession = Depends(get_db),
        hours: int = Query(..., description="小时"),
):
    return ResponseUtil.success(
        data=await AppMoneyService.get_hour_calls(query_db, hours),
        msg="success")


@appMoneyToolApi.post('/getDaysCalls')
async def getDaysCalls(
        query_db: AsyncSession = Depends(get_db),
):
    return ResponseUtil.success(
        data=await AppMoneyService.get_days_calls(query_db),
        msg="success")
