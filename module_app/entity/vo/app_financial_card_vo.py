from datetime import datetime
from typing import Optional, Union

from pydantic import BaseModel, Field, ConfigDict
from pydantic.alias_generators import to_camel

from module_admin.annotation.pydantic_annotation import as_query
from module_admin.entity.vo.common_vo import BasePageModel


class EditAppFinancialCardModel(BaseModel):
    id: Optional[Union[str, None]] = Field(default=None, description='融资卡片ID')
    company_name: Optional[Union[str, None]] = Field(default=None, description='公司名称')
    phone_number: Optional[Union[str, None]] = Field(default=None, description='联系电话')
    money_need: Optional[Union[str, None]] = Field(default=None, description='所需资金')
    company_debt: Optional[Union[str, None]] = Field(default=None, description='公司负债')
    legal_person_debt: Optional[Union[str, None]] = Field(default=None, description='法人负债')
    money_use: Optional[Union[str, None]] = Field(default=None, description='资金用途')
    company_profit: Optional[Union[str, None]] = Field(default=None, description='公司盈利情况')


class AppFinancialCardModel(BaseModel):
    id: Optional[Union[str, None]] = Field(default=None, description='融资卡片ID')
    user_id: Optional[str] = Field(default=None, description='用户ID')
    company_name: Optional[str] = Field(default=None, description='公司名称')
    phone_number: Optional[str] = Field(default=None, description='联系电话')
    money_need: Optional[str] = Field(default=None, description='所需资金')
    company_debt: Optional[str] = Field(default=None, description='公司负债')
    legal_person_debt: Optional[str] = Field(default=None, description='法人负债')
    money_use: Optional[str] = Field(default=None, description='资金用途')
    company_profit: Optional[str] = Field(default=None, description='公司盈利情况')
    create_time: Optional[datetime] = Field(default=None, description='创建时间')
    update_time: Optional[datetime] = Field(default=None, description='更新时间')
    status: Optional[int] = Field(default=None, description='状态')


@as_query
class AppFinancialCardQueryModel(BasePageModel):
    user_id: Optional[str] = Field(default=None, description='用户ID')
    company_name: Optional[str] = Field(default=None, description='公司名称')
    status: Optional[int] = Field(default=None, description='状态')


class CreateAppFinancialCardModel(BaseModel):
    user_id: str = Field(description='用户ID')
    company_name: str = Field(description='公司名称')
    phone_number: str = Field(description='联系电话')
    money_need: str = Field(description='所需资金')
    company_debt: str = Field(description='公司负债')
    legal_person_debt: str = Field(description='法人负债')
    money_use: str = Field(description='资金用途')
    company_profit: str = Field(description='公司盈利情况')

class GetCardListRequest(BaseModel):
    maxNum: int = Field(default=3, description="最大获取数量，默认3")

class ClickProductReqModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True)

    company_code: str = Field(description="公司Code")
    company_name: str = Field(description="公司名称")
    bank_name: str = Field(description="银行名称")
    product_name: str = Field(description="产品名称")
    max_amount: str = Field(description="产品最高融资金额")
    estimate_amount: str = Field(description="产品预估融资金额")