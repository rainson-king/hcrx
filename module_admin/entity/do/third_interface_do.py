from datetime import datetime
from sqlalchemy import JSON, Column, DateTime, Integer, SmallInteger, String, Text
from config.database import Base


class ThirdTycInterfaceBaseInfo(Base):
    """
    天眼查接口基本信息表
    """

    __tablename__ = 'third_tyc_interface_base_info'

    id = Column(Integer, primary_key=True, autoincrement=True, comment='主键自增ID')
    show_id = Column(String(32), comment='数据接口编号', default='')
    app_call_id = Column(String(32), comment='调用ID', default='')
    oid = Column(Integer, comment='接口ID')
    num = Column(Integer, comment='该分类下的接口个数')
    icon = Column(String(20), comment='展示icon', default='')
    parent_id = Column(Integer, comment='接口上级id')
    new_sign = Column(Integer, comment='新接口标识（1：新接口）')
    fprice = Column(Integer, comment='接口费用（单位为分）')
    fname = Column(String(50), comment='接口名称', default='')
    fdesc = Column(String(500), comment='接口描述', default='')
    fmethod = Column(String(10), comment='接口请求方法', default='')
    furl = Column(String(100), comment='接口请求地址', default='')
    pic_url = Column(String(200), comment='接口应用实例图片URL', default='')
    apply_count = Column(Integer, comment='接口申请次数')
    tyc_update_time = Column(String(20), comment='接口更新时间（时间戳）')
    tyc_update_time_d = Column(DateTime, comment='接口更新时间（日期）')
    last_sync_time = Column(DateTime, comment='最新同步时间')
    deleted = Column(SmallInteger, comment="是否删除（0：未删除；1：删除）", default=0)
    create_by = Column(String(64), comment='创建者', default='')
    create_time = Column(DateTime, comment='创建时间', default=datetime.now())
    update_by = Column(String(64), comment='更新者', default='')
    update_time = Column(DateTime, comment='更新时间', default=datetime.now(), onupdate=datetime.now())
    status = Column(Integer, comment="状态（0：启用；1：停用）", default=0)

class ThirdTycInterfaceDetailInfo(Base):
    """
    天眼查接口详细信息表
    """

    __tablename__ = 'third_tyc_interface_detail_info'

    id = Column(Integer, primary_key=True, autoincrement=True, comment='主键自增ID')
    fid = Column(Integer, comment='天眼查接口基本信息的oid')
    request_param = Column(Text, comment='接口请求参数')
    return_param = Column(Text, comment='接口返回参数')
    return_correct_example = Column(Text, comment='接口返回正确例子')
    return_wrong_example = Column(Text, comment='接口返回错误例子')
    request_example = Column(Text, comment='接口请求例子')
    request_param_json = Column(JSON, comment='接口请求参数JSON')
    return_param_json = Column(JSON, comment='接口返回参数JSON')
    return_correct_example_json = Column(JSON, comment='接口返回正确例子JSON')
    return_wrong_example_json = Column(JSON, comment='接口返回错误例子JSON')
    request_example_json = Column(JSON, comment='接口请求例子JSON')

class ThirdTycInterfaceExtendInfo(Base):
    """
    天眼查接口扩展信息表
    """

    __tablename__ = 'third_tyc_interface_extend_info'

    id = Column(Integer, primary_key=True, autoincrement=True, comment='主键自增ID')
    oid = Column(Integer, comment='接口对应pdf的ID')
    name = Column(String(50), comment='接口对应pdf的名称', default='')
    oss_url = Column(String(200), comment='接口对应pdf的URL', default='')
    remark = Column(String(200), comment='接口对应pdf的备注', default='')
    fid = Column(Integer, comment='天眼查接口基本信息的oid')

class ThirdWfqInterfaceBaseInfo(Base):
    """
    微风企接口基本信息表
    """

    __tablename__ = 'third_wfq_interface_base_info'

    id = Column(Integer, primary_key=True, autoincrement=True, comment='主键自增ID')
    show_id = Column(String(32), comment='数据接口编号', default='')
    app_call_id = Column(String(32), comment='调用ID', default='')
    oid = Column(Integer, comment='接口ID')
    product_code = Column(String(50), comment='分类code', default='')
    product_name = Column(String(100), comment='分类名称', default='')
    count = Column(Integer, comment='该分类下的接口个数')
    api_code = Column(String(50), comment='接口code', default='')
    name = Column(String(200), comment='接口名称', default='')
    api_desc = Column(String(200), comment='接口描述', default='')
    api_version = Column(String(50), comment='接口版本', default='')
    url = Column(String(100), comment='接口请求地址', default='')
    req_method = Column(String(10), comment='接口请求方法', default='')
    last_sync_time = Column(DateTime, comment='最新同步时间')
    deleted = Column(SmallInteger, comment="是否删除（0：未删除；1：删除）", default=0)
    create_by = Column(String(64), comment='创建者', default='')
    create_time = Column(DateTime, comment='创建时间', default=datetime.now())
    update_by = Column(String(64), comment='更新者', default='')
    update_time = Column(DateTime, comment='更新时间', default=datetime.now(), onupdate=datetime.now())
    status = Column(Integer, comment="状态（0：启用；1：停用）", default=0)

class ThirdWfqInterfaceDetailInfo(Base):
    """
    微风企接口详细信息表
    """

    __tablename__ = 'third_wfq_interface_detail_info'

    id = Column(Integer, primary_key=True, autoincrement=True, comment='主键自增ID')
    api_code = Column(String(50), comment="微风企接口基本信息的api_code")
    request_param = Column(Text, comment='接口请求参数')
    return_param = Column(Text, comment='接口返回参数')
    return_example = Column(Text, comment='接口返回正确例子')
    history_record = Column(Text, comment='变更历史')
    status_code = Column(JSON, comment='状态码JSON')
    request_param_json = Column(JSON, comment='接口请求参数JSON')
    return_param_json = Column(JSON, comment='接口返回参数JSON')
    return_example_json = Column(JSON, comment='接口返回正确例子JSON')
    history_record_json = Column(JSON, comment='变更历史JSON')

class ThirdLabelInfo(Base):
    """
    三方接口标签信息表
    """

    __tablename__ = "third_label_info"

    id = Column(Integer, primary_key=True, autoincrement=True, comment="主键自增ID")
    name = Column(String(32), comment="标签名称", default="")
    type = Column(Integer, comment="类型（1：标签；2：关键字）")
    deleted = Column(SmallInteger, comment="是否删除（0：未删除；1：删除）", default=0)
    create_by = Column(String(64), comment="创建者", default="")
    create_time = Column(DateTime, comment="创建时间", default=datetime.now())
    
class ThirdTycLabelInfo(Base):
    """
    天眼查接口标签信息表
    """

    __tablename__ = "third_tyc_label_info"

    id = Column(Integer, primary_key=True, autoincrement=True, comment="主键自增ID")
    oid = Column(Integer, comment="接口ID")
    label_id = Column(Integer, comment="标签id")
    type = Column(Integer, comment="类型（1：标签；2：关键字）")
    deleted = Column(SmallInteger, comment="是否删除（0：未删除；1：删除）", default=0)
    create_by = Column(String(64), comment="创建者", default="")
    create_time = Column(DateTime, comment="创建时间", default=datetime.now())
    update_by = Column(String(64), comment="更新者", default="")
    update_time = Column(DateTime, comment="更新时间", default=datetime.now(), onupdate=datetime.now())
   
class ThirdWfqLabelInfo(Base):
    """
    微风企接口标签信息表
    """

    __tablename__ = "third_wfq_label_info"

    id = Column(Integer, primary_key=True, autoincrement=True, comment="主键自增ID")
    api_code = Column(String(50), comment="接口code", default="")
    label_id = Column(Integer, comment="标签id")
    type = Column(Integer, comment="类型（1：标签；2：关键字）")
    deleted = Column(SmallInteger, comment="是否删除（0：未删除；1：删除）", default=0)
    create_by = Column(String(64), comment="创建者", default="")
    create_time = Column(DateTime, comment="创建时间", default=datetime.now())
    update_by = Column(String(64), comment="更新者", default="")
    update_time = Column(DateTime, comment="更新时间", default=datetime.now(), onupdate=datetime.now())

class ThirdTycReturnFieldInfo(Base):
    """
    天眼查接口返回字段信息表
    """

    __tablename__ = "third_tyc_return_field_info"

    id = Column(String(32), primary_key=True, comment="主键ID")
    oid = Column(Integer, comment="接口ID")
    parent_id = Column(String(32), comment="父级id")
    sample = Column(Text, comment="字段对应实例", default="")
    name = Column(String(100), comment="字段名称", default="")
    remark = Column(Text, comment="字段备注", default="")
    notice = Column(String(100), comment="字段描述", default="")
    type = Column(String(100), comment="字段类型（如：string）", default="")
    extend_info = Column(String(100), comment="扩展字段", default="")
    full_key = Column(String(500), comment="字段的完整路径", default="")
    require = Column(SmallInteger, comment="是否可编辑（1：可编辑；0：不可编辑）", default=1)
    status = Column(Integer, comment="状态（0：启用；1：停用）", default=0)
    deleted = Column(SmallInteger, comment="是否删除（0：未删除；1：删除）", default=0)
    create_by = Column(String(64), comment="创建者", default="")
    create_time = Column(DateTime, comment="创建时间", default=datetime.now())
    update_by = Column(String(64), comment="更新者", default="")
    update_time = Column(DateTime, comment="更新时间", default=datetime.now(), onupdate=datetime.now())

class ThirdWfqReturnFieldInfo(Base):
    """
    微风企接口返回字段信息表
    """

    __tablename__ = "third_wfq_return_field_info"

    id = Column(String(32), primary_key=True, comment="主键ID")
    api_code = Column(String(50), comment="接口ID")
    parent_id = Column(String(32), comment="父级id")
    ename = Column(String(100), comment="字段code", default="")
    name = Column(String(100), comment="字段名称", default="")
    description = Column(String(500), comment="字段描述", default="")
    remark = Column(String(500), comment="字段备注", default="")
    type = Column(String(50), comment="字段类型（如：String）", default="")
    length = Column(String(10), comment="字段长度", default="")
    must = Column(SmallInteger, comment="字段是否必须（0：不必须；1：必须）", default=0)
    eg_value = Column(String(100), comment="字段示例", default="")
    def_value = Column(String(100), comment="字段默认值", default="")
    parent_keys = Column(String(500), comment="父级字段（json字符串）", default="")
    is_root = Column(SmallInteger, comment="是否是根字段（0：不是；1：是）", default=0)
    extend_info = Column(String(100), comment="扩展字段", default="")
    require = Column(SmallInteger, comment="是否可编辑（1：可编辑；0：不可编辑）", default=1)
    status = Column(Integer, comment="状态（0：启用；1：停用）", default=0)
    deleted = Column(SmallInteger, comment="是否删除（0：未删除；1：删除）", default=0)
    create_by = Column(String(64), comment="创建者", default="")
    create_time = Column(DateTime, comment="创建时间", default=datetime.now())
    update_by = Column(String(64), comment="更新者", default="")
    update_time = Column(DateTime, comment="更新时间", default=datetime.now(), onupdate=datetime.now())
