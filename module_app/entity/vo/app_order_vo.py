from typing import Optional, List

from pydantic import BaseModel, Field, ConfigDict
from pydantic.alias_generators import to_camel

from module_admin.annotation.pydantic_annotation import as_query
from module_admin.entity.vo.common_vo import BasePageModel

from datetime import datetime


class AppOrderCreateModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True)

    goods_id: str = Field(..., description='商品ID')
    count: int = Field(default=1, gt=0, description='商品数量')


class AppGoodsCreateModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True)

    title: str = Field(..., min_length=1, max_length=128, description='商品名称（必填）')
    subtitle: Optional[str] = Field(default=None, max_length=128, description='商品副标题（不超过128字）')
    main_image: str = Field(..., min_length=1, max_length=512, description='商品主图URL（必填）')
    detail_images: Optional[list[str]] = Field(default=None, description='商品详情图URL列表（可选）')

    category_id: int = Field(default=None, description='商品分类ID（可选）')
    status: Optional[int] = Field(default=0, description='商品状态：0-未上架，1-已上架，2-已下架（默认0）')
    price: float = Field(..., gt=0, description='商品价格（单位：元，必须大于0）')
    origin_price: Optional[float] = Field(default=None, description='商品原价（单位：元）')
    stock: int = Field(default=0, ge=0, description='库存数量（默认为0）')
    specs: Optional[dict] = Field(
        default=None,
        description='商品规格信息（JSON格式，如{"颜色": ["红","蓝"], "尺寸": ["S","M"]}）'
    )


class AppGoodsModel(AppGoodsCreateModel):
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True)

    id: Optional[str] = Field(default=None, description='商品ID')


class AppGoodsItemModel(AppGoodsModel):
    count: Optional[int] = Field(default=1, description='商品数量')
    total_price: Optional[float] = Field(default=None, description='商品总价')


class AppOrderModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True)

    id: str = Field(default=None, description='订单ID')
    order_no: str = Field(..., description='订单编号')
    status: Optional[int] = Field(default=0, description='订单状态')
    total_amount: float = Field(default=0.0, description='订单总金额')
    payment_amount: float = Field(default=0.0, description='实际支付金额')
    discount_amount: float = Field(default=0.0, description='优惠金额')
    origin_amount: float = Field(default=0.0, description='原始订单金额')
    payment_method: str = Field(default=..., description='支付方式')
    items: List[AppGoodsItemModel] = Field(description='商品快照')
    user_id: Optional[str] = Field(default=None, description='用户ID')
    create_time: Optional[str] = Field(default=None, description='创建时间')
    update_time: Optional[str] = Field(default=None, description='更新时间')
    payment_time: Optional[str] = Field(default=None, description='支付成功时间')
    payment_status: Optional[int] = Field(default=0, description='支付状态')
    remark: Optional[str] = Field(default=None, description='订单备注')
    extend_info: Optional[dict] = Field(default=None, description='扩展信息')
    expire_time: Optional[str] = Field(default=None, description='微信支付过期时间')


class AppOrderModels(AppOrderModel):
    phonenumber: Optional[str] = Field(default=None, description='用户电话号')


@as_query
class AppOrderQueryModel(BasePageModel):
    status: Optional[int] = Field(default=None, description='订单状态,0待支付,1已支付,-1已取消,-2已退款')
    order_no: Optional[str] = Field(default=None, description='订单号')
    user_id: Optional[str] = Field(default=None, description='用户ID')
    is_delete: Optional[int] = Field(default=None, description='是否删除')
    id: Optional[str] = Field(default=None, description='订单ID')
    payment_status: Optional[int] = Field(default=None, description='支付状态,0未支付,1已支付,2已退款')
    payment_method: Optional[str] = Field(default=None, description='支付类型,1微信,2支付宝')


@as_query
class AppOrderQueryNewModel(BasePageModel):
    status: Optional[int] = Field(default=None, description='订单状态,0待支付,1已支付,-1已取消')
    phonenumber: Optional[str] = Field(default=None, description='用户ID')
    order_no: Optional[str] = Field(default=None, description='订单号')


class WechatRequestPaymentModel(BaseModel):
    prepay_id: Optional[str] = Field(default=None, description='预支付id')
    nonceStr: Optional[str] = Field(default=None, description='随机字符串')
    paySign: Optional[str] = Field(default=None, description='签名')
    signType: Optional[str] = Field(default=None, description='签名算法')
    package: Optional[str] = Field(default=None, description='商品详情')
    timestamp: Optional[str] = Field(default=None, description='时间戳')


class PayOrderRespModel(AppOrderModel, WechatRequestPaymentModel):
    pass


class NativePayOrderRespModel(BaseModel):
    code_url: str = Field(default=None, description='支付地址')


class NewNativePayOrderRespModel(NativePayOrderRespModel):
    order_id: str = Field(default=None, description='订单ID')



@as_query
class AppGoodsQueryModel(BasePageModel):
    title: Optional[str] = Field(default=None, description='商品名称')
    category_id: Optional[int] = Field(default=None, description='商品分类ID')
    status: Optional[int] = Field(default=None, description='商品状态,0 未上架,1 已上架,2 已下架')
    type: Optional[int] = Field(default=None, description='商品类型,0 虚拟商品')
    report_count: Optional[int] = Field(default=None, description='包含报告数量')
    business_report_count: Optional[int] = Field(default=None, description='包含工商报告数量')
    special: Optional[int] = Field(default=None, description='是否是专题商品,0 否,1 是')
    # 2025年5月16日11:58:15
    other_report_count: Optional[int] = Field(default=None, description='包含8大报告数量')

# 同步外部订单
class SyncOutsideOrderRequestModel(BaseModel):

    phone: Optional[str] = Field(description="用户手机号")
    goods_id: Optional[str] = Field(description="商品id")
    total_amount: Optional[float] = Field(description='订单总金额')
    payment_amount: Optional[float] = Field(description='实际支付金额')
    discount_amount: Optional[float] = Field(description='优惠金额')
    origin_amount: Optional[float] = Field(description='原始订单金额')
    payment_method: Optional[str] = Field(default='WECHAT', description='支付方式')
    payment_time: Optional[datetime] = Field(description='支付成功时间')
    transaction_no: Optional[str] = Field(description="第三方流水号")
    extend_info: Optional[str] = Field(default=None, description='扩展信息')
    count: Optional[int] = Field(default=1, description="商品个数")
    invite_order_no: Optional[str] = Field(description="地推订单no")
    invite_group_id: Optional[int] = Field(default=None, description="地推团队id")
    invite_group_member_id: Optional[int] = Field(default=None, description="地推团队成员id")
    invite_group_name: Optional[str] = Field(default=None, description="地推团队名称")
    invite_group_member_mobile: Optional[str] = Field(default=None, description="地推团队成员手机号")
    data_source: Optional[str] = Field(default=None, description="数据来源（地铁推广：metro；没有时来源默认为地推用户）")


