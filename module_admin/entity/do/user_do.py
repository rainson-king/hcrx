from datetime import datetime
from sqlalchemy import Column, DateTime, Integer, String
from config.database import Base


class SysUser(Base):
    """
    用户信息表
    """

    __tablename__ = 'sys_user'

    user_id = Column(Integer, primary_key=True, autoincrement=True, comment='用户ID')
    dept_id = Column(Integer, default=None, comment='部门ID')
    user_name = Column(String(30), nullable=False, comment='用户账号')
    nick_name = Column(String(30), nullable=False, comment='用户昵称')
    user_type = Column(String(2), default='00', comment='用户类型（00系统用户）')
    email = Column(String(50), default='', comment='用户邮箱')
    phonenumber = Column(String(11), default='', comment='手机号码')
    sex = Column(String(1), default='0', comment='用户性别（0男 1女 2未知）')
    avatar = Column(String(100), default='', comment='头像地址')
    password = Column(String(100), default='', comment='密码')
    status = Column(String(1), default='0', comment='帐号状态（0正常 1停用）')
    del_flag = Column(String(1), default='0', comment='删除标志（0代表存在 2代表删除）')
    login_ip = Column(String(128), default='', comment='最后登录IP')
    login_date = Column(DateTime, comment='最后登录时间')
    create_by = Column(String(64), default='', comment='创建者')
    create_time = Column(DateTime, comment='创建时间', default=datetime.now())
    update_by = Column(String(64), default='', comment='更新者')
    update_time = Column(DateTime, comment='更新时间', default=datetime.now())
    remark = Column(String(500), default=None, comment='备注')
    union_id = Column(String(64), default=None, comment='微信unionid')

    # 250912 新增
    relation_app_user_id = Column(String(64), default=None, comment="关联app用户id")


class SysCustomer(Base):
    __tablename__ = 'sys_customer'

    id = Column(Integer, primary_key=True, autoincrement=True, comment='客服id')
    user_id = Column(Integer, default=0, comment='用户ID')
    customer_service_name = Column(String(64), default='', comment='客服名称')
    company_name = Column(String(100), default='', comment='公司名称')
    service_years = Column(Integer, default=0, comment='服务年限')
    service_customer_count = Column(Integer, default=0, comment='服务客户数量')
    customer_avatar = Column(String(255), default='', comment='客服头像')
    customer_certificate = Column(String(255), default='', comment='客服证照')
    service_area = Column(String(100), default='', comment='服务区域')
    employed_institution = Column(String(100), default='', comment='供职机构')
    customer_type = Column(Integer, default=0, comment='客服类型（0 企服咨询师）')

class SysUserRole(Base):
    """
    用户和角色关联表
    """

    __tablename__ = 'sys_user_role'

    user_id = Column(Integer, primary_key=True, nullable=False, comment='用户ID')
    role_id = Column(Integer, primary_key=True, nullable=False, comment='角色ID')


class SysUserPost(Base):
    """
    用户与岗位关联表
    """

    __tablename__ = 'sys_user_post'

    user_id = Column(Integer, primary_key=True, nullable=False, comment='用户ID')
    post_id = Column(Integer, primary_key=True, nullable=False, comment='岗位ID')
