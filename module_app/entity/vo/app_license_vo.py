from datetime import datetime
from typing import Optional, Union

from pydantic import BaseModel, Field, ConfigDict
from pydantic.alias_generators import to_camel
from pydantic_validation_decorator import NotBlank

from module_admin.annotation.pydantic_annotation import as_query
from module_admin.entity.vo.common_vo import BasePageModel


class AppLicenseCreateModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True)

    phonenumber: Optional[str] = Field(default=None, description='手机号码')
    duration_day: Optional[int] = Field(default=0, description='天数')
    duration_month: Optional[int] = Field(default=0, description='月数')
    duration_year: Optional[int] = Field(default=0, description='年数')


class AppLicenseExchangeModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True)

    phonenumber: Optional[str] = Field(default=None, description='手机号码')
    id: Optional[str] = Field(default=None, description='授权码主键ID')


class AppLicenseModel(AppLicenseCreateModel):
    id: Optional[Union[str, None]] = Field(default=None, description='授权码主键ID')
    user_id: Optional[Union[str, None]] = Field(default=None, description='用户ID')
    status: Optional[int] = Field(default=0, description='状态:0-未激活,1-已激活,2-已过期')
    active_time: Optional[datetime] = Field(default=None, description='激活时间')
    license_code: Optional[str] = Field(default=None, description='授权码')


@as_query
class AppLicenseQueryModel(BasePageModel):
    user_id: Optional[Union[str, None]] = Field(default=None, description='用户ID')
    phonenumber: Optional[str] = Field(default=None, description='手机号码')
    status: Optional[int] = Field(default=None, description='状态:0-未激活,1-已激活,2-已过期')
    is_delete: Optional[int] = Field(default=None, description='是否删除')
    license_code: Optional[str] = Field(default=None, description='授权码')


class AppLicenseActiveQueryModel(BasePageModel):
    license_id:Optional[str] = Field(default=None, description='授权码主键ID')
    user_id:Optional[str] = Field(default=None, description='用户主键ID')
    not_license_id:Optional[str] = Field(default=None, description='非此授权码主键ID')