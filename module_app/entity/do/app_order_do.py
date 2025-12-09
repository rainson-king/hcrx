from datetime import datetime
from enum import Enum

from sqlalchemy import Column, String, DateTime, DECIMAL, JSON, SmallInteger, BigInteger
from sqlalchemy import Integer

from config.database import Base


class AppGoodsSku(Base):
    """
    用户信息表
    """

    __tablename__ = 'app_goods_sku'

    id = Column(String(32), primary_key=True, comment='商品')
    title = Column(String(128), nullable=False, comment='商品名称')
    subtitle = Column(String(256), comment='商品副标题')
    main_image = Column(String(512), comment='主图URL')
    detail_images = Column(JSON, comment='详情图URL列表', default=list)

    status = Column(SmallInteger, comment="商品状态,0 未上架,1 已上架,2 已下架", default=0)
    price = Column(DECIMAL(10, 2), default=0, comment='售价币种,人民币')
    origin_price = Column(DECIMAL(10, 2), comment='原价币种,人民币')
    stock = Column(Integer, default=0, comment='库存')
    specs = Column(JSON, comment='规格组合（如 {"color":"红", "size":"XL"}）')

    type = Column(SmallInteger, comment="商品类型,0 虚拟商品", default=0)
    category_id= Column(Integer, comment='商品分类_ID')
    create_by = Column(String(64), default='', comment='创建者')
    create_time = Column(DateTime, comment='更新时间', default=datetime.now())
    update_by = Column(String(64), default='', comment='更新者')
    update_time = Column(DateTime, comment='更新时间', default=datetime.now(),onupdate=datetime.now())
    version = Column(Integer, default=0, comment='乐观锁版本号')

    __mapper_args__ = {
        "version_id_col": version
    }

class GoodsCategory(Enum):
    """
    VIP
    REPORT
    """
    VIP=0
    REPORT=1

class OrderStatus(Enum):
    """订单状态枚举"""
    PENDING = 0  # 待支付
    PAID = 1  # 已支付
    CANCELLED = -1  # 已取消
    REFUNDED = -2  # 已退款
    EXPIRED = -4  # 已过期


class PaymentMethod(Enum):
    """支付方式枚举"""
    WECHAT = "WECHAT"
    ALIPAY = "ALIPAY"


class AppOrder(Base):
    """
    订单信息表
    """
    __tablename__ = 'app_order'

    # 基础信息
    id = Column(String(32), primary_key=True, comment='订单ID')
    order_no = Column(String(64), unique=True, index=True, comment='订单编号（业务侧可读编号）')
    user_id = Column(String(32), index=True, nullable=False, comment='用户ID')
    # 金额信息 origin_amount=total_amount+discount_amount
    origin_amount= Column(DECIMAL(10, 2), nullable=False, comment='原始订单金额（单位：元）')
    total_amount = Column(DECIMAL(10, 2), nullable=False, comment='订单总金额（单位：元）')
    payment_amount = Column(DECIMAL(10, 2), nullable=False, comment='实际支付金额（单位：元）')
    discount_amount = Column(DECIMAL(10, 2), default=0.00, comment='优惠金额（单位：元）')

    # 商品信息
    items = Column(JSON, comment='商品快照 [{"goods_id": "xxx", "name": "...", "price": 99.00}]')

    # 状态信息
    status = Column(SmallInteger, default=OrderStatus.PENDING.value, comment='订单状态')
    payment_method = Column(String(32), comment='支付方式（WECHAT/ALIPAY）')
    payment_status = Column(SmallInteger, default=0, comment='支付状态（0未支付 1已支付 -1 支付失败）')

    # 时间信息
    create_time = Column(DateTime, default=datetime.now, comment='订单创建时间')
    payment_time = Column(DateTime, comment='支付成功时间')
    update_time = Column(DateTime, default=datetime.now, onupdate=datetime.now, comment='最后更新时间')

    # 扩展信息
    remark = Column(String(512), comment='订单备注')
    extend_info = Column(JSON, comment='扩展信息（如优惠券信息、支付渠道数据等）')

    #
    delete_time = Column(DateTime, comment='删除时间')
    is_delete = Column(SmallInteger, default=0, comment='是否删除')
    # 乐观锁
    version = Column(BigInteger, default=0, comment='版本号')

    __mapper_args__ = {
        "version_id_col": version
    }


class AppOrderTransaction(Base):
    """
    订单交易流水表
    """
    __tablename__ = 'app_order_transaction'

    id = Column(String(32), primary_key=True, comment='流水ID')
    order_id = Column(String(32), index=True, nullable=False, comment="订单ID")
    user_id = Column(String(32), index=True, nullable=False, comment="用户ID")
    amount = Column(DECIMAL(10, 2), nullable=False, comment='交易金额')
    transaction_type = Column(SmallInteger, comment='交易类型（1支付 2退款）')
    transaction_no = Column(String(64), unique=True, comment='第三方支付流水号')
    create_time = Column(DateTime, default=datetime.now, comment='创建时间')
    update_time = Column(DateTime, default=datetime.now, onupdate=datetime.now, comment='更新时间')
    # 乐观锁
    version = Column(BigInteger, default=0, comment='版本号')
    extend_info =Column(JSON, default={},comment='扩展信息')
    __mapper_args__ = {
        "version_id_col": version
    }
