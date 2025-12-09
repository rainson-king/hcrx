import json
from fastapi import APIRouter, Body, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from config.get_db import get_db
from module_admin.entity.vo.tyc_parent_vo import ThirdInterfaceTycReq, ThirdInterfaceWfqReq
from module_admin.entity.vo.user_vo import CurrentUserModel
from module_admin.service.login_service import LoginService
from module_admin.service.third_interface_tyc_service import ThirdInterfaceTycService
from module_admin.service.third_interface_wfq_service import ThirdInterfaceWfqService
from utils.response_util import ResponseUtil


thirdInterfaceApi = APIRouter(prefix='/third/interface')

@thirdInterfaceApi.post("/syncThirdInterfaceInfoFromTYC", summary="同步天眼查接口信息")
async def syncThirdInterfaceInfoFromTYC(
        db: AsyncSession = Depends(get_db),
        model: ThirdInterfaceTycReq = Body(..., description='请求参数'),
        current_user: CurrentUserModel = Depends(LoginService.get_current_user)
):
    await ThirdInterfaceTycService.syncThirdInterfaceInfoFromTYC(db, model, current_user.user.user_name)
    return ResponseUtil.success()

@thirdInterfaceApi.post("/syncThirdInterfaceInfoFromWFQ", summary="同步微风企接口信息")
async def syncThirdInterfaceInfoFromWFQ(
        db: AsyncSession = Depends(get_db),
        model: ThirdInterfaceWfqReq = Body(..., description='请求参数'),
        current_user: CurrentUserModel = Depends(LoginService.get_current_user)
):
    await ThirdInterfaceWfqService.syncThirdInterfaceInfoFromWFQ(db, model, current_user.user.user_name)
    return ResponseUtil.success()

@thirdInterfaceApi.get("/wfqLogin", summary="同步微风企接口前先登录")
async def wfqLogin():
    data = await ThirdInterfaceWfqService.wfqLogin("true")
    return ResponseUtil.success(data=data)

@thirdInterfaceApi.get("/testFields", summary="测试json解析成字段属性")
async def testFields(returnParamJson: str):
    data = json.loads(returnParamJson)
    # result = await ThirdInterfaceTycService._extractAllFields(data, 846, None, "user_name")
    result = []
    return ResponseUtil.success(data=result)

@thirdInterfaceApi.post("/updateFieldFullKey", summary="同步字段的fullKey")
async def update_field_full_key(
    db: AsyncSession = Depends(get_db),
    model: ThirdInterfaceTycReq = Body(..., description='请求参数'),
    current_user: CurrentUserModel = Depends(LoginService.get_current_user)
):
    await ThirdInterfaceTycService.update_field_full_key(db, model, current_user.user.user_name)
    return ResponseUtil.success()
