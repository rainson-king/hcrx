from typing import Any, List, Optional
from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel

from module_admin.annotation.pydantic_annotation import as_query
from module_admin.entity.vo.common_vo import BasePageModel

@as_query
class TycInterfaceListReqModel(BasePageModel):
    name: Optional[str] = Field(default=None, description="接口名称")

class TycInterfaceListResModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True)

    show_id: Optional[str] = Field(default=None, description="数据接口编号")
    type: Optional[str] = Field(default=None, description="接口分类")
    fname: Optional[str] = Field(default=None, description="接口名称")
    fdesc: Optional[str] = Field(default=None, description="接口描述")
    keyWord: Optional[str] = Field(default=None, description="接口关键字")
    oid: Optional[int] = Field(default=None, description="天眼查接口id")
    status: Optional[Any] = Field(default=None, description="状态（true：打开；false：关闭）")
    count: Optional[int] = Field(default=None, description="调用次数")
    parent_id: Optional[int] = Field(default=None, description="上级id", exclude=True) # 后端逻辑字段：添加 exclude=True，序列化时自动隐藏
    specialSign: str = Field(default=False, description="特殊标记（true：特殊标签接口；false：普通接口）")

class TycInterfaceInfoResModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True)

    show_id: Optional[str] = Field(default=None, description="数据接口编号")
    oid: Optional[int] = Field(default=None, description="天眼查接口id")
    fname: Optional[str] = Field(default=None, description="接口名称")
    fdesc: Optional[str] = Field(default=None, description="接口描述")
    fmethod: Optional[str] = Field(default=None, description="接口请求方法")
    furl: Optional[str] = Field(default=None, description="接口请求地址")
    fsampleUrl: Optional[str] = Field(default=None, description="接口请求示例")
    request_param_json: Optional[Any] = Field(default=None, description="接口请求参数")
    return_param_json: Optional[Any] = Field(default=None, description="接口返回参数")
    return_correct_example_json: Optional[Any] = Field(default=None, description="接口返回正确例子")
    return_wrong_example_json: Optional[Any] = Field(default=None, description="接口返回错误例子")
    request_example_json: Optional[Any] = Field(default=None, description="接口请求例子")
    pic_url: Optional[str] = Field(default=None, description="接口应用实例图片URL")
    resContentType: Optional[str] = Field(default="JSON", description='返回格式（JSON）')
    token: Optional[str] = Field(default=None, description="token")

class TycInterfaceInfoReqModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True)

    show_id: str = Field(..., description="数据接口编号")
    status: Any = Field(..., description="状态（true：打开；false：关闭）")

class TycReturnFieldResModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True)

    id: Optional[str] = Field(default=None, description="主键ID")
    sample: Optional[str] = Field(default=None, description="字段对应实例")
    name: Optional[str] = Field(default=None, description="字段名称")
    remark: Optional[str] = Field(default=None, description="字段备注")
    notice: Optional[str] = Field(default=None, description="字段描述")
    type: Optional[str] = Field(default=None, description='字段类型（如：string）')
    require: Optional[Any] = Field(default=None, description="是否可编辑（true：可编辑；false：不可编辑）")
    status: Optional[Any] = Field(default=None, description="状态（true：字段停用；false：字段启用）")
    selType: Optional[str] = Field(default=None, description="特殊接口类型")

class TycInterfaceFieldReqModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True)

    show_id: str = Field(..., description="数据接口编号")
    ids: List[str] = Field(default=None, description="主键ID")
    selType: Any = Field(default=None, description="类型")

class TycInterfaceReqModel(BaseModel):
    showId: str = Field(..., description="数据接口编号")
    params: Optional[str] = Field(default=None, description="接口参数")

class StrictBaseModel(BaseModel):
    model_config = ConfigDict(
        str_strip_whitespace=True,
        # extra='forbid',  # 禁止额外字段
        validate_assignment=True
    )
class TycInterfaceToolReqModel(StrictBaseModel):
    # model_config = ConfigDict(alias_generator=to_camel, from_attributes=True)
    templateId: int = Field(..., description="模版ID")
    company_name: str = Field(..., description="公司名称（准确的）")
    company_code: str = Field(..., description="注册号或社会统一信用代码")

class WfqInterfaceListResModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True)

    show_id: Optional[str] = Field(default=None, description="数据接口编号")
    product_name: Optional[str] = Field(default=None, description="接口分类")
    name: Optional[str] = Field(default=None, description="接口名称")
    api_desc: Optional[str] = Field(default=None, description="接口描述")
    keyWord: Optional[str] = Field(default=None, description="接口关键字")
    api_code: Optional[str] = Field(default=None, description="微风企接口id")
    status: Optional[Any] = Field(default=None, description="状态（true：打开；false：关闭）")
    count: Optional[int] = Field(default=None, description="调用次数")
    product_code: Optional[str] = Field(default=None, description="上级id", exclude=True) # 后端逻辑字段：添加 exclude=True，序列化时自动隐藏
    specialSign: str = Field(default=False, description="特殊标记（true：特殊标签接口；false：普通接口）")

@as_query
class WfqInterfaceListReqModel(BasePageModel):
    name: Optional[str] = Field(default="", description="接口名称")

class WfqInterfaceInfoResModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True)

    show_id: Optional[str] = Field(default=None, description="数据接口编号")
    api_code: Optional[str] = Field(default=None, description="微风企接口id")
    name: Optional[str] = Field(default=None, description="接口名称")
    api_desc: Optional[str] = Field(default=None, description="接口描述")
    req_method: Optional[str] = Field(default=None, description="接口请求方法")
    url: Optional[str] = Field(default=None, description="接口请求地址")
    api_version: Optional[str] = Field(default=None, description="接口版本")
    request_param_json: Optional[Any] = Field(default=None, description="接口请求参数")
    return_param_json: Optional[Any] = Field(default=None, description="接口返回参数")
    return_example_json: Optional[Any] = Field(default=None, description="接口返回正确例子")
    status_code: Optional[Any] = Field(default=None, description="接口返回错误例子")
    resContentType: Optional[str] = Field(default="JSON", description='返回格式（JSON）')

class WfqInterfaceInfoReqModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True)

    show_id: str = Field(..., description="数据接口编号")
    status: Any = Field(..., description="状态（true：打开；false：关闭）")

class WfqReturnFieldResModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True)

    id: Optional[str] = Field(default=None, description="主键ID")
    ename: Optional[str] = Field(default=None, description="字段名称")
    name: Optional[str] = Field(default=None, description="字段名称")
    remark: Optional[str] = Field(default=None, description="字段备注")
    description: Optional[str] = Field(default=None, description="字段描述")
    type: Optional[str] = Field(default=None, description='字段类型（如：string）')
    length: Optional[str] = Field(default=None, description='字段长度')
    require: Optional[Any] = Field(default=None, description="是否可编辑（true：可编辑；false：不可编辑）")
    status: Optional[Any] = Field(default=None, description="状态（true：字段停用；false：字段启用）")

class WfqInterfaceFieldReqModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True)

    show_id: str = Field(..., description="数据接口编号")
    ids: List[str] = Field(default=None, description="主键ID")
    specialSign: Any = Field(default=False, description="特殊标记（true：特殊标签接口；false：普通接口）")

class WfqInterfaceReqModel(BaseModel):
    showId: str = Field(..., description="数据接口编号")
    params: Optional[str] = Field(default=None, description="接口参数")
