from datetime import datetime

from sqlalchemy import Column, DateTime, String, SmallInteger, Integer

from config.database import Base


class AppUser(Base):
    """
    用户信息表
    """

    __tablename__ = 'app_user'

    id = Column(String(32), primary_key=True, comment='用户UUID')
    user_name = Column(String(64), nullable=False, comment='用户账号')
    phonenumber = Column(String(11), nullable=False, comment='手机号码')
    avatar = Column(String(256), default='', comment='头像地址')
    password = Column(String(100), default='', comment='密码')
    status = Column(SmallInteger, default=1, comment='帐号状态（1正常 0删除）')
    login_date = Column(DateTime, comment='最后登录时间')
    create_time = Column(DateTime, comment='此用户的创建时间', default=datetime.now())
    update_time = Column(DateTime, comment='更新时间', default=datetime.now())
    remark = Column(String(255), default=None, comment='备注')
    vip_expire_time = Column(DateTime, default=datetime.now(), nullable=False, comment='会员到期时间')
    vip_user = Column(SmallInteger, default=0, comment="是否付费用户,0:否,1:是,标识用户是否付过费")
    version = Column(Integer, default=0, comment='乐观锁版本号')

    # 2025年03月05日10:13:15 新加字段
    report_count = Column(Integer, default=0, comment='用户可用融资报告数量')

    # 2025年04月27日14:21:57 新加字段
    business_report_count = Column(Integer, default=0, comment='工商报告数量')

    # 2025年05月7日14:21:57 新加字段
    other_report_count = Column(Integer, default=0, comment='8大报告数量')

    invite_count = Column(Integer, default=0, comment='邀请人数')

    # 251011新增
    # 来源
    source = Column(Integer, default=0, comment="来源 0：自然注册 1：地推")
    # 用户类型
    user_type = Column(Integer, default=0, comment="用户类型 0：普通用户  1：专家")

    # 251027新增
    # 用户回访状态 0：未回访 1：已回访
    user_callback_state = Column(SmallInteger, default=0, comment="用户回访状态 0：未回访 1：已回访")

    __mapper_args__ = {
        "version_id_col": version
    }


class AppUserWechat(Base):
    """
    用户信息表
    """

    __tablename__ = 'app_user_wechat'
    id = Column(String(32), primary_key=True, comment='用户UUID')
    wechat_app_id = Column(String(32), nullable=True, comment='微信appid')
    wechat_open_id = Column(String(32), nullable=False, comment='微信openid', index=True)
    wechat_union_id = Column(String(32), nullable=True, comment='微信unionid')
    create_time = Column(DateTime, comment='创建时间', default=datetime.now())
    update_time = Column(DateTime, comment='更新时间', default=datetime.now())
    user_id = Column(String(32), nullable=True, comment='激活用户ID')


class AppUserExtend(Base):
    """
    用户扩展信息
    """
    __tablename__ = 'app_user_extend'
    user_id  = Column(String(32), primary_key=True, comment='用户ID')
    remark = Column(String(512), nullable=True, comment='标签')

class AppUserInvite(Base):
    __tablename__ = 'app_user_invite'

    id = Column(String(32), primary_key=True, comment='主键ID')

    invite_phonenumber = Column(String(11), nullable=True, comment='推荐人手机号')
    invite_user_id = Column(String(32), nullable=True, comment='推荐人ID')

    user_id = Column(String(32), nullable=False, comment='被推荐人ID')
    phonenumber = Column(String(11), nullable=False, comment='被推荐人手机号')

    reward_report_count = Column(Integer, default=0, comment='奖励报告数量')
    create_time = Column(DateTime, default=datetime.now, comment='创建时间')


class AppUserOrigin(Base):
    """
    用户推荐关系表
    记录用户的推荐关系
    """
    __tablename__ = 'app_user_origin'

    phonenumber = Column(String(11), primary_key=True, comment='手机号,主键')
    origin_user_id= Column(String(32), comment='第一次注册的user_id')

    create_time = Column(DateTime, default=datetime.now, comment='创建时间')
    used_report_count = Column(Integer, default=0, comment='用户已经用的报告数量')
    version = Column(Integer, default=0, comment='乐观锁版本号')

    __mapper_args__ = {
        "version_id_col": version
    }


class AppUserEnter(Base):
    """
    用户入驻信息
    """
    __tablename__ = 'app_user_enter'
    user_id = Column(String(32), primary_key=True, comment='用户ID')
    enter_sign = Column(Integer, default=0, comment='入驻标识，0:未入住/1:企业入驻/2:企服师入驻')
    reminder_time = Column(DateTime, nullable=True, comment='下次提醒填写时间')

class AppUserCallbackLog(Base):
    """
    app用户回访记录表
    """
    __tablename__ = 'app_user_callback_log'
    id = Column(Integer, primary_key=True, comment='主键ID')
    user_id = Column(String(32), comment='用户id')
    customer_user_id = Column(Integer, comment='客服用户id')
    customer_name = Column(String(30), comment='客服昵称')
    callback_mobile = Column(String(11), comment='用户手机号')
    callback_remark = Column(String(200), comment='备注标签')
    callback_content = Column(String(500), comment='回访内容')
    deleted = Column(SmallInteger, default=0, comment='是否删除（0：未删除；1：删除）')
    create_time = Column(DateTime, nullable=True, comment='创建时间')

class AppUserInviteOrderExtend(Base):
    """
    app地推用户订单信息扩展表
    """

    __tablename__ = 'app_user_invite_order_extend'
    id = Column(Integer, primary_key=True, comment='自增id')
    user_id = Column(String(32), comment='用户id')
    order_id = Column(String(64), comment='订单id')
    transaction_no = Column(String(64), comment='第三方流水号')
    invite_order_no = Column(String(30), comment='地推订单no')
    invite_group_id = Column(Integer, comment='地推团队id')
    invite_group_name = Column(String(100), comment='地推团队名称')
    invite_group_member_id = Column(Integer, comment='地推团队成员id')
    invite_group_member_mobile = Column(String(11), comment='地推团队成员手机号')
    deleted = Column(SmallInteger, default=0, comment='是否删除（0：未删除；1：删除）')
    create_time = Column(DateTime, default=datetime.now(), comment='创建时间')
