from typing import Literal
from typing import Optional
from typing import ClassVar

from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel

from module_admin.annotation.pydantic_annotation import as_query
from module_admin.entity.vo.common_vo import BasePageModel

"""
合作商用户
"""


class PartnerUserUpdateModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True)
    nick_name: Optional[str] = Field(default=None, description='人员姓名')
    status: Optional[Literal['0', '1']] = Field(default=None, description='状态')
    avatar: Optional[str] = Field(default=None, description='头像地址')

    employ_year: Optional[str] = Field(default=None, description='从业年限')
    customer_served: Optional[str] = Field(default=None, description='服务过的客户数')
    bank_province: Optional[str] = Field(default=None, description='所属分行')
    bank_city: Optional[str] = Field(default=None, description='所属支行')
    bank_city_address: Optional[str] = Field(default=None, description='支行地址')
    job_title: Optional[str] = Field(default=None, description='职位')


class PartnerUserCreateModel(PartnerUserUpdateModel):
    partner_id: Optional[str] = Field(default=None, description='合作商ID')
    phonenumber: Optional[str] = Field(default=None, description='手机号')


class PartnerUserModel(PartnerUserCreateModel):
    id: Optional[str] = Field(default=None, description='主键ID')
    user_id:  Optional[str] = Field(default=None, description='用户ID')

    dept_name: Optional[str] = Field(default=None, description='服务商名称')


@as_query
class PartnerUserQueryModel(BasePageModel, PartnerUserModel):
    """
    供应商 分页查询模型
    """
    user_ids: Optional[list[str]] = Field(default=None, description='用户ID列表')


"""
合作商
"""

class PartnerUpdateModel(BaseModel):
    """
    只能改状态和类型,不能改名称
    """
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True)
    type: Optional[Literal['BANK','LAW_FIRM','HCRX']] = Field(default=None, description='类型')
    status: Optional[Literal['0', '1']] = Field(default=None, description='状态')
    main_img: Optional[str] = Field(default=None, description="主图")


class PartnerCreateModel(PartnerUpdateModel):
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True)
    dept_name: Optional[str] = Field(default=None, description='服务商名称')
    bank_name: Optional[str] = Field(default=None, description='银行机构')


class PartnerModel(PartnerCreateModel):
    id: Optional[str] = Field(default=None, description='主键ID')
    dept_id: Optional[int] = Field(default=None, description='部门ID')


class PartnerCountModel(PartnerCreateModel):
    id: Optional[str] = Field(default=None, description='主键ID')
    dept_id: Optional[int] = Field(default=None, description='部门ID')
    create_time: Optional[str] = Field(default=None, description='创建时间')
    all_count: Optional[int] = Field(default=None, description='总用户数')
    active_count: Optional[int] = Field(default=None, description='激活用户数')


class PartnerTagModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True)
    name: Optional[str] = Field(default=None, description='标签名称')
    color: Optional[str] = Field(default=None, description='标签颜色')


@as_query
class PartnerQueryModel(BasePageModel, PartnerCreateModel):
    """
    菜单管理不分页查询模型
    """
    id: Optional[str] = Field(default=None, description='主键ID')

"""
合作商产品
"""


class PartnerProductBaseModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True)

    name: Optional[str] = Field(default=None, description='产品名称')
    desc: Optional[str] = Field(default=None, description="产品介绍")
    max_amount: Optional[str] = Field(default=None, description='最高额度')
    interest_rate: Optional[str] = Field(default=None, description='利率')
    status: Optional[Literal['0', '1']] = Field(default=None, description='状态')


class PartnerProductUpdateModel(PartnerProductBaseModel):
    tags: Optional[list[PartnerTagModel]] = Field(default=None, description="标签")


class PartnerProductCreateModel(PartnerProductUpdateModel):
    partner_id: Optional[str] = Field(default=None, description='合作商ID')


class PartnerProductModel(PartnerProductCreateModel):
    id: Optional[str] = Field(default=None, description='主键ID')
    dept_name: Optional[str] = Field(default=None, description='服务商名称')

@as_query
class PartnerProductQueryModel(BasePageModel, PartnerProductBaseModel):
    """
    服务商产品分页查询模型
    """
    id: Optional[str] = Field(default=None, description='主键ID')
    partner_id: Optional[str] = Field(default=None, description='合作商ID')

    keyword: Optional[str] = Field(default=None, description='关键字')
    partner_ids: Optional[list[str]] = Field(default=None, description='合作商ID列表')


"""
合作商列表接口
"""

class PartnerNodeModel(PartnerModel):
    product_info: Optional[list[PartnerProductModel]] = Field(default=None, description='产品信息')
    users: Optional[list[PartnerUserModel]] = Field(default=None, description="用户信息")


"""入驻审核创建合作商和人员"""
class EnterCreateModel(BaseModel):
    companyName: Optional[str] = Field(default="", description='服务商名称')
    groupType: Optional[int] = Field(description="主体类型（1：个人；2：企业）")
    systemBusinessName: Optional[str] = Field(description="服务范围名称")

    name: Optional[str] = Field(description='人员姓名')
    mobile: Optional[str] = Field(description='手机号')

    relation_user_id: Optional[str] = Field(description="关联id")

    duty: Optional[str] = Field(description="职务 必填")
    serviceCount: Optional[int] = Field(description="服务客户数")
    avatar: Optional[str] = Field(description="个人头像")
    serviceLife: Optional[int] = Field(description="工作年限")
