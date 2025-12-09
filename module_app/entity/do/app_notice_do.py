from datetime import datetime
from sqlalchemy import Column, DateTime, Integer, SmallInteger, String, Text
from config.database import Base


class AppNotice(Base):
    """
    app通知公告表
    """

    __tablename__ = "app_notice"

    id = Column(Integer, primary_key=True, comment="通知公告ID（自增id）")
    notice_title = Column(String(50), comment="通知公告标题", default="")
    notice_type = Column(SmallInteger, comment="通知公告类型（1通知（版本更新） 2公告）")
    notice_mini = Column(SmallInteger, comment="通知的小程序（1企小叮小程序 2地推小程序 3营销小程序）")
    notice_version = Column(String(20), comment="小程序更新的版本号")
    notice_content = Column(Text, comment="通知公告内容", default="")
    notice_remark = Column(Text, comment="通知公告备注", default="")

    status = Column(SmallInteger, comment="通知公告状态（0正常 1关闭）", default=0)
    deleted = Column(SmallInteger, comment="是否删除（0：未删除；1：删除）", default=0)
    create_by = Column(String(64), default="", comment="创建者")
    create_time = Column(DateTime, comment="创建时间", default=datetime.now())
    update_by = Column(String(64), default="", comment="更新者")
    update_time = Column(DateTime, comment="更新时间", default=datetime.now(), onupdate=datetime.now())

class AppNoticeHistoryLog(Base):
    """
    app用户通知公告弹出历史日志表
    """

    __tablename__ = "app_notice_history_log"

    id = Column(Integer, primary_key=True, comment="自增id")
    user_id = Column(String(64), comment="用户id", default="")
    notice_id = Column(Integer, comment="通知公告ID")

    deleted = Column(SmallInteger, comment="是否删除（0：未删除；1：删除）", default=0)
    create_time = Column(DateTime, comment="创建时间", default=datetime.now())
