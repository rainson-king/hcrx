from datetime import datetime

from sqlalchemy import Column, Integer, String, DateTime, Text, JSON, Float

from config.database import Base


class ActivitiesDo(Base):
    __tablename__ = 'activities'
    id = Column(Integer, primary_key=True, autoincrement=True, comment='活动id')
    activities_name = Column(String(50), nullable=False, unique=True, default='', comment='活动名称')
    activities_description = Column(String(100), nullable=True, default='', comment='活动内容')
    # 活动权益类型: 1-会员, 2-工商诊断次数, 3-融资报告次数，4-8大报告 默认为1
    benefit_type = Column(JSON, nullable=False, default=1, comment='权益类型')
    report_counts = Column(JSON, nullable=True, default='{}',
                           comment='报告次数配置: {"business": 1, "finance": 2, "other": 3}')

    activity_people_num = Column(Integer, nullable=True, default=0, comment='活动参与人数')
    effective_people_num = Column(Integer, nullable=True, default=0, comment='权益已生效人数')
    activity_cost = Column(Float, nullable=True, default=0.0, comment='活动总成本')

    # 权益截止时间：当为会员时，表示会员截止时间
    membership_expire_date = Column(DateTime, nullable=True, comment='会员权益截止时间（年月日）')
    member_phone_numbers = Column(JSON, nullable=False, comment='参与手机号列表（JSON字符串）')
    create_time = Column(DateTime, nullable=True, default=datetime.now(), comment='创建时间')
    expire_time = Column(DateTime, nullable=True, default=datetime.now(), comment='结束时间')
