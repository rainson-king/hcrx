from datetime import datetime
from typing import Any, Optional
from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel

class WfqBaseInfo(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True)

    app_call_id: Optional[str] = Field(default=None, description='调用ID')
    oid: Optional[int] = Field(default=None, description='接口ID')
    product_code: Optional[str] = Field(default=None, description='分类code')
    product_name: Optional[str] = Field(default=None, description='分类名称')
    count: Optional[int] = Field(default=None, description='该分类下的接口个数')
    api_code: Optional[str] = Field(default=None, description='接口code')
    name: Optional[str] = Field(default=None, description='接口名称')
    api_desc: Optional[str] = Field(default=None, description='接口描述')
    api_version: Optional[str] = Field(default=None, description='接口版本')
    url: Optional[str] = Field(default=None, description='接口请求地址')
    req_method: Optional[Any] = Field(default=None, description='接口请求方法')
    last_sync_time: Optional[datetime] = Field(default=None, description="最新同步时间")
    show_id: Optional[str] = Field(default=None, description="数据接口编号")

class WfqDetailInfo(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True)

    api_code: Optional[str] = Field(default=None, description='微风企接口基本信息的api_code')
    request_param: Optional[Any] = Field(default=None, description='接口请求参数')
    return_param: Optional[Any] = Field(default=None, description='接口返回参数')
    return_example: Optional[Any] = Field(default=None, description='接口返回正确例子')
    history_record: Optional[Any] = Field(default=None, description='变更历史')
    status_code: Optional[Any] = Field(default=None, description='状态码JSON')
    request_param_json: Optional[Any] = Field(default=None, description='接口请求参数JSON')
    return_param_json: Optional[Any] = Field(default=None, description='接口返回参数JSON')
    return_example_json: Optional[Any] = Field(default=None, description='接口返回正确例子JSON')
    history_record_json: Optional[Any] = Field(default=None, description='变更历史JSON')
