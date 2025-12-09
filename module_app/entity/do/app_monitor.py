from datetime import datetime

from sqlalchemy import Column, String, JSON, DateTime, SmallInteger, Integer
from config.database import Base


class AppMonitor(Base):
    """
    应用监控表 - 用于跟踪报告生成状态和进度
    """
    __tablename__ = 'app_monitor'

    # 主键字段
    id = Column(String(32), primary_key=True, comment='主键ID')

    # 关联ID字段
    user_id = Column(String(32), nullable=False, comment='用户ID')
    session_id = Column(String(32), nullable=False, comment='会话ID')
    message_id = Column(String(32), comment='消息ID')
    report_id = Column(String(32), comment='报告ID')
    company_id = Column(String(32), comment='公司ID')
    templateId = Column(Integer, comment='报告模版ID')

    # 状态字段
    status = Column(SmallInteger, default=0, comment='报告状态,0 未生成,1 生成中,2 已生成报告, -1 生成失败')
    progress_status = Column(SmallInteger, default=0, comment='生成报告进度状态，范围0-100')
    deleted = Column(SmallInteger, default=0, comment='逻辑删除状态：0:未删除   1:已删除')

    # 业务字段
    type = Column(SmallInteger,
                  comment='报告类型,0:融资报告,1:工商报告,2:企业全景报告,3:税务风险报告-税优版,4:投资尽调报告,5:企业尽调报告,6:供应商尽调报告,7:融资服务报告,8:财政补贴报告,9:经营参谋报告')
    remark = Column(String(512), comment='备注')

    # 操作人字段
    create_by = Column(String(255), comment='创建人')
    update_by = Column(String(64), comment='更新人')

    # 时间戳字段
    create_time = Column(DateTime, default=datetime.now, comment='创建时间')
    update_time = Column(DateTime, default=datetime.now, onupdate=datetime.now, comment='更新时间')
