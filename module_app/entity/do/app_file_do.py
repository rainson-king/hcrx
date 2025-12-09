from datetime import datetime

from sqlalchemy import Column, DateTime, String, BigInteger, Boolean

from config.database import Base


class AppFile(Base):
    """
    文件表
    """

    __tablename__ = 'app_file'

    id = Column(String(32), primary_key=True, comment='文件ID')
    user_id = Column(String(32), comment='用户ID', nullable=False, index=True)
    file_name = Column(String(255), comment='文件名称', nullable=False)
    file_path = Column(String(256), comment='文件路径', nullable=False)
    file_size = Column(BigInteger, comment='文件大小', nullable=False)
    is_delete = Column(Boolean, default=False, nullable=False, comment='是否删除:False-未删除,True-已删除')
    create_time = Column(DateTime, comment='创建时间', default=datetime.now())
    is_app = Column(Boolean, default=True, nullable=False,
                    comment='是否应用文件:False-后台文件user_id记录的是sys_user表的ID,True-前台文件,user_id记录的是app_user表的ID')


# class AppFileEdit(Base):
#     """
#     文件编辑记录表
#     """
#
#     __tablename__ = 'app_file_edit'
#
#     id = Column(String(32), primary_key=True, comment='文件编辑记录ID')
#     file_id = Column(String(32), comment='文件ID', nullable=False)
#     user_id = Column(String(32), comment='用户ID', nullable=False, index=True)
#     parent_id = Column(String(32), comment='父级ID', nullable=False)
#     create_time = Column(DateTime, comment='创建时间', default=datetime.now())