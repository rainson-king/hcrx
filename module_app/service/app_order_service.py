import json
from datetime import datetime, time, timedelta
import os

from dateutil.relativedelta import relativedelta
from decimal import Decimal
from typing import Any, List, Optional

from fastapi import Request, BackgroundTasks
import httpx
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from wechatpayv3 import WeChatPayType

from module_admin.dao.dict_dao import DictDataDao
from module_admin.entity.vo.user_vo import UserInfoModel
from module_app.dao.app_goods_sky_dao import AppGoodsSkuDao
from module_app.dao.app_user_dao import AppUserDao
from module_app.entity.do.app_order_do import AppGoodsSku, AppOrder, PaymentMethod, OrderStatus, AppOrderTransaction
from module_app.entity.do.app_session_do import AppChatSession
from module_app.entity.do.app_user_do import AppUser, AppUserInviteOrderExtend
from module_app.entity.vo.app_goods_vo import AppGoodsInfoReqModel
from module_app.entity.vo.app_order_vo import AppOrderCreateModel, AppGoodsCreateModel, AppGoodsQueryModel, \
    AppGoodsModel, AppGoodsItemModel, AppOrderQueryModel, AppOrderModel, PayOrderRespModel, AppOrderQueryNewModel, \
    AppOrderModels, SyncOutsideOrderRequestModel
from module_app.entity.vo.app_user_vo import AppUserInviteQueryModel, AppUserModel, AppUserOrderInfoResModel
from module_app.service.app_user_service import AppUserService
from utils.common_util import AssertUtil, get_uuid, get_redis_config
from utils.log_util import logger
from utils.page_util import PageResponseModel, PageUtil, PageRespModel
from utils.time_format_util import format_rfc3339_cn
from utils.wechat_pay_utils import wxpay, sign_prepay_id
from exceptions.exception import ServiceException




class AppOrderDao:
    @classmethod
    async def get_goods_by_id(cls, db: AsyncSession, goods_id: str):
        return (
            await db.execute(
                select(AppGoodsSku)
                .where(AppGoodsSku.id == goods_id)
            )
        ).scalars().first()

    @classmethod
    async def create_order(cls, db: AsyncSession, app_order: AppOrder):
        db.add(app_order)
        await db.flush()
        return app_order

    @classmethod
    async def create_sku(cls, db: AsyncSession, model: AppGoodsCreateModel, user_name: str):
        goods = AppGoodsSku(
            **model.model_dump(exclude_unset=True),
            create_by=user_name, id=get_uuid()
        )
        db.add(goods)
        await db.flush()

    @classmethod
    async def query_goods(cls, db: AsyncSession, model: AppGoodsQueryModel, is_page: bool = True):
        assert model, 'query is required'
        query = select(AppGoodsSku).where(
            AppGoodsSku.title.like(f"%{model.title}%") if model.title else True,
            AppGoodsSku.category_id == model.category_id if model.category_id else True,
            AppGoodsSku.status == model.status if model.status else True,
            AppGoodsSku.type == model.type if model.type else True,
            AppGoodsSku.specs[
                'addReportCount'].as_integer() > model.report_count if model.report_count is not None else True,
            AppGoodsSku.specs['special'].as_integer() >= model.special if model.special is not None else True,
            AppGoodsSku.specs['addBusinessReportCount'].as_integer() > model.business_report_count
            if model.business_report_count is not None else True,
            AppGoodsSku.specs['addOtherReportCount'].as_integer() > model.other_report_count
            if model.other_report_count is not None else True,
        ).order_by(AppGoodsSku.create_time.desc())

        def callback(result: List[AppGoodsSku]):
            return [AppGoodsModel.model_construct(**x.__dict__) for x in result]

        return await PageUtil.paginate(db, query, model.page_num, model.page_size, is_page, row_callback=callback)

    @classmethod
    async def get_order_by_id(cls, db: AsyncSession, order_id: str) -> None | AppOrder:
        return (
            await db.execute(
                select(AppOrder)
                .where(AppOrder.id == order_id)
            )
        ).scalars().first()

    @classmethod
    async def get_order_by_user_id(cls, db: AsyncSession, user_id: str) -> None | AppOrder:
        assert user_id, "user_id is require"
        return (
            await db.execute(
                select(AppOrder)
                .where(AppOrder.user_id == user_id, AppOrder.is_delete == 0)
                .order_by(AppOrder.create_time.desc())
            )
        ).scalars().all()

    @classmethod
    async def get_metro_order_by_params(cls, db: AsyncSession, 
                                        user_ids: List,
                                        page_num: int,
                                        page_size: int,
                                        is_page: bool = True):
        assert user_ids, 'query is required'

        # 初始化查询
        query = select(AppOrder).where(
            AppOrder.user_id.in_(user_ids),
            AppOrder.is_delete == 0
        ).order_by(AppOrder.create_time.desc())

        def _get_order_no_by_extend_info(extend_info: Any) -> Optional[str]:
            # 处理 extend_info：确保是字典类型
            if isinstance(extend_info, str):
                try:
                    # 尝试将字符串转成字典（假设是 JSON 格式）
                    extend_info = json.loads(extend_info)
                except json.JSONDecodeError:
                    # 若转字典失败（比如字符串不是 JSON 格式），默认给空字典
                    extend_info = {}

            # 现在可以安全用 get 方法取值了
            out_trade_no = extend_info.get("out_trade_no", "")
            return out_trade_no


        def callback(result: List[AppUserOrderInfoResModel]):
            ss = [AppUserOrderInfoResModel.model_construct(**x.__dict__) for x in result]
            for x in ss:
                x.create_time = x.create_time.strftime('%Y-%m-%d %H:%M:%S') if x.create_time else ""
                x.payment_time = x.payment_time.strftime('%Y-%m-%d %H:%M:%S') if x.payment_time else ""
                x.out_trade_no = _get_order_no_by_extend_info(x.extend_info)
                x.payment_amount = x.payment_amount.normalize() if x.payment_amount else 0
                x.total_amount = x.total_amount.normalize() if x.total_amount else 0
            return ss

        return await PageUtil.paginate(db, query, page_num, page_size, is_page, row_callback=callback)

    @classmethod
    async def add_order_transaction(cls, query_db, t):
        query_db.add(t)
        await query_db.flush()

    @classmethod
    async def query_order_by_expire_time(cls, db: AsyncSession, delay_time: timedelta):
        return (
            await db.execute(
                select(AppOrder)
                .where(
                    AppOrder.status == OrderStatus.PENDING.value,
                    AppOrder.create_time <= datetime.now() - delay_time,
                    AppOrder.is_delete == 0
                )
            )
        ).scalars().all()

    @classmethod
    async def query_order_by_transaction_no(cls, db: AsyncSession, transaction_no: str) -> None | AppOrderTransaction:
        assert transaction_no, 'transaction_no is require'
        return (
            await db.execute(
                select(AppOrderTransaction).where(
                    AppOrderTransaction.transaction_no == transaction_no
                )
            )
        ).scalars().first()

class AppOrderService:

    @classmethod
    async def get_order_by_order_userId(cls, db, order_id, user_id) -> tuple[int, datetime] | None:
        result = await db.execute(
            select(AppOrder.status, AppOrder.create_time)
            .where(AppOrder.id == order_id, AppOrder.user_id == user_id)
        )
        return result.first()



    @classmethod
    async def create_order(cls, db: AsyncSession, model: AppOrderCreateModel, user: AppUserModel) -> AppOrder:
        """
        创建订单
        """
        app_goods = await cls.get_goods_by_id(db, model.goods_id)
        AssertUtil.true_service(app_goods, "商品不存在")
        AssertUtil.true_service(app_goods.status == 1, "商品不存在!")
        AssertUtil.true_service(app_goods.stock > model.count, "商品库存不足")
        try:
            total_all_amount = app_goods.price * model.count
            order_id = get_uuid()
            app_order = AppOrder(
                id=order_id,
                order_no=datetime.now().strftime('%Y%m%d%H%M%S%f')[:-3] + order_id[:4],
                user_id=user.id,
                total_amount=total_all_amount,
                payment_amount=total_all_amount,
                origin_amount=total_all_amount,
                discount_amount=0,
                items=[
                    AppGoodsItemModel.model_construct(
                        **app_goods.__dict__, count=model.count, total_price=total_all_amount
                    ).model_dump(mode='json', exclude_unset=True)
                ],
                payment_method=PaymentMethod.WECHAT.value,
                payment_status=0,
                extend_info={}
            )
            await AppOrderDao.create_order(db, app_order)
            app_goods.stock = app_goods.stock - model.count
            await db.commit()
            return await cls.get_order_by_id(db, order_id)
        except Exception as e:
            await db.rollback()
            raise e

    @classmethod
    async def create_wechat_order(
            cls,
            request: Request,
            order: AppOrder,
            user: AppUserModel
    ) -> PayOrderRespModel:
        notify_url = f"{request.base_url}/app/order/wechatOrderCallback"
        status_code, result = wxpay.pay(
            description="-".join([goods['title'] for goods in order.items]),
            out_trade_no=order.id,
            amount={'total': int(order.total_amount * 100), 'currency': 'CNY'},
            payer={"openid": user.open_id},
            notify_url=notify_url,
            time_expire=format_rfc3339_cn(timedelta(minutes=15)),
        )
        AssertUtil.true_service(status_code == 200, f"请求微信接口失败:{result}")
        prepay_info = json.loads(result)
        sign_info = sign_prepay_id(prepay_info['prepay_id'])
        return PayOrderRespModel.model_construct(**order.__dict__, **sign_info)

    @classmethod
    async def create_wechat_native_order(
            cls,
            request: Request,
            order: AppOrder,
            timedelay: timedelta = timedelta(minutes=15)
    ):
        notify_url = f"{request.base_url}app/order/wechatOrderCallback"
        status_code, result = wxpay.pay(
            description="-".join([goods['title'] for goods in order.items]),
            out_trade_no=order.id,
            amount={'total': int(order.total_amount * 100), 'currency': 'CNY'},
            # payer={"openid": user.open_id},
            notify_url=notify_url,
            time_expire=format_rfc3339_cn(timedelay),
            pay_type=WeChatPayType.NATIVE
        )
        AssertUtil.true_service(status_code == 200, f"请求微信接口失败:{result}")
        prepay_info = json.loads(result)
        return prepay_info

    @classmethod
    async def get_goods_by_id(cls, db: AsyncSession, goods_id: str) -> AppGoodsSku:
        return await AppOrderDao.get_goods_by_id(db, goods_id)

    @classmethod
    async def wechat_order_callback(cls, query_db: AsyncSession, param: dict):

        AssertUtil.true_service("trade_state" in param, "微信支付回调失败,状态为空")
        AssertUtil.true_service("out_trade_no" in param, "微信支付回调失败,订单号为空")
        order_id = param["out_trade_no"]
        order = await cls.get_order_by_id(query_db, order_id)
        AssertUtil.true_service(order, "订单不存在")
        app_user = await AppUserDao.get_user_by_id(query_db, order.user_id)
        if order.status != OrderStatus.PENDING.value:
            logger.error(f"订单状态不正确,预期:{OrderStatus.PENDING.value},实际:{order.status},订单号:{order_id}")
            return
        try:
            if param["trade_state"] == "SUCCESS":
                pay_total = Decimal(param['amount']['total']) / 100
                payer_total = Decimal(param['amount']['payer_total']) / 100
                discount_total = pay_total - payer_total
                order.payment_status = 1
                order.payment_time = datetime.now()
                order.payment_amount = pay_total
                order.status = OrderStatus.PAID.value
                order.extend_info = param
                order.update_time = datetime.now()
                t = AppOrderTransaction(
                    id=get_uuid(),
                    order_id=order_id,
                    user_id=order.user_id,
                    amount=pay_total,
                    transaction_type=1,
                    transaction_no=param['transaction_id'],
                    extend_info={
                        "channel_real_pay": pay_total.to_eng_string(),
                        "channel_discount": discount_total.to_eng_string()
                    }
                )
                for goods in order.items:
                    await cls.goods_apply(query_db, order, app_user, AppGoodsModel.model_construct(**goods))
                await AppOrderDao.add_order_transaction(query_db, t)
                await query_db.commit()
                # background_queue: BackgroundTasks = BackgroundTasks()
                # background_queue.add_task(
                #     cls.check_user_origin,
                #     user_id=app_user.id,
                #     query_db=query_db,
                #     order_id=order.id
                # )
            if param["trade_state"] == "NOTPAY" or param["trade_state"] == "CLOSED":
                order.status = OrderStatus.CANCELLED.value
                order.payment_status = -1
                order.update_time = datetime.now()
                await query_db.commit()
            if param["trade_state"] == "REFUND":
                order.status = OrderStatus.REFUNDED.value
                order.update_time = datetime.now()
                order.extend_info = param
                await query_db.commit()
        except Exception as e:
            logger.error(f"微信支付回调失败,订单号:{order_id},错误信息:{e}")
            await query_db.rollback()
            return

    @classmethod
    async def create_goods(cls, db: AsyncSession, model: AppGoodsCreateModel, user_name: str):
        AssertUtil.true_service(model.price > 0, "商品价格必须大于0")

        try:
            await AppOrderDao.create_sku(db, model, user_name)
            await db.commit()
        except Exception as e:
            await db.rollback()
            raise e

    @classmethod
    async def query_goods(cls, db: AsyncSession, model: AppGoodsQueryModel, is_page: bool = True):
        return await AppOrderDao.query_goods(db, model, is_page)

    @classmethod
    async def get_order_by_id(cls, db: AsyncSession, order_id) -> AppOrder | None:
        return await AppOrderDao.get_order_by_id(db, order_id)

    @classmethod
    async def get_order_model_by_id(cls, db: AsyncSession, order_id) -> AppOrderModel | None:
        order = await AppOrderDao.get_order_by_id(db, order_id)
        s = AppOrderModel.model_construct(**order.__dict__, expire_time=order.create_time + timedelta(minutes=15))
        s.items = [AppGoodsItemModel.model_construct(**t) for t in order.items]
        return s

    @classmethod
    async def query_orders(
            cls, db: AsyncSession, model: AppOrderQueryModel, is_page: bool = True
    ) -> PageRespModel[AppOrderModel] | List[AppOrderModel]:
        query = select(AppOrder).where(
            AppOrder.user_id == model.user_id if model.user_id else True,
            AppOrder.status == model.status if model.status is not None else True,
            AppOrder.order_no == model.order_no if model.order_no else True,
            AppOrder.is_delete == model.is_delete if model.is_delete is not None else True,
            AppOrder.payment_status == model.payment_status if model.payment_status is not None else True,
            AppOrder.payment_method == model.payment_method if model.payment_method else True,
            AppOrder.id == model.id if model.id else True,
        ).order_by(AppOrder.create_time.desc())

        def callback(result: List[AppOrder]):
            p = []
            for x in result:
                s = AppOrderModel.model_construct(**x.__dict__, expire_time=x.create_time + timedelta(minutes=15))
                s.items = [AppGoodsItemModel.model_construct(**t) for t in x.items]
                p.append(s)
            return p

        return await PageUtil.paginate(db, query, model.page_num, model.page_size, is_page, row_callback=callback)

    @classmethod
    async def delete_order(cls, db: AsyncSession, order_id: str, user_id: str):
        app_order = await  cls.get_order_by_id(db, order_id)
        AssertUtil.true_service(app_order, "订单不存在")
        AssertUtil.true_service(app_order.user_id == user_id, "订单不存在")
        AssertUtil.true_service(app_order.payment_status != 1, "支付中,不允许删除")
        try:
            app_order.is_delete = 1
            app_order.delete_time = datetime.now()
            await db.commit()
        except Exception as e:
            await db.rollback()
            raise e

    @classmethod
    async def cancel_order(cls, db: AsyncSession, order_id: str, user_id: str):
        app_order = await cls.get_order_by_id(db, order_id)
        AssertUtil.true_service(app_order, "订单不存在")
        AssertUtil.true_service(app_order.user_id == user_id, "订单不存在")
        AssertUtil.true_service(app_order.status == OrderStatus.PENDING.value, "订单状态不正确,删除失败")
        app_order.remark = f"{app_order.remark},{datetime.now().isoformat()}:超时时自动取消订单" if app_order.remark else f"{datetime.now().isoformat()}:超时自动取消订单"
        app_order.status = OrderStatus.CANCELLED.value
        await db.commit()

    @classmethod
    async def goods_apply(cls, query_db: AsyncSession, order: AppOrder, user: AppUser, goods: AppGoodsModel) -> None:
        if goods.specs is None:
            return
        add_report_count = 0
        vip_renewal = None
        add_business_report_count = 0
        add_other_report_count = 0
        if "addReportCount" in goods.specs:
            add_report_count += goods.specs["addReportCount"]
        if "vipRenewal" in goods.specs:
            vip_renewal = relativedelta(**goods.specs["vipRenewal"])
        if "addBusinessReportCount" in goods.specs:
            add_business_report_count += goods.specs["addBusinessReportCount"]
        if 'addOtherReportCount' in goods.specs:
            add_other_report_count += goods.specs['addOtherReportCount']
        await cls.add_report_count(query_db, order, user, add_report_count)
        await cls.renewal_vip(query_db, order, user, vip_renewal)
        await cls.add_industry_report_count(query_db, order, user, add_business_report_count)
        await cls.add_other_report_count(query_db, order, user, add_other_report_count)

    @classmethod
    async def add_report_count(cls, query_db: AsyncSession, order: AppOrder, user: AppUser, add_report_count: int):
        if add_report_count <= 0:
            return
        user.report_count += add_report_count
        user.update_time = datetime.now()

    @classmethod
    async def add_industry_report_count(cls, query_db: AsyncSession, order: AppOrder, user: AppUser,
                                        add_business_report_count: int):
        if add_business_report_count <= 0:
            return
        user.business_report_count += add_business_report_count
        user.update_time = datetime.now()

    @classmethod
    async def add_other_report_count(cls, query_db: AsyncSession, order: AppOrder, user: AppUser,
                                     add_other_report_count: int):
        if add_other_report_count <= 0:
            return
        user.other_report_count += add_other_report_count
        user.update_time = datetime.now()

    @classmethod
    async def renewal_vip(cls, query_db: AsyncSession, order: AppOrder, user: AppUser,
                          vip_renewal: relativedelta | None):
        if vip_renewal is None:
            return
        if user.vip_expire_time is None or user.vip_expire_time < datetime.now():
            user.vip_expire_time = datetime.now()
        user.vip_expire_time += vip_renewal
        user.vip_user = 1
        user.update_time = datetime.now()

    @classmethod
    async def query_order_by_expire_time(cls, db: AsyncSession, delay_time: timedelta):
        return await AppOrderDao.query_order_by_expire_time(db, delay_time)

    @classmethod
    async def cancel_order_by_expire_time(cls, db: AsyncSession, delay_time: timedelta):
        orders = await cls.query_order_by_expire_time(db, delay_time)
        order_id_map = [(order.id, order.user_id) for order in orders]
        for tu in order_id_map:
            try:
                await cls.cancel_order(db, tu[0], tu[1])
            except:
                logger.exception(f"订单取消失败,订单号:{tu[0]}")
                # 继续执行

    @classmethod
    async def check_user_origin(cls, query_db: AsyncSession, user_id: str, order_id: str):
        try:
            user_invite = await AppUserService.get_invite_by_user_id(query_db, user_id)
            if not user_invite:
                return
            if user_invite.reward_report_count > 0:
                return
            app_user = await AppUserService.get_by_id(query_db, user_invite.invite_user_id)
            if not app_user:
                return
            if app_user.status != 1:
                return
            app_user.report_count += 1
            user_invite.reward_report_count += 1
            await query_db.commit()
        except Exception as e:
            await query_db.rollback()
            logger.exception("奖励用户失败")

    @classmethod
    async def query_new_orders(
            cls,
            db: AsyncSession,
            current_user: UserInfoModel,  # 添加当前用户参数
            model: AppOrderQueryNewModel,
            is_page: bool = True
    ) -> PageRespModel[AppOrderModels] | List[AppOrderModels]:

        # 基础查询条件
        conditions = [
            AppUser.phonenumber == model.phonenumber if model.phonenumber is not None else True,
            AppOrder.status == model.status if model.status is not None else True,
            AppOrder.order_no == model.order_no if model.order_no else True,
            AppOrder.is_delete == 0
        ]

        # 权限控制
        if current_user and current_user.role_ids != '1':  # 非管理员用户
            # 先查询与当前咨询师有过BANK会话的用户ID列表
            bank_users_result = await db.execute(
                select(
                    AppChatSession.user_id.distinct()
                ).where(
                    AppChatSession.type == 'BANK',
                    AppChatSession.info['cs_id'].as_string() == str(current_user.user_id)
                )
            )
            bank_users = bank_users_result.scalars().all()

            if bank_users:
                # 只查询这些用户的订单
                conditions.append(AppOrder.user_id.in_(bank_users))
            else:
                # 如果没有符合条件的用户，确保查询返回空结果
                conditions.append(False)

        # 构建查询
        query = (
            select(AppOrder, AppUser.phonenumber)
            .join(AppUser, AppOrder.user_id == AppUser.id)
            .where(*conditions)
            .order_by(AppOrder.create_time.desc())
        )

        def callback(result: List[tuple[AppOrder, str]]):  # 注意这里返回的是元组列表
            p = []
            for order, phonenumber in result:  # 解包元组
                s = AppOrderModels.model_construct(
                    **order.__dict__,
                    expire_time=order.create_time + timedelta(minutes=15),
                    phonenumber=phonenumber  # 添加用户电话号码
                )
                s.items = [AppGoodsItemModel.model_construct(**t) for t in order.items]
                p.append(s)
            return p

        return await PageUtil.paginate(db, query, model.page_num, model.page_size, is_page, row_callback=callback)


    @classmethod
    async def sync_outside_orders(
            cls,
            query_db: AsyncSession,
            params: SyncOutsideOrderRequestModel
    ):
        phone = params.phone
        AssertUtil.true_service(phone, "必须上传用户手机号")

        # 查询商品是否存在
        app_goods = await cls.get_goods_by_id(query_db, params.goods_id)
        AssertUtil.true_service(app_goods, "商品不存在")
        AssertUtil.true_service(app_goods.stock > params.count, "商品库存不足")

        # 查询该用户是否存在
        exists_app_user = await AppUserDao.get_by_phone(query_db, phone)
        # 不存在就创建
        if not exists_app_user:

            # 不添加新用户福利
            create_time = datetime.now()
            report_count = 0
            business_count = 0
            other_report_count = 0
            vip_expire_time = create_time
            source = 1
            try:
                if params.data_source:
                    dict_data_list = await DictDataDao.query_dict_data_list(query_db, "user_data_source")
                    source_dict = {dict_data.dict_label: dict_data.dict_value for dict_data in dict_data_list}
                    if params.data_source in source_dict:
                        source = int(source_dict[params.data_source])
                    else:
                        logger.error(f"info sync_outside_orders 数据来源没有配置 data_source:{params.data_source}")
            except Exception as e:
                logger.error(f"info sync_outside_orders exception data_source:{params.data_source} {e}")

            try:
                exists_app_user = await AppUserDao.add_user(
                    query_db,
                    phone=phone,
                    create_time=create_time,
                    update_time=create_time,
                    username=phone,
                    avatar=await get_redis_config('sys.wechat.defaultAvatar') or "",
                    vip_expire_time=vip_expire_time,
                    report_count=report_count,
                    business_report_count=business_count,
                    other_report_count=other_report_count,
                    source=source
                )
            except Exception as e:
                raise ServiceException(message=f"创建用户失败：{e}")
        # 获取到最终的user_id
        user_id = exists_app_user.id

        # 生成订单
        try:
            order_id = get_uuid()
            try:
                extendInfo=json.loads(params.extend_info) if params.extend_info else {}
            except Exception as e:
                logger.error(f"extend_info json change exception: {e}")
                extendInfo=params.extend_info
            app_order = AppOrder(
                id=order_id,
                order_no=datetime.now().strftime('%Y%m%d%H%M%S%f')[:-3] + order_id[:4],
                user_id=user_id,
                total_amount=params.total_amount,
                payment_amount=params.payment_amount,
                origin_amount=params.origin_amount,
                discount_amount=params.discount_amount,
                items=[
                    AppGoodsItemModel.model_construct(
                        **app_goods.__dict__, count=params.count, total_price=params.total_amount
                    ).model_dump(mode='json', exclude_unset=True)
                ],
                payment_method=params.payment_method,
                payment_status=0,
                extend_info=extendInfo,
            )
            await AppOrderDao.create_order(query_db, app_order)
            app_goods.stock = app_goods.stock - params.count
            await query_db.commit()
        except Exception as e:
            await query_db.rollback()
            raise ServiceException(message=f"创建订单失败：{e}")

        # 保存地推用户扩展信息
        try:

            info = AppUserInviteOrderExtend(
                order_id=order_id,
                user_id=user_id,
                transaction_no=params.transaction_no,
                invite_order_no=params.invite_order_no,
                invite_group_id=params.invite_group_id,
                invite_group_name=params.invite_group_name,
                invite_group_member_id=params.invite_group_member_id,
                invite_group_member_mobile=params.invite_group_member_mobile,
                create_time=datetime.now()
            )

            await AppUserDao.save_user_invite_order_extend(query_db, info)
            await query_db.commit()
        except Exception as e:
            await query_db.rollback()
            logger.error(f"save_user_invite_order_extend exception {e}")

        # 检查transaction_no是否存在，该值为唯一值
        order_exist = await AppOrderDao.query_order_by_transaction_no(query_db, params.transaction_no)
        if order_exist:
            raise ServiceException(message=f"流水号：{params.transaction_no}已存在，无法重复更新")

        # 处理支付成功的订单
        try:
            order = await cls.get_order_by_id(query_db, order_id)

            order.payment_status = 1
            order.update_time = datetime.now()
            order.payment_time = params.payment_time
            order.status = 1
            t = AppOrderTransaction(
                id=get_uuid(),
                order_id=order_id,
                user_id=user_id,
                amount=params.total_amount,
                transaction_type=1,
                transaction_no=params.transaction_no,
                extend_info={
                    "channel_real_pay": params.payment_amount,
                    "channel_discount": params.discount_amount
                }
            )
            app_user = await AppUserDao.get_user_by_id(query_db, order.user_id)
            for goods in order.items:
                await cls.goods_apply(query_db, order, app_user, AppGoodsModel.model_construct(**goods))

            await AppOrderDao.add_order_transaction(query_db, t)
            await query_db.commit()
        except Exception as e:
            await query_db.rollback()
            raise ServiceException(message=f"更新支付订单失败：{e}")

        return True

    @classmethod
    async def query_user_order_list(cls, db: AsyncSession, user_id: str):
        logger.info(f"query_user_order_list start user_id:{user_id}")
        orderList = await AppOrderDao.get_order_by_user_id(db, user_id)
        if not orderList:
            logger.info(f"query_user_order_list user_id:{user_id} is not order")
            return []
        
        def _get_order_no_by_extend_info(extend_info: Any) -> Optional[str]:
            # 处理 extend_info：确保是字典类型
            if isinstance(extend_info, str):
                try:
                    # 尝试将字符串转成字典（假设是 JSON 格式）
                    extend_info = json.loads(extend_info)
                except json.JSONDecodeError:
                    # 若转字典失败（比如字符串不是 JSON 格式），默认给空字典
                    extend_info = {}

            # 现在可以安全用 get 方法取值了
            out_trade_no = extend_info.get("out_trade_no", "")
            return out_trade_no
        out_order_ids = []
        for item in orderList:
            out_trade_no = _get_order_no_by_extend_info(item.extend_info)
            out_order_ids.append(out_trade_no)
        return_data = await cls._query_profit_amount_list(out_order_ids)
        return_data_dict = {item.get("orderNo"): item.get("profitAmount", 0) for item in return_data if item.get("orderNo", "")}
        result = []
        for item in orderList:
            out_trade_no = _get_order_no_by_extend_info(item.extend_info)
            record = AppUserOrderInfoResModel.model_construct(
                order_no=item.order_no,
                status=item.status,
                total_amount=item.total_amount.normalize() if item.total_amount else 0,
                payment_amount=item.payment_amount.normalize() if item.payment_amount else 0,
                profit_amount=Decimal(str(return_data_dict.get(out_trade_no, 0))).normalize(),
                create_time=item.create_time.strftime('%Y-%m-%d %H:%M:%S') if item.create_time else "",
                payment_time=item.payment_time.strftime('%Y-%m-%d %H:%M:%S') if item.payment_time else ""
            )
            result.append(record)
        logger.info(f"query_user_order_list end user_id:{user_id}")
        return result

    @classmethod
    async def _query_profit_amount_list(cls, order_ids: List[str]):
        logger.info(f"_query_profit_amount_list start order_ids:{order_ids}")
        if not order_ids:
            return []

        url_prev = os.getenv("ENTER_URL_PREV")
        url = f"{url_prev}api/outside/invite/manage/getProfitAmountList"
        body = {
            "orderIds": order_ids
        }
        logger.info(f"向外部接口{url}发送：{body}")
        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(url, json=body, timeout=1000)
        except httpx.HTTPError as e:
            return False, f"请求外部接口失败：{e}"

        return_data = []

        if response.status_code == 200:
            try:
                res_data = response.json()
                logger.info(f"外部接口返回:{res_data}")
                api_code = res_data.get("code")
                if api_code == 0:
                    return_data = res_data.get("data")
                else:
                    message = f'外部接口返回内容报错：{res_data.get("msg", "")}'
                    logger.error(message)
            except Exception as e:
                message = f"解析数据失败：{response.content}  {e}"
                logger.error(message)
        else:
            message = f"请求接口返回失败：{response.status_code}"
            logger.error(message)

        logger.info(f"_query_profit_amount_list end order_ids:{order_ids}")
        return return_data

    @classmethod
    async def query_metro_order_list(cls, db: AsyncSession, model: AppUserInviteQueryModel):
        logger.info(f"query_metro_order_list start model:{model}")

        # 地铁推广周期
        dict_data_list = await DictDataDao.query_dict_data_list(db, "subway_invite_range")
        range_dict = {dict_data.dict_label: dict_data.dict_value for dict_data in dict_data_list}
        start_time_dt = datetime.combine(datetime.strptime(range_dict["start_time"], "%Y-%m-%d"), time(00, 00, 00))
        end_time_dt = datetime.combine(datetime.strptime(range_dict["end_time"], "%Y-%m-%d"), time(23, 59, 59))
        user_ids = await AppUserDao.query_invite_user_ids_list(db, model, start_time_dt, end_time_dt)
        if not user_ids:
            result = PageResponseModel(
                rows=[],
                pageNum=model.page_num,
                pageSize=model.page_size,
                total=0,
                hasNext=False
            )
            logger.info(f"query_metro_order_list end no data model:{model}")
            return result
        orderList = await AppOrderDao.get_metro_order_by_params(db, user_ids, model.page_num, model.page_size)
        
        out_order_ids = [item.out_trade_no for item in orderList.rows]
        return_data = await cls._query_profit_amount_list(out_order_ids)
        return_data_dict = {item.get("orderNo"): item.get("profitAmount", 0) for item in return_data if item.get("orderNo", "")}
        for item in orderList.rows:
            item.profit_amount=Decimal(str(return_data_dict.get(item.out_trade_no, 0))).normalize()
        
        logger.info(f"query_metro_order_list end model:{model}")
        return orderList




