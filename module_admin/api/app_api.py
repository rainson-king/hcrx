from typing import List
from fastapi import APIRouter, Depends, Body, Query, Request, Path
from sqlalchemy.ext.asyncio import AsyncSession

from config.get_db import get_db
from module_admin.entity.vo.user_vo import CurrentUserModel
from module_admin.service.login_service import LoginService
from module_app.entity.vo.app_company_vo import AppReportQueryModel, AppReportModel
from module_app.entity.vo.app_license_vo import AppLicenseModel, AppLicenseCreateModel, AppLicenseQueryModel, \
    AppLicenseExchangeModel
from module_app.entity.vo.app_order_vo import AppOrderModels, AppOrderQueryNewModel
from module_app.entity.vo.app_user_vo import AppUserCallbackReqModel, AppUserCallbackResModel, AppUserInfoReqModel, AppUserInviteQueryModel, AppUserInviteTotalResModel, AppUserOrderInfoResModel, AppUserQueryModel, AppUserExtendUpdateModel, AppUserExtendModel, \
    AppUserModel
from module_app.service.app_company_service import AppCompanyService
from module_app.service.app_license_service import AppLicenseService
from module_app.service.app_order_service import AppOrderService
from module_app.service.app_user_service import AppUserService
from utils.page_util import PageResponseModel, PageRespModel
from utils.response_util import ResponseUtil

sysAppUserApi = APIRouter(prefix='/system/app/user')


@sysAppUserApi.get('/query', summary='查询用户列表', response_model=PageResponseModel)
async def query_user_list(
        model: AppUserQueryModel = Depends(AppUserQueryModel.as_query),
        db: AsyncSession = Depends(get_db),
        user: CurrentUserModel = Depends(LoginService.get_current_user)
):
    return ResponseUtil.success(data=await AppUserService.query(db, model, user.user, True))

@sysAppUserApi.get('/queryInviteList', summary='查询地铁推广用户列表', response_model=PageResponseModel)
async def query_invite_user_list(
    model: AppUserInviteQueryModel = Depends(AppUserInviteQueryModel.as_query),
    db: AsyncSession = Depends(get_db),
    _: CurrentUserModel = Depends(LoginService.get_current_user)
):
    return ResponseUtil.success(data=await AppUserService.query_invite_user_list(db, model))

@sysAppUserApi.get('/queryInviteTotal', summary='查询地铁推广用户统计数据', response_model=AppUserInviteTotalResModel)
async def query_invite_total(
    model: AppUserInviteQueryModel = Depends(AppUserInviteQueryModel.as_query),
    db: AsyncSession = Depends(get_db),
    _: CurrentUserModel = Depends(LoginService.get_current_user)
):
    return ResponseUtil.success(data=await AppUserService.query_invite_total(db, model))

@sysAppUserApi.get('/queryUserOrderList/{userId}', summary='查询推广用户订单列表', response_model=List[AppUserOrderInfoResModel])
async def query_user_order_list(
    userId: str = Path(..., description="用户id"),
    db: AsyncSession = Depends(get_db),
    _: CurrentUserModel = Depends(LoginService.get_current_user)
):
    return ResponseUtil.success(data=await AppOrderService.query_user_order_list(db, userId))

@sysAppUserApi.get('/queryOrderList', summary='查询地铁推广订单列表', response_model=PageResponseModel)
async def query_metro_order_list(
    model: AppUserInviteQueryModel = Depends(AppUserInviteQueryModel.as_query),
    db: AsyncSession = Depends(get_db),
    _: CurrentUserModel = Depends(LoginService.get_current_user)
):
    return ResponseUtil.success(data=await AppOrderService.query_metro_order_list(db, model))

@sysAppUserApi.get("/get/{user_id}", summary="查询用户详情", response_model=AppUserModel)
async def get_user_by_id(
        user_id: str = Path(..., description="用户ID"),
        db: AsyncSession = Depends(get_db),
        _: CurrentUserModel = Depends(LoginService.get_current_user)
):
    return ResponseUtil.success(data=await AppUserService.get_user_model_by_id(db, user_id))


@sysAppUserApi.post("/getDetail", summary="根据手机号查询用户详情")
async def get_user_by_id(
        phonenumber: str = Body(description="用户手机号"),
        userType: int = Body(default=0, description="用户类型 0：普通用户 1：专家"),
        db: AsyncSession = Depends(get_db),
        _: CurrentUserModel = Depends(LoginService.get_current_user)
):
    return ResponseUtil.success(data=await AppUserService.get_user_detail_by_phone(db, phonenumber, userType))

@sysAppUserApi.post("/saveCallbackRecord", summary="保存回访记录信息")
async def save_callback_record(
        model: AppUserCallbackReqModel = Body(..., description="回访记录信息对象"),
        db: AsyncSession = Depends(get_db),
        userInfo: CurrentUserModel = Depends(LoginService.get_current_user)
):
    await AppUserService.save_callback_record(db, model, userInfo.user)
    return ResponseUtil.success()

@sysAppUserApi.get("/queryCallbackRecord/{selId}", summary="查询回访记录信息", response_model=List[AppUserCallbackResModel])
async def query_callback_record(
        selId: str = Path(..., description="用户id"),
        db: AsyncSession = Depends(get_db),
        userInfo: CurrentUserModel = Depends(LoginService.get_current_user)
):
    result = await AppUserService.query_callback_record(db, selId, userInfo.user)
    return ResponseUtil.success(data=result)

@sysAppUserApi.post("/getBusinessList", summary="获得行业类型列表")
async def get_business_list(
        db: AsyncSession = Depends(get_db),
        _: CurrentUserModel = Depends(LoginService.get_current_user)
):
    return ResponseUtil.success(data=await AppUserService.get_business_list(db))

@sysAppUserApi.post("/saveRemark", summary="保存用户备注信息")
async def save_callback_record(
        selId: str = Body(..., description="用户id"),
        remark: str = Body(..., description="回访记录信息"),
        db: AsyncSession = Depends(get_db),
        userInfo: CurrentUserModel = Depends(LoginService.get_current_user)
):
    await AppUserService.saveRemark(db, selId, remark, userInfo.user)
    return ResponseUtil.success()

@sysAppUserApi.post("/updateInviteUserInfo", summary="更新地推用户信息")
async def upd_invite_user_info(
        model: AppUserInfoReqModel = Body(..., description="地推用户信息对象"),
        db: AsyncSession = Depends(get_db),
        current_user: CurrentUserModel = Depends(LoginService.get_current_user)
):
    await AppUserService.upd_invite_user_info(db, model, current_user.user)
    return ResponseUtil.success()


@sysAppUserApi.get('/mobileExists', response_model=bool, summary="判断手机号是否存在")
async def mobile_exists(
        mobile: str = Query(..., description="手机号"),
        db: AsyncSession = Depends(get_db),
        _: CurrentUserModel = Depends(LoginService.get_current_user)
):
    return ResponseUtil.success(data=(await AppUserService.get_by_phone(db, mobile)) is not None)


@sysAppUserApi.get("/extend/{user_id}", summary="获取用户扩展信息", response_model=AppUserExtendModel)
async def get_user_extend(
        user_id: str = Path(..., description="用户ID"),
        db: AsyncSession = Depends(get_db),
        _: CurrentUserModel = Depends(LoginService.get_current_user)
):
    return await AppUserService.get_user_extend_by_user_id(db, user_id)


@sysAppUserApi.post("/extend/{user_id}", summary="更新用户扩展信息", response_model=AppUserExtendModel)
async def update_user_extend(
        user_id: str = Path(..., description="用户ID"),
        model: AppUserExtendUpdateModel = Body(..., description="扩展信息"),
        db: AsyncSession = Depends(get_db),
        _: CurrentUserModel = Depends(LoginService.get_current_user)
):
    return await AppUserService.update_user_extend(db, user_id, model)


sysAppLicenseApi = APIRouter(prefix='/system/app/license')


@sysAppLicenseApi.post("/create", summary="创建授权码", response_model=AppLicenseModel)
async def create_license(
        model: AppLicenseCreateModel = Body(..., description="都必填,默认为0"),
        db: AsyncSession = Depends(get_db),
        current_user: CurrentUserModel = Depends(LoginService.get_current_user)
):
    return ResponseUtil.success(
        data=await AppLicenseService.create(db, model, current_user.user.user_name),
        msg="success"
    )


@sysAppLicenseApi.delete("/void/{license_id}", summary="解除授权")
async def void_license(
        license_id: str,
        db: AsyncSession = Depends(get_db),
        current_user: CurrentUserModel = Depends(LoginService.get_current_user)
):
    await AppLicenseService.void_license(
        db=db,
        license_id=license_id,
        update_by=current_user.user.user_name
    )
    return ResponseUtil.success()


@sysAppLicenseApi.get("/query", summary="查询授权码列表", response_model=PageResponseModel)
async def query_license_list(
        model: AppLicenseQueryModel = Depends(AppLicenseQueryModel.as_query),
        db: AsyncSession = Depends(get_db),
        _: CurrentUserModel = Depends(LoginService.get_current_user)
):
    return ResponseUtil.success(data=await AppLicenseService.query(db, model, True))


@sysAppLicenseApi.post("/change", summary="换绑手机号", response_model=PageResponseModel)
async def change_license(
        request: Request,
        model: AppLicenseExchangeModel = Body(..., description="授权码信息"),
        db: AsyncSession = Depends(get_db),
        current_user: CurrentUserModel = Depends(LoginService.get_current_user)
):
    await AppLicenseService.exchange_license(
        request=request,
        db=db,
        model=model,
        create_by=current_user.user.user_name
    )
    return ResponseUtil.success()


@sysAppLicenseApi.post("/renew", summary="续约", response_model=AppLicenseModel)
async def create_license(
        model: AppLicenseCreateModel = Body(..., description="都必填,默认为0"),
        db: AsyncSession = Depends(get_db),
        current_user: CurrentUserModel = Depends(LoginService.get_current_user)
):
    return ResponseUtil.success(
        data=await AppLicenseService.renew_license(db, model, current_user.user.user_name),
        msg="success"
    )


sysAppReportApi = APIRouter(prefix='/system/app/report')


@sysAppReportApi.get("/get/{report_id}", summary="获取报告")
async def get_report(
        report_id: str = Path(..., description="报告ID"),
        db: AsyncSession = Depends(get_db),
        # _: CurrentUserModel = Depends(LoginService.get_current_user)
):
    return ResponseUtil.success(data=await AppCompanyService.get_report_model_by_id(db, report_id))


@sysAppReportApi.get("/query", summary="查询报告列表", response_model=PageRespModel[AppReportModel])
async def query_report_list(
        model: AppReportQueryModel = Depends(AppReportQueryModel.as_query),
        db: AsyncSession = Depends(get_db),
        _: CurrentUserModel = Depends(LoginService.get_current_user)
):
    return ResponseUtil.success(data=await AppCompanyService.query_report(db, model, True, True))

@sysAppReportApi.get("/queryNotAuth", summary="查询报告列表(不检查权限)", response_model=PageRespModel[AppReportModel])
async def query_report_list(
        model: AppReportQueryModel = Depends(AppReportQueryModel.as_query),
        db: AsyncSession = Depends(get_db),
):
    return ResponseUtil.success(data=await AppCompanyService.query_report(db, model, True, True))


@sysAppReportApi.get("/queryReportState", summary="查询报告", response_model=PageRespModel[AppReportModel])
async def query_report_list(
        report_id: str = Query(description="报告id"),
        db: AsyncSession = Depends(get_db),
):
    return ResponseUtil.success(data=await AppCompanyService.query_report_state(db, report_id))


@sysAppReportApi.get("/createAuthRequest", summary="创建授权申请")
async def create_auth_request(
        report_id: str = Query(..., description="报告ID"),
        db: AsyncSession = Depends(get_db),
        user: CurrentUserModel = Depends(LoginService.get_current_user)
):
    await AppCompanyService.create_auth_request(db, user.user, report_id)
    return ResponseUtil.success()


@sysAppReportApi.get("/order/queryList", summary="查询用户订单", response_model=PageRespModel[AppOrderModels])
async def query_order(
        request: Request,
        query_db: AsyncSession = Depends(get_db),
        user: CurrentUserModel = Depends(LoginService.get_current_user),
        model: AppOrderQueryNewModel = Depends(AppOrderQueryNewModel.as_query)
):
    return ResponseUtil.success(data=await AppOrderService.query_new_orders(query_db, user.user, model, is_page=True))
