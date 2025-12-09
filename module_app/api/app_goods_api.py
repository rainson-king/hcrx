from typing import List
from fastapi import APIRouter, Body, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from config.get_db import get_db
from module_admin.entity.vo.user_vo import CurrentUserModel
from module_admin.service.login_service import LoginService
from module_app.entity.vo.app_common_vo import SysDictResModel
from module_app.entity.vo.app_goods_vo import AppGoodsCreateReqModel, AppGoodsEditReqModel, AppGoodsInfoReqModel, AppGoodsResModel, AppGoodsSkuReqModel
from module_app.service.app_goods_sku_service import AppGoodsSkuService
from utils.page_util import PageRespModel
from utils.response_util import ResponseUtil


appGoodsSkuApi = APIRouter(prefix='/app/goodsSku')

@appGoodsSkuApi.get("/querySpecialList", summary="查询商品类型列表", response_model=List[SysDictResModel])
async def query_special_list(
        _: CurrentUserModel = Depends(LoginService.get_current_user),
        query_db: AsyncSession = Depends(get_db)
):
    special_list = await AppGoodsSkuService.query_special_list(query_db)
    return ResponseUtil.success(data=special_list)

@appGoodsSkuApi.get("/queryGoodsList", summary="查询商品列表", response_model=PageRespModel[AppGoodsResModel])
async def query_goods_list(
        query_db: AsyncSession = Depends(get_db),
        _: CurrentUserModel = Depends(LoginService.get_current_user),
        model: AppGoodsSkuReqModel = Depends(AppGoodsSkuReqModel.as_query)
):
    goods_list = await AppGoodsSkuService.query_goods_list(query_db, model)
    return ResponseUtil.success(data=goods_list)


@appGoodsSkuApi.post("/createGoods", summary="创建商品", response_model=dict)
async def goods_create(
        model: AppGoodsEditReqModel = Body(..., description='创建商品对象'),
        query_db: AsyncSession = Depends(get_db),
        current_user: CurrentUserModel = Depends(LoginService.get_current_user),
):
    await AppGoodsSkuService.create_goods(query_db, model, current_user.user.user_name)
    return ResponseUtil.success()

@appGoodsSkuApi.get("/queryGoodsInfo", summary="查询商品信息", response_model=AppGoodsResModel)
async def query_goods_info(
        query_db: AsyncSession = Depends(get_db),
        _: CurrentUserModel = Depends(LoginService.get_current_user),
        model: AppGoodsInfoReqModel = Depends(AppGoodsInfoReqModel)
):
    goods_info = await AppGoodsSkuService.query_goods_info(query_db, model)
    return ResponseUtil.success(data=goods_info)
