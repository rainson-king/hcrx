from datetime import datetime

from sqlalchemy import Column, DateTime, String, Text, Enum, JSON, Boolean, SmallInteger

from config.database import Base


class AppRagflowKnowledgeBase(Base):
    """
    知识库表
    """
    __tablename__ = 'app_ragflow_knowledge_base'

    id = Column(String(32), primary_key=True, comment='知识库ID')
    user_id = Column(String(128), unique=True, nullable=False, comment='用户ID')
    name = Column(String(128), nullable=False, comment='用户ID')
    knowledge_base_id = Column(String(128), nullable=False, comment='知识库ID')
    chat_id = Column(String(128), nullable=True, comment='聊天助手ID')
    chunk_method = Column(String(128), nullable=False, comment='分块方法')
    create_time = Column(DateTime, comment='创建时间', default=datetime.now())
    update_time = Column(DateTime, comment='更新时间', default=datetime.now())
