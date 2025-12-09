from datetime import datetime

from sqlalchemy import Column, DateTime, String, JSON, SmallInteger

from config.database import Base


class AppAgent(Base):
    """
    agent表
    """

    __tablename__ = 'app_agent'

    id = Column(String(32), primary_key=True, comment='agentID')
    agent_name = Column(String(64), comment='agent名称', nullable=False, unique=True)
    create_by = Column(String(64), default='', comment='创建者')
    create_time = Column(DateTime, comment='创建时间', default=datetime.now())
    update_by = Column(String(64), default='', comment='更新者')
    update_time = Column(DateTime, comment='更新时间', default=datetime.now())
    sort = Column(SmallInteger, default=0, comment='排序')
    status = Column(SmallInteger, default=0, nullable=False, comment='状态:0-不可用,1-可用')
    description = Column(String(256), comment='描述', nullable=True, default=None)
    extend = Column(JSON, comment='扩展字段,前端可用', nullable=True, default=None)
    icon = Column(String(256), comment='图标URL', nullable=True, default=None)

