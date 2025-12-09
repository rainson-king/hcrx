import enum
from datetime import datetime, timedelta

from sqlalchemy import Column, DateTime, String, JSON, SmallInteger, Enum, Integer, Numeric

from config.database import Base


class AppCompany(Base):
    """
    用户信息表
    """

    __tablename__ = 'app_company'

    id = Column(String(32), primary_key=True, comment='公司UUID')
    company_name = Column(String(64), nullable=False, comment='公司名称', unique=True)
    company_code = Column(String(64), nullable=False, comment='公司统一信用代码', unique=True)

    create_user = Column(String(64), default='', comment='创建者')
    create_time = Column(DateTime, comment='创建时间', default=datetime.now())

    update_user = Column(String(64), default='', comment='更新者')
    update_time = Column(DateTime, comment='更新时间', default=datetime.now())
    info = Column(JSON, comment='扩展字段,公司信息', nullable=True, default=None)


class AppUserCompany(Base):
    """
    用户信息表
    """

    __tablename__ = 'app_user_company'
    id = Column(String(32), primary_key=True, comment='主键ID')
    user_id = Column(String(32), nullable=False, index=True, comment='用户UUID')
    company_id = Column(String(32), nullable=False, comment='公司ID')
    create_time = Column(DateTime, comment='创建时间', default=datetime.now())
    authorized = Column(SmallInteger, comment="是否授权,0未授权,1已授权", default=0)
    authorized_time = Column(DateTime, comment="授权时间", nullable=True)


class AppCompanyDataInformation(Base):
    """
    用户数据信息表
    """
    __tablename__ = 'app_company_detail'

    id = Column(String(32), primary_key=True, comment='主键ID')
    company_id = Column(String(32), nullable=False, comment='公司ID')
    company_name = Column(String(64), nullable=True, index=True, comment='公司名称')
    company_code = Column(String(64), nullable=True, index=True, comment='公司统一信用代码')
    interface_detail = Column(JSON, nullable=True, comment='接口名称,接口的执行时间')
    info = Column(JSON, comment='公司接口数据', nullable=True, default=None)
    report = Column(JSON, comment='报告数据', nullable=True, default=None)
    create_time = Column(DateTime, comment='创建时间', default=datetime.now(), index=True)


class AppReport(Base):
    __tablename__ = 'app_report'
    id = Column(String(32), primary_key=True, comment='主键ID')
    user_id = Column(String(32), nullable=False, comment="用户ID")
    session_id = Column(String(32), nullable=False, index=True, comment="会话ID")

    message_id = Column(String(32), nullable=True, comment="消息ID")
    company_id = Column(String(32), nullable=False, index=True, comment="公司id")
    company_info = Column(JSON, nullable=True, comment="公司信息")
    user_input_info = Column(JSON, nullable=True, comment="用户输入信息")
    extend = Column(JSON, nullable=True, comment="扩展信息")
    report_analysis = Column(JSON, nullable=True, comment="报告分析结果")
    create_time = Column(DateTime, comment='创建时间', default=datetime.now())
    update_time = Column(DateTime, comment='更新时间', default=datetime.now())
    authorized = Column(SmallInteger,
                        comment="是否授权,0 未授权,1 授权中,2 授权成功,3 数据拉取成功, -1:授权失败,-2数据拉取失败超过次数,-3通知node失败超过次数",
                        default=0)
    status = Column(SmallInteger, comment="报告状态,0 未生成,1 生成中,2 已生成报告, -1 生成失败", default=0)
    remark = Column(String(512), nullable=True, comment="备注")
    authorized_time = Column(DateTime, nullable=True, comment="授权完成时间")
    version = Column(Integer, default=0, comment='乐观锁版本号')
    type = Column(SmallInteger, comment="报告类型,0:融资报告,1:工商报告, 2:企业全景报告,3:税务风险报告-税优版,4:投资尽调报告,"
                                        "5:企业尽调报告,6:供应商尽调报告, 7:融资服务报告, 8:财政补贴报告, 9:经营参谋报告",
                  default=0)

    notify_mask = Column(SmallInteger, index=True, comment="状态位掩码", default=0)
    # 状态位定义  用二进制标记
    STATUS_BITS = {
        'AUTH_SUCCESS': 0b1,  # 第1位：授权成功 1
        'DATA_FETCHED': 0b10,  # 第2位：数据生成成功 2
        'DATA_PULLED': 0b1000,  # 第4位：数据拉取成功 8
        'REPORT_GENERATED': 0b100,  # 第3位：微风企的报告生成成功 4
        'REPORT_PULLED': 0b10000,  # 第5位：我们从微风企拉取报告成功 16
        'NOTIFY_NODE': 0b100000,  # 第6位：通知node端成功 32
    }
    update_by = Column(String(32), default='', comment='更新人-后台管理人员')

    cost_report_count=Column(SmallInteger, default=1, comment='生成报告是否扣减次数0否,1是')
    progress_status=Column(SmallInteger, default=1, comment='生成报告进度状态，范围0-100')
    templateid=Column(SmallInteger, default=0, comment='模版ID')

    __mapper_args__ = {
        "version_id_col": version
    }

    def set_notify_mask(self, *args):
        """
        设置状态位掩码
        """
        for bit in args:
            self.notify_mask |= self.STATUS_BITS[bit]

    def remove_notify_mask(self, *args):
        """
        移除状态位掩码
        """
        for bit in args:
            self.notify_mask &= ~self.STATUS_BITS[bit]

    def has_notify_mask(self, mask: str):
        """
        判断状态位掩码是否包含某个状态位
        """
        return self.notify_mask & self.STATUS_BITS[mask] != 0


class AppReportRetry(Base):
    __tablename__ = 'app_report_retry'
    report_id = Column(String(32), primary_key=True, comment='主键ID')
    data_retry_count = Column(Integer, default=0, comment='数据重试次数')
    report_retry_count = Column(Integer, default=0, comment='报告重试次数')
    node_retry_count = Column(Integer, default=0, comment='通知node端重试次数')


class ApiCallInfo(Base):
    __tablename__ = 'api_call_info'
    id = Column(String(32), primary_key=True, comment='主键ID')
    url = Column(String(512), nullable=False, index=True, comment='接口地址')
    company_code = Column(String(64), nullable=True, index=True, comment='公司统一信用代码')
    user_id = Column(String(32), nullable=False, index=True, comment='用户ID')
    info = Column(JSON, nullable=True, comment='接口信息')
    app_call_id = Column(String(32), nullable=False, index=True, comment='调用ID')
    error_detail = Column(JSON, nullable=True, comment='错误信息')
    call_time = Column(DateTime, comment='调用时间', default=datetime.now())


class ApiCostInfo(Base):
    __tablename__ = 'api_cost_info'
    app_call_id = Column(String(32), primary_key=True, comment='主键调用ID')
    url_name = Column(String(64), nullable=False, index=True, comment='接口名称')
    cost = Column(Numeric(10, 2), nullable=False, comment='调用费用')


class ApiInterfaceMoney(Base):
    __tablename__ = 'api_interface_money'
    id = Column(String(32), primary_key=True, comment='主键ID')
    wfq_rpa_money = Column(Numeric(10, 2), nullable=False, comment='微风企rpa钱数')
    wfq_app_money = Column(Numeric(10, 2), nullable=False, comment='微风企小程序钱数')
    wfq_rpa_days_money = Column(Numeric(10, 2), nullable=False, comment='微风企rpa7天-日均消耗钱数')
    wfq_app_days_money = Column(Numeric(10, 2), nullable=False, comment='微风企小程序7天-日均消耗钱数')
    tyc_pt_count = Column(Integer, nullable=False, comment='天眼查普通接口次数')
    tyc_jh_count = Column(Integer, nullable=False, comment='天眼查聚合接口次数')
    tyc_pt_days_cishu = Column(Integer, nullable=False, comment='天眼查普通接口7天日均消耗次数')
    tyc_ju_days_cishu = Column(Integer, nullable=False, comment='天眼查聚合接口7天日均消耗次数')
    created_at = Column(DateTime, default=datetime.now(), comment='创建时间')
    updated_at = Column(DateTime, default=datetime.now(), onupdate=datetime.now(), comment='更新时间')


class AppAuthSuccessReport(Base):
    __tablename__ = 'app_auth_success_report'
    id = Column(String(32), primary_key=True, comment='主键ID')
    user_id = Column(String(32), nullable=False, index=True, comment='用户ID')
    company_id = Column(String(32), nullable=False, index=True, comment='公司ID')
    report_id = Column(String(32), nullable=False, index=True, comment='报告ID')
    tax_no = Column(String(32), nullable=False, index=True, comment='用户ID')
    created_at = Column(DateTime, default=datetime.now(), comment='创建时间')
    expiry_at = Column(DateTime, default=datetime.now() + timedelta(days=15), comment='过期时间')


class AppReportAuthRequest(Base):
    """
    报告授权请求记录表
    """
    __tablename__ = 'app_report_auth_request'
    id = Column(String(32), primary_key=True, comment='主键ID')
    report_id = Column(String(32), nullable=False, index=True, comment='报告ID')
    user_id = Column(String(32), nullable=False, comment='App用户ID')
    auth_user_id = Column(Integer, nullable=False, index=True, comment='授权用户ID,后台管理人员ID')
    status = Column(SmallInteger, default=0, comment='状态:-1:已过期,1:授权中,2:已授权,-2:已拒绝')
    create_time = Column(DateTime, comment='创建时间', default=datetime.now())
    update_time = Column(DateTime, comment='更新时间', default=datetime.now())
