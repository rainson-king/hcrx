from datetime import datetime

from sqlalchemy import Column, DateTime, String, JSON, SmallInteger

from config.database import Base


class AppChatSession(Base):
    """
    会话记录表
    """
    __tablename__ = 'app_chat_session'

    id = Column(String(32), primary_key=True, comment='会话记录ID')
    user_id = Column(String(32), comment='用户ID', nullable=False, index=True)
    agent_id = Column(String(32), comment='agentID', nullable=False)
    company_id = Column(String(32), comment='公司ID', nullable=True, default=None)
    create_time = Column(DateTime, comment='创建时间', default=datetime.now())
    update_time = Column(DateTime, comment='更新时间', default=datetime.now())
    session_name = Column(String(256), comment='会话名称,取用户的第一条消息', nullable=False)
    type = Column(String(32), comment='会话类型:NORMAL:人机/客服,BANK:银行, Ragflow: READ',default='NORMAL', nullable=False)
    info = Column(JSON, comment='扩展字段,会话信息', nullable=True, default=None)
    is_delete = Column(SmallInteger, default=0, comment='是否删除')


class AppChatMessage(Base):
    """
    会话记录消息表
    """
    __tablename__ = 'app_chat_message'

    id = Column(String(32), primary_key=True, comment='会话消息ID')
    session_id = Column(String(32), comment='会话ID', nullable=False)
    user_id = Column(String(32), comment='用户ID', nullable=False)
    sender = Column(String(32), comment='发送者', nullable=False)
    message = Column(JSON, comment='消息', nullable=False)
    message_type = Column(String(32), comment='消息类型:text,image,audio,video,file,report', nullable=False)
    create_time = Column(DateTime, comment='创建时间', default=datetime.now())

