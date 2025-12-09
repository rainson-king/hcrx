from datetime import datetime
from typing import Any, Optional, Union

from pydantic import BaseModel, Field, ConfigDict
from pydantic.alias_generators import to_camel

from module_admin.annotation.pydantic_annotation import as_query
from module_admin.entity.vo.common_vo import BasePageModel


class IdCardOcrResultModel(BaseModel):
    address: Optional[str] = Field(default="", description="地址")
    birthday: Optional[str] = Field(default="", description="出生日期")
    gender: Optional[str] = Field(default="", description="性别")
    idcard_number: Optional[str] = Field(default="", description="身份证号")
    name: Optional[str] = Field(default="", description="姓名")
    nation: Optional[str] = Field(default="", description="民族")

    start_date: Optional[str] = Field(default="", description="有效期-开始")
    end_date: Optional[str] = Field(default="", description="有效期-结束")
    long_term: Optional[bool] = Field(default=False, description="是否长期有效")
    issuing_authority: Optional[str] = Field(default="", description="签发机关")

class LicenceOcrResultModel(BaseModel):
    code: Optional[str] = Field(default="", description="统一社会信用代码")
    company_name: Optional[str] = Field(default="", description="公司名称")
    corporate_residence: Optional[str] = Field(default="", description="公司地址")
    sign_date: Optional[str] = Field(default="", description="成立日期")
    start_date: Optional[str] = Field(default="", description="营业期限-开始日期")
    end_date: Optional[str] = Field(default="", description="营业期限-结束日期，或长期")
    long_term: Optional[bool] = Field(default=False, description="是否长期有效")
    registered_capital: Optional[str] = Field(default="", description="注册资本")
    type: Optional[str] = Field(default="", description="公司类型")

class LicenceOcrRequestModel(BaseModel):
    licence_url: Optional[str] = Field(description="营业执照url")

class SysDictResModel(BaseModel):
    code: int = Field(description="code")
    value: str = Field(default="", description="value")

# 下拉列表时使用
class ValueLabelResModel(BaseModel):
    value: Any = Field(description="value") # 传值用
    label: str = Field(default="", description="label") # 展示用
