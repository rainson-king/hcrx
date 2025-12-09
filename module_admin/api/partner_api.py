import os
from typing import Literal
from venv import logger


from fastapi import APIRouter, Depends, Body, Path, Request, Query, BackgroundTasks
from sqlalchemy.ext.asyncio import AsyncSession

from config.get_db import get_db
from module_admin.entity.vo.partner_vo import PartnerCreateModel, PartnerQueryModel, PartnerUpdateModel, \
    PartnerUserCreateModel, PartnerModel, PartnerUserModel, PartnerUserQueryModel, PartnerUserUpdateModel, \
    PartnerNodeModel, PartnerProductModel, PartnerProductCreateModel, PartnerProductQueryModel, \
    PartnerProductUpdateModel, PartnerCountModel, EnterCreateModel
from module_admin.entity.vo.user_vo import CurrentUserModel
from module_admin.service.login_service import LoginService
from module_admin.service.partner_service import PartnerService
from module_admin.util.notification_util import send_wechat_notification_partner
from utils.page_util import PageRespModel
from utils.response_util import ResponseUtil

partnerApi = APIRouter(prefix='/system/partner')


@partnerApi.post('/create', summary="创建服务商", response_model=PartnerModel)
async def create_partner(
        request: Request,
        query_db: AsyncSession = Depends(get_db),
        user: CurrentUserModel = Depends(LoginService.get_current_user),
        model: PartnerCreateModel = Body(..., description="创建服务商对象"),
):
    partner = await PartnerService.create_partner(request.app.state.redis, query_db, model, user.user.user_name,
                                                  )
    return ResponseUtil.success(data=partner)


@partnerApi.post('/query', summary="分页查询服务商", response_model=PageRespModel[PartnerCountModel])
async def query_partner(
        query_db: AsyncSession = Depends(get_db),
        _: CurrentUserModel = Depends(LoginService.get_current_user),
        model: PartnerQueryModel = Depends(PartnerQueryModel.as_query)
):
    return ResponseUtil.success(data=await PartnerService.query_count_partner(query_db, model))


@partnerApi.post('/queryList', summary="查询服务商", response_model=list[PartnerModel])
async def query_partner(
        query_db: AsyncSession = Depends(get_db),
        _: CurrentUserModel = Depends(LoginService.get_current_user),
        model: PartnerQueryModel = Body(..., description="查询参数对象")
):
    return ResponseUtil.success(data=await PartnerService.query_partner(query_db, model, False))


@partnerApi.post('/update/{partner_id}', summary="更新服务商", response_model=PartnerModel)
async def update_partner(
        query_db: AsyncSession = Depends(get_db),
        user: CurrentUserModel = Depends(LoginService.get_current_user),
        model: PartnerUpdateModel = Body(..., description="更新服务商对象"),
        partner_id: str = Path(..., description="主键ID")
):
    return ResponseUtil.success(
        data=await PartnerService.update_partner(query_db, partner_id, model, user.user.user_name)
    )


@partnerApi.post('/get/{partner_id}', summary="获取服务商", response_model=PartnerModel)
async def get_partner(
        query_db: AsyncSession = Depends(get_db),
        _: CurrentUserModel = Depends(LoginService.get_current_user),
        partner_id: str = Path(..., description="主键ID")
):
    partner = await PartnerService.get_model_by_id(query_db, partner_id)
    return ResponseUtil.success(data=partner)


@partnerApi.get('/list', summary="获取服务商", response_model=PartnerNodeModel)
async def get_partner_list(
        query_db: AsyncSession = Depends(get_db),
        model:PartnerQueryModel = Depends(PartnerQueryModel.as_query),
):
    model.status = '0'
    if model.type is None:
        model.type = 'BANK'
    partner = await PartnerService.get_partner_list(query_db, model)
    return ResponseUtil.success(data=partner)


partnerUserApi = APIRouter(prefix='/system/partnerUser')


@partnerUserApi.post('/create', summary="创建服务商人员", response_model=PartnerUserModel)
async def create_partner_user(
        background_tasks: BackgroundTasks,  # 添加这一行
        query_db: AsyncSession = Depends(get_db),
        user: CurrentUserModel = Depends(LoginService.get_current_user),
        models: PartnerUserCreateModel = Body(..., description="创建服务商人员对象"),
):
    return ResponseUtil.success(data=await PartnerService.create_partner_user(background_tasks,query_db, models, user.user.user_name))


@partnerUserApi.post('/get/{partner_user_id}', summary="获取服务商人员", response_model=PartnerUserModel)
async def get_partner_user(
        query_db: AsyncSession = Depends(get_db),
        _: CurrentUserModel = Depends(LoginService.get_current_user),
        partner_user_id: str = Path(..., description="主键ID")
):
    partner_user = await PartnerService.get_partner_user_model_by_id(query_db, partner_user_id)
    return ResponseUtil.success(data=partner_user)


@partnerUserApi.post('/query', summary="分页查询服务商人员", response_model=PageRespModel[PartnerUserModel])
async def query_partner_user(
        query_db: AsyncSession = Depends(get_db),
        _: CurrentUserModel = Depends(LoginService.get_current_user),
        model: PartnerUserQueryModel = Depends(PartnerUserQueryModel.as_query)
):
    return ResponseUtil.success(data=await PartnerService.query_partner_user(query_db, model))


@partnerUserApi.post('/update/{partner_user_id}', summary="更新服务商人员", response_model=PartnerUserModel)
async def update_partner_user(
        query_db: AsyncSession = Depends(get_db),
        user: CurrentUserModel = Depends(LoginService.get_current_user),
        model: PartnerUserUpdateModel = Body(..., description="更新服务商人员对象"),
        partner_user_id: str = Path(..., description="主键ID")
):
    return ResponseUtil.success(
        data=await PartnerService.update_partner_user(query_db, model, partner_user_id, user.user.user_name,)
    )


partnerProductApi = APIRouter(prefix='/system/partnerProduct')


@partnerProductApi.post("/create", summary="创建服务商产品", response_model=PartnerProductModel)
async def create_partner_product(
        query_db: AsyncSession = Depends(get_db),
        user: CurrentUserModel = Depends(LoginService.get_current_user),
        model: PartnerProductCreateModel = Body(..., description="创建服务商产品对象")
):
    return ResponseUtil.success(data=await PartnerService.create_partner_product(query_db, model, user.user.user_name))


@partnerProductApi.post("/query", summary="分页查询服务商产品", response_model=PageRespModel[PartnerProductModel])
async def query_partner_product(
        query_db: AsyncSession = Depends(get_db),
        _: CurrentUserModel = Depends(LoginService.get_current_user),
        model: PartnerProductQueryModel = Depends(PartnerProductQueryModel.as_query)
):
    return ResponseUtil.success(data=await PartnerService.query_product(query_db, model))


@partnerProductApi.post("/queryList", summary="查询服务商产品", response_model=list[PartnerProductModel])
async def query_partner_product(
        query_db: AsyncSession = Depends(get_db),
        _: CurrentUserModel = Depends(LoginService.get_current_user),
        model: PartnerProductQueryModel = Body(..., description="查询参数对象")
):
    return ResponseUtil.success(data=await PartnerService.query_product(query_db, model, False))


@partnerProductApi.post("/get/{partner_product_id}", summary="获取服务商产品", response_model=PartnerProductModel)
async def get_partner_product(
        query_db: AsyncSession = Depends(get_db),
        _: CurrentUserModel = Depends(LoginService.get_current_user),
        partner_product_id: str = Path(..., description="主键ID")
):
    partner_product = await PartnerService.get_product_model_by_id(query_db, partner_product_id)
    return ResponseUtil.success(data=partner_product)


@partnerProductApi.post("/update/{partner_product_id}", summary="更新服务商产品", response_model=PartnerProductModel)
async def update_partner_product(
        db: AsyncSession = Depends(get_db),
        user: CurrentUserModel = Depends(LoginService.get_current_user),
        model: PartnerProductUpdateModel = Body(..., description="更新服务商产品对象"),
        partner_product_id: str = Path(..., description="主键ID")
):
    return ResponseUtil.success(
        data=await PartnerService.update_partner_product(db, partner_product_id, model, user.user.user_name)
    )


@partnerApi.post("/createAfterCheck", summary="审核后创建服务商和企服师")
async def create_after_check(
        request: Request,
        background_tasks: BackgroundTasks,
        query_db: AsyncSession = Depends(get_db),
        params: EnterCreateModel = Body(..., description="入参"),
):

    # 判断key是否正确
    enter_secret_key = os.getenv("ENTER_SECRET_KEY")

    outside_secret_key = request.headers.get("Enter-Secret-Key")
    logger.info(f"外部headers:{request.headers}")
    logger.info(f"外部请求 key：{outside_secret_key}, params:{params}")

    if str(outside_secret_key) != enter_secret_key:
        return ResponseUtil.failure(msg="secret-key错误")

    redis = request.app.state.redis

    # try:
    msg = await PartnerService.create_patner_after_check(query_db, redis, background_tasks, params)
    # except Exception as e:
        # logger.error(f"创建服务商和服务人员失败 {e}")
        # msg = [False, f"创建服务商和服务人员失败 {e}"]

    return ResponseUtil.success(msg=msg[1]) if msg[0] else ResponseUtil.failure(msg=msg[1])

