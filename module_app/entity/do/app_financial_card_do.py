from datetime import datetime
from sqlalchemy import Column, SmallInteger, String, Integer, DateTime, JSON

from config.database import Base


class AppFinancialCard(Base):
    """
    融资卡片表
    """

    __tablename__ = 'app_financial_card'

    id = Column(String(32), primary_key=True, comment='主键ID')
    user_id = Column(String(32), nullable=False, comment='用户ID')
    card_info = Column(JSON, nullable=True, comment="卡片信息")
    urgency_state = Column(Integer, default=0, comment="紧急度 0：不紧急 1：紧急")
    is_complete = Column(Integer, default=0, comment="是否完成 0：未完成 1：已完成")
    create_time = Column(DateTime, comment='创建时间', default=datetime.now())
    update_time = Column(DateTime, comment='更新时间', default=datetime.now())
    status = Column(Integer, default=1, comment='状态（1正常 0删除）')
    version = Column(Integer, default=0, comment='乐观锁版本号')

    __mapper_args__ = {
        "version_id_col": version
    }

class AppUserClickProductRecord(Base):
    """
    用户点击产品的记录信息表
    """

    __tablename__ = "app_user_click_product_record"

    id = Column(Integer, primary_key=True, comment="主键ID")
    user_id = Column(String(32), default="", comment="用户ID")
    mobile = Column(String(11), default="", comment="用户手机号")
    company_code = Column(String(30), default="", comment="公司Code（统一社会信用代码）")
    company_name = Column(String(50), default="", comment="公司名称")
    bank_name = Column(String(100), default="", comment="银行名称")
    product_name = Column(String(100), default="", comment="银行名称")
    max_amount = Column(String(20), default=0, comment="产品最高融资金额（单位为万）")
    estimate_amount = Column(String(20), default=0, comment="产品预估融资金额（单位为万）")
    deleted = Column(SmallInteger, comment="是否删除（0：未删除；1：删除）", default=0)
    create_by = Column(String(64), default="", comment="创建者")
    create_time = Column(DateTime, comment="创建时间", default=datetime.now())
