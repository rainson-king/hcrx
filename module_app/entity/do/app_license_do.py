from datetime import datetime

from sqlalchemy import Column, DateTime, Integer, String, SmallInteger

from config.database import Base


class AppLicense(Base):
    """
    授权码表
    """

    __tablename__ = 'app_license'

    id = Column(String(32), primary_key=True, comment='授权码ID')
    create_by = Column(String(64), default='', comment='创建者')
    create_time = Column(DateTime, comment='创建时间', default=datetime.now())
    update_by = Column(String(64), default='', comment='更新者')
    update_time = Column(DateTime, comment='更新时间', default=datetime.now())
    user_id = Column(String(32), comment='用户ID', nullable=False, index=True)
    phonenumber = Column(String(11), nullable=False, comment='手机号码', index=True)
    status = Column(Integer, default=0, nullable=False, comment='状态:0-未激活,1-已激活,2-已过期')
    start_time = Column(DateTime, comment='激活开始时间', nullable=True, default=None)
    end_time= Column(DateTime, comment='激活结束时间', nullable=True, default=None)
    duration_day = Column(Integer, comment='授权天数', nullable=False, default=0)
    duration_month = Column(Integer, comment="授权月数", nullable=False, default=0)
    duration_year = Column(Integer, comment="授权年数", nullable=False, default=0)
    license_code=Column(String(32), comment='授权码', nullable=False,default="",index=True)
    is_delete=Column(SmallInteger, default=0, comment='是否删除', nullable=False)
    version = Column(Integer, default=0, comment='乐观锁版本号')

    __mapper_args__ = {
        "version_id_col": version
    }

class AppLicenseActive(Base):

    __tablename__ = 'app_license_active'

    id = Column(String(32), primary_key=True, comment='授权记录ID')
    user_id = Column(String(32), comment='用户ID', nullable=False, index=True)
    create_time = Column(DateTime, comment='创建时间', default=datetime.now())
    start_time = Column(DateTime, comment='激活开始时间', default=datetime.now())
    end_time = Column(DateTime, comment='激活结束时间', nullable=True, default=None)
    license_id = Column(String(32), comment='用户ID', nullable=False, index=True)
    create_by = Column(String(64), default='', comment='创建者')
