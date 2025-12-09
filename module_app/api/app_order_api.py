from datetime import timedelta, datetime

from fastapi import APIRouter, Depends, Body, Request, Path, Query
from fastapi.encoders import jsonable_encoder
from sqlalchemy.ext.asyncio import AsyncSession
from starlette import status
from starlette.responses import JSONResponse, Response, StreamingResponse

from config.get_db import get_db
from module_app.entity.do.app_order_do import OrderStatus, AppOrder
from module_app.entity.vo.app_order_vo import AppOrderCreateModel, AppOrderModel, AppOrderQueryModel, \
    PayOrderRespModel, AppGoodsModel, AppGoodsQueryModel, WechatRequestPaymentModel, NewNativePayOrderRespModel, \
    NativePayOrderRespModel, SyncOutsideOrderRequestModel
from module_app.entity.vo.app_user_vo import AppUserModel
from module_app.service.app_order_service import AppOrderService
from module_app.service.app_user_service import AppUserService
from module_tool.util.function_business_data_util import logger
from utils.common_util import AssertUtil, gen_qrcode
from utils.page_util import PageRespModel
from utils.response_util import ResponseUtil
from utils.wechat_pay_utils import wxpay

appOrderApi = APIRouter(prefix='/app/order')


@appOrderApi.post("/create", summary="创建订单", response_model=PayOrderRespModel)
async def create_order(
        request: Request,
        query_db: AsyncSession = Depends(get_db),
        user: AppUserModel = Depends(AppUserService.get_current_app_user),
        model: AppOrderCreateModel = Body(..., description="创建订单对象")
):
    order = await AppOrderService.create_order(query_db, model, user)
    data = await AppOrderService.create_wechat_order(request, order, user)
    return ResponseUtil.success(data=data)


@appOrderApi.post("/createNative", summary="创建微信支付订单,返回微信支付二维码",
                  response_model=NewNativePayOrderRespModel)
async def create_native_order(
        request: Request,
        query_db: AsyncSession = Depends(get_db),
        user: AppUserModel = Depends(AppUserService.get_current_app_user),
        model: AppOrderCreateModel = Body(..., description="创建订单对象")
):
    order = await AppOrderService.create_order(query_db, model, user)
    order_id = order.id
    data = await AppOrderService.create_wechat_native_order(request, order)
    return ResponseUtil.success(data={
        **data,
        "order_id": order_id
    })



@appOrderApi.post("/wechatOrderCallback", summary="微信支付回调", response_model=dict)
async def wechat_order_callback(
        request: Request,
        query_db: AsyncSession = Depends(get_db)
):
    body = await request.body()
    logger.error(f"微信支付回调,header:{request.headers},body:{body}")
    result = wxpay.callback(request.headers, body)
    if not result:
        logger.error(f"微信支付回调失败,header:{request.headers},body:{body}")
        return JSONResponse(status_code=status.HTTP_403_FORBIDDEN,
                            content=jsonable_encoder({"code": "FAIL", "message": "失败"}))
    logger.info(f"收到微信支付回调,result:{result}")
    await AppOrderService.wechat_order_callback(query_db, result['resource'])
    return Response(status_code=status.HTTP_200_OK)


@appOrderApi.get("/query", summary="查询订单", response_model=PageRespModel[AppOrderModel])
async def query_order(
        query_db: AsyncSession = Depends(get_db),
        user: AppUserModel = Depends(AppUserService.get_current_app_user),
        model: AppOrderQueryModel = Depends(AppOrderQueryModel.as_query)
):
    model.user_id = user.id
    model.is_delete = 0
    return ResponseUtil.success(data=await AppOrderService.query_orders(query_db, model, is_page=True))


async def check_order_for_pay(
        order: AppOrder, user_id: str
):
    AssertUtil.true_service(order, "订单不存在")
    AssertUtil.true_service(order.is_delete == 0, "订单已删除")
    AssertUtil.true_service(order.user_id == user_id, "用户不匹配")
    AssertUtil.true_service(order.status == OrderStatus.PENDING.value, "只能支付待支付订单")
    AssertUtil.true_service(order.payment_status != 1, "已支付,不能重复支付")


@appOrderApi.get("/pay/{order_id}", summary="去支付", response_model=WechatRequestPaymentModel)
async def pay_order(
        request: Request,
        query_db: AsyncSession = Depends(get_db),
        user: AppUserModel = Depends(AppUserService.get_current_app_user),
        order_id: str = Path(..., description='订单id')
):
    order = await AppOrderService.get_order_by_id(query_db, order_id)
    await check_order_for_pay(order, user.id)
    data = await AppOrderService.create_wechat_order(request, order, user)
    return ResponseUtil.success(data=data)


@appOrderApi.get("/payCodeUrl/{order_id}", summary="重新生成支付二维码网址,拿到网址转换成二维码可支付",
                 response_model=NativePayOrderRespModel)
async def pay_native_order(
        request: Request,
        query_db: AsyncSession = Depends(get_db),
        user: AppUserModel = Depends(AppUserService.get_current_app_user),
        order_id: str = Path(..., description='订单id')
):
    order = await AppOrderService.get_order_by_id(query_db, order_id)
    await check_order_for_pay(order, user.id)
    data = await AppOrderService.create_wechat_native_order(request, order)
    return ResponseUtil.success(data=data)


@appOrderApi.get("/orderStatus/{order_id}", summary="查询订单状态")
async def order_status(
        order_id: str = Path(..., description='订单id'),
        user: AppUserModel = Depends(AppUserService.get_current_app_user),
        query_db: AsyncSession = Depends(get_db),
):
    # 获取订单状态和创建时间
    result = await AppOrderService.get_order_by_order_userId(query_db, order_id, user.id)
    if result is None:
        return ResponseUtil.success(data=-3)

    orderStatus, create_time = result

    # 检查是否超过15分钟有效期
    if datetime.now() > create_time + timedelta(minutes=15):
        return ResponseUtil.success(data=-4)  # 已过期

    # 原状态检查逻辑
    if orderStatus == 0:
        return ResponseUtil.success(data=0)
    if orderStatus == 1:
        return ResponseUtil.success(data=1)
    if orderStatus == -1:
        return ResponseUtil.success(data=-1)
    if orderStatus == -2:
        return ResponseUtil.success(data=-2)


@appOrderApi.get("/genQrcode")
async def generate_qrcode(
        data: str = Query(..., description="要编码的文本或链接"),
        box_size: int = Query(10, description="box_size"),
        border: int = Query(4, description="border")
):
    return StreamingResponse(await gen_qrcode(data,box_size=box_size,border=border), media_type="image/png")


@appOrderApi.get("/qrcodePay/{order_id}", summary="重新生成支付二维码图片,可以用在<img src='' />中",
                 response_model=NewNativePayOrderRespModel)
async def get_qrcode(
        request: Request,
        query_db: AsyncSession = Depends(get_db),
        order_id: str = Path(..., description='订单id'),
        user: AppUserModel = Depends(AppUserService.get_current_app_user),
        box_size: int = Query(10, description="box_size"),
        border: int = Query(4, description="border"),
):
    # query_params = dict(request.query_params)
    order = await AppOrderService.get_order_by_id(query_db, order_id)
    order_id = order.id
    await check_order_for_pay(order, user.id)
    data = await AppOrderService.create_wechat_native_order(request, order)

    AssertUtil.true_service(data, "微信下单失败")
    AssertUtil.true_service("code_url" in data, "微信下单失败")
    # return StreamingResponse(await gen_qrcode(data["code_url"], **query_params), media_type="image/png")
    return ResponseUtil.success(data={
        **data,
        "order_id": order_id
    })



@appOrderApi.delete("/delete/{order_id}", summary="删除订单", response_model=None)
async def delete_order(
        request: Request,
        query_db: AsyncSession = Depends(get_db),
        user: AppUserModel = Depends(AppUserService.get_current_app_user),
        order_id: str = Path(..., description='订单id')
):
    await AppOrderService.delete_order(query_db, order_id, user.id)
    return ResponseUtil.success(data=None)


@appOrderApi.post("/cancel/{order_id}", summary="取消订单", response_model=None)
async def cancel_order(
        request: Request,
        query_db: AsyncSession = Depends(get_db),
        user: AppUserModel = Depends(AppUserService.get_current_app_user),
        order_id: str = Path(..., description='订单id')
):
    await AppOrderService.cancel_order(query_db, order_id, user.id)
    return ResponseUtil.success(data=None)


appGoodsApi = APIRouter(prefix='/app/goods')


@appGoodsApi.get("/query", summary="查询商品", response_model=PageRespModel[AppGoodsModel])
async def query_goods(
        query_db: AsyncSession = Depends(get_db),
        _: AppUserModel = Depends(AppUserService.get_current_app_user),
        model: AppGoodsQueryModel = Depends(AppGoodsQueryModel.as_query)
):
    model.status = 1
    goods_list = await AppOrderService.query_goods(query_db, model)
    return ResponseUtil.success(data=goods_list)


@appGoodsApi.get("/special", summary="查询特殊商品")
async def query_special_goods(
        query_db: AsyncSession = Depends(get_db)
):
    goods_list = await AppOrderService.query_goods(query_db, AppGoodsQueryModel.model_construct(special=1), False)
    month = [i for i in goods_list if i.specs['special'] == 30]
    year = [i for i in goods_list if i.specs['special'] == 365]
    gongshang = [i for i in goods_list if i.specs['special'] == 1]
    rongzi = [i for i in goods_list if i.specs['special'] == 2]
    qita = [i for i in goods_list if i.specs['special'] == 3]
    return ResponseUtil.success(
        data={
            "month": month[0] if month else {},
            "year": year[0] if year else {},
            "gongshang": gongshang[0] if gongshang else {},
            "rongzi": rongzi[0] if rongzi else {},
            "qita": qita[0] if qita else {}
        }
    )

@appOrderApi.post('/syncOutsideOrder', summary="同步外部订单")
async def sync_outside_order(
    params: SyncOutsideOrderRequestModel,
    query_db: AsyncSession = Depends(get_db),
):
    await AppOrderService.sync_outside_orders(query_db, params)

    return ResponseUtil.success(data=None)
