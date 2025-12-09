from datetime import datetime

from sqlalchemy import Column, DateTime, String, Integer, JSON

from config.database import Base


class SysPartner(Base):
    """
    合作商/服务商
    """
    __tablename__ = 'sys_partner'
    id = Column(String(32), primary_key=True, comment='主键ID')
    dept_id = Column(Integer, nullable=False, index=True, comment='部门ID')

    type = Column(String(16), nullable=False, comment='类型')
    main_img = Column(String(256), nullable=True, comment='背景图片')
    bank_name= Column(String(32), nullable=True, comment='银行机构')

    create_time = Column(DateTime, default=datetime.now(), comment='创建时间/入驻时间')
    update_time = Column(DateTime, default=datetime.now(), onupdate=datetime.now(), comment='更新时间')
    create_by = Column(String(64), nullable=False, comment='创建人')
    update_by = Column(String(64), nullable=False, comment='更新人')


class SysPartnerUser(Base):
    """
    合作商/服务商用户
    """
    __tablename__ = 'sys_partner_user'
    id = Column(String(32), primary_key=True, comment='主键ID')
    user_id = Column(Integer, nullable=False, index=True, comment='用户ID')
    partner_id = Column(String(32), nullable=False, index=True, comment='合作商ID')

    employ_year = Column(String(16), nullable=True, comment='从业年限')
    customer_served = Column(String(16), nullable=True, comment='服务过的客户数')
    bank_province = Column(String(16), nullable=True, comment='所属分行')
    bank_city = Column(String(16), nullable=True, comment='所属支行')
    bank_city_address = Column(String(128), nullable=True, comment='支行地址')
    job_title = Column(String(16), nullable=True, comment='职位')


    create_time = Column(DateTime, default=datetime.now(), comment='创建时间')
    update_time = Column(DateTime, default=datetime.now(), onupdate=datetime.now(), comment='更新时间')

    create_by = Column(String(64), nullable=False, comment='创建人')
    update_by = Column(String(64), nullable=False, comment='更新人')


class SysPartnerProduct(Base):
    """
    合作商/服务商产品
    """
    __tablename__ = 'sys_partner_product'
    id = Column(String(32), primary_key=True, comment='主键ID')

    partner_id = Column(String(32), nullable=False, index=True, comment='合作商ID')
    dept_id = Column(Integer, nullable=False, index=True, comment='部门ID')
    name = Column(String(32), nullable=False, index=True, comment='产品名称')
    desc = Column(String(256), nullable=True, comment='描述')
    tags = Column(JSON, nullable=True, comment='标签')
    max_amount= Column(String(16), nullable=True, comment='最高额度')
    interest_rate = Column(String(16), nullable=True, comment='利率')
    status = Column(String(1), default='0', comment='帐号状态（0正常 1停用）')

    create_time = Column(DateTime, default=datetime.now(), comment='创建时间')
    update_time = Column(DateTime, default=datetime.now(), onupdate=datetime.now(), comment='更新时间')

    create_by = Column(String(64), nullable=False, comment='创建人')
    update_by = Column(String(64), nullable=False, comment='更新人')
