from fastapi import APIRouter, Depends, Body, Path
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.requests import Request

from config.get_db import get_db
from module_admin.entity.vo.user_vo import CurrentUserModel
from module_admin.service.login_service import LoginService
from module_app.entity.vo.app_order_vo import AppGoodsCreateModel, AppGoodsModel, AppGoodsQueryModel, AppOrderModel, \
    AppOrderQueryModel
from module_app.service.app_order_service import AppOrderService
from utils.page_util import PageRespModel
from utils.response_util import ResponseUtil

orderApi = APIRouter(prefix='/system/app/order')


@orderApi.post("/goods/create", summary="创建商品", response_model=dict)
async def goods_create(
        model: AppGoodsCreateModel = Body(..., description='创建商品对象'),
        db: AsyncSession = Depends(get_db),
        current_user: CurrentUserModel = Depends(LoginService.get_current_user),
):
    await AppOrderService.create_goods(db, model, current_user.user.user_name)
    return ResponseUtil.success()


@orderApi.get("/goods/query", summary="查询商品", response_model=PageRespModel[AppGoodsModel])
async def goods_query(
        db: AsyncSession = Depends(get_db),
        _: CurrentUserModel = Depends(LoginService.get_current_user),
        model: AppGoodsQueryModel = Depends(AppGoodsQueryModel.as_query)
):
    goods_list = await AppOrderService.query_goods(db, model)
    return ResponseUtil.success(data=goods_list)


@orderApi.get("/query",summary="查询订单",response_model=PageRespModel[AppOrderModel])
async def query_order(
        query_db: AsyncSession = Depends(get_db),
        _:  CurrentUserModel = Depends(LoginService.get_current_user),
        model: AppOrderQueryModel = Depends(AppOrderQueryModel.as_query)
):
    order_list = await AppOrderService.query_orders(query_db, model, is_page=True)
    return ResponseUtil.success(data=order_list)


@orderApi.get("/get/{order_id}", summary="查询订单详情",  response_model=AppOrderModel)
async def get_order(
        query_db: AsyncSession = Depends(get_db),
        _:  CurrentUserModel = Depends(LoginService.get_current_user),
        order_id: str = Path(..., title="订单ID")
):
    order = await AppOrderService.get_order_model_by_id(query_db, order_id)
    return ResponseUtil.success(data=order)

