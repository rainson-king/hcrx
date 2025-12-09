from datetime import datetime
from typing import Any, Optional
from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel

class TycParentInfo(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True)

    app_call_id: Optional[str] = Field(default=None, description='调用ID')
    oid: Optional[int] = Field(default=None, description='接口ID')
    num: Optional[int] = Field(default=None, description='该分类下的接口个数')
    icon: Optional[str] = Field(default=None, description='展示icon')
    parent_id: Optional[int] = Field(default=None, description='接口上级id')
    new_sign: Optional[int] = Field(default=None, description='新接口标识（1：新接口）')
    fprice: Optional[int] = Field(default=None, description='接口费用（单位为分）')
    fname: Optional[str] = Field(default=None, description='接口名称')
    fdesc: Optional[str] = Field(default=None, description='接口描述')
    fmethod: Optional[str] = Field(default=None, description='接口请求方法')
    furl: Optional[str] = Field(default=None, description='接口请求地址')
    pic_url: Optional[str] = Field(default=None, description='接口应用实例图片URL')
    apply_count: Optional[int] = Field(default=None, description='接口申请次数')
    tyc_update_time: Optional[str] = Field(default=None, description='接口更新时间（时间戳）')
    tyc_update_time_d: Optional[datetime] = Field(default=None, description="接口更新时间（日期）")
    last_sync_time: Optional[datetime] = Field(default=None, description="最新同步时间")
    show_id: Optional[str] = Field(default=None, description="数据接口编号")

class TycParentDetailInfo(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True)

    fid: Optional[int] = Field(default=None, description='天眼查接口基本信息的oid')
    request_param: Optional[Any] = Field(default=None, description='接口请求参数')
    return_param: Optional[Any] = Field(default=None, description='接口返回参数')
    return_correct_example: Optional[Any] = Field(default=None, description='接口返回正确例子')
    return_wrong_example: Optional[Any] = Field(default=None, description='接口返回错误例子')
    request_example: Optional[Any] = Field(default=None, description='接口请求例子')
    request_param_json: Optional[Any] = Field(default=None, description='接口请求参数JSON')
    return_param_json: Optional[Any] = Field(default=None, description='接口返回参数JSON')
    return_correct_example_json: Optional[Any] = Field(default=None, description='接口返回正确例子JSON')
    return_wrong_example_json: Optional[Any] = Field(default=None, description='接口返回错误例子JSON')
    request_example_json: Optional[Any] = Field(default=None, description='接口请求例子JSON')

class TycExtendInfo(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True)
    
    oid: Optional[int] = Field(default=None, description='接口对应pdf的ID')
    name: Optional[str] = Field(default=None, description='接口对应pdf的名称')
    oss_url: Optional[str] = Field(default=None, description='接口对应pdf的URL')
    remark: Optional[str] = Field(default=None, description='接口对应pdf的备注')
    fid: Optional[int] = Field(default=None, description='天眼查接口基本信息的oid')

class ThirdInterfaceTycReq(BaseModel):
    oid: Optional[int] = Field(default=None, description='指定接口ID')
    type: str = Field(..., min_length=1, max_length=10, description='同步类型：all：全部同步；id：指定接口同步')

class ThirdInterfaceWfqReq(BaseModel):
    oids: Optional[list[int]] = Field(default=None, description='指定接口ID')
    type: str = Field(..., min_length=1, max_length=10, description='同步类型：all：全部同步；id：指定接口同步')
