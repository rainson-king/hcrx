from datetime import datetime
from decimal import Decimal
from typing import Any, Optional, Union

from pydantic import BaseModel, Field, ConfigDict
from pydantic.alias_generators import to_camel

from module_admin.annotation.pydantic_annotation import as_query
from module_admin.entity.vo.common_vo import BasePageModel


class EditAppUserModel(BaseModel):
    id: Optional[Union[str, None]] = Field(default=None, description='用户ID信息')
    login_date: Optional[datetime] = Field(default=None, description='最后登录时间')
    user_name: Optional[Union[str, None]] = Field(default=None, description='用户名称')
    avatar: Optional[Union[str, None]] = Field(default=None, description='头像')


class AppUserModel(BaseModel):
    id: Optional[Union[str, None]] = Field(default=None, description='用户主键ID')
    user_name: Optional[str] = Field(default=None, description='用户名称')
    phonenumber: Optional[str] = Field(default=None, description='手机号码')
    open_id: Optional[str] = Field(default=None, description='openid')
    union_id: Optional[str] = Field(default=None, description='union')
    avatar: Optional[str] = Field(default=None, description='头像')
    vip_expire_time: Optional[datetime] = Field(default=None, description='会员到期时间')
    status: Optional[int] = Field(default=None, description='帐号状态')
    vip_user: Optional[int] = Field(default=None, description='是否付费用户')
    report_count: Optional[int] = Field(default=None, description='用户可用融资报告数量')
    business_report_count: Optional[int] = Field(default=None, description='用户可用工商报告数量')
    other_report_count: Optional[int] = Field(default=None, description='用户可用8大报告数量')
    invite_count: Optional[int] = Field(default=None, description='邀请人数')

    user_role: Optional[int] = Field(default=0, description="用户身份 0：普通用户 1：企服师")
    expert_id: Optional[int] = Field(default=0, description="关联专家id, 如果无关联，为0")


class CurrentAppUserModel(AppUserModel):
    session_id: Optional[str] = Field(default=None, description='session_id')

class AppUserReportModel(AppUserModel):
    business_report_count: Optional[int] = Field(default=5, description='工商报告数量')
    other_report_count:  Optional[int] = Field(default=5, description='8大报告数量')


class EditAppUserProfileModel(BaseModel):
    user_name: Optional[Union[str, None]] = Field(default=None, description='用户名称')
    avatar: Optional[Union[str, None]] = Field(default=None, description='头像')


@as_query
class AppUserQueryModel(BasePageModel):
    phonenumber: Optional[str] = Field(default=None, description='手机号码')
    vip_user: Optional[int] = Field(default=None, description='是否是会员')
    source: Optional[int] = Field(default=None, description="用户来源")
    user_type: Optional[int] = Field(default=None, description="用户类型")
    status: Optional[int] = Field(default=None, description='帐号状态')
    user_callback_state: Optional[int] = Field(default=None, description='回访状态')
    begin_time: Optional[str] = Field(default=None, description='开始时间')
    end_time: Optional[str] = Field(default=None, description='结束时间')

@as_query
class AppUserInviteQueryModel(BasePageModel):
    phonenumber: Optional[str] = Field(default=None, description="手机号码")
    begin_time: Optional[str] = Field(default=None, description="开始时间")
    end_time: Optional[str] = Field(default=None, description="结束时间")

class AppUserOrderInfoResModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True)

    order_no: Optional[str] = Field(default=None, description="订单号")
    status: Optional[int] = Field(default=None, description="订单状态")
    total_amount: Optional[Decimal] = Field(default=None, description="总金额")
    payment_amount: Optional[Decimal] = Field(default=None, description="支付金额")
    profit_amount: Optional[Decimal] = Field(default=None, description="分润金额")
    create_time: Optional[str] = Field(default=None, description="创建时间")
    payment_time: Optional[str] = Field(default=None, description="支付时间")
    extend_info: Optional[Any] = Field(default=None, description="扩展信息JSON", exclude=True)
    out_trade_no: Optional[str] = Field(default=None, description="外部订单NO", exclude=True)

class AppUserInviteTotalResModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True)

    invite_count: Optional[int] = Field(default=0, description="访问数")
    user_count: Optional[int] = Field(default=0, description="客户数")
    profit_amount: Optional[str] = Field(default="0", description="总分润金额")

class InviteModel(BaseModel):
    id: Optional[Union[str, None]] = Field(default=None, description='主键ID')
    create_time: Optional[datetime] = Field(default=None, description='激活时间')
    phonenumber: Optional[str] = Field(default=None, description='手机号码')
    avatar: Optional[str] = Field(default=None, description='头像')
    reward_report_count: Optional[int] = Field(default=None, description='用户可用报告数量')
    invite_count: Optional[int] = Field(default=1, description='邀请人数')


class AppUserExtendUpdateModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True)
    remark: Optional[str] = Field(default=None, description='备注')


class AppUserExtendModel(AppUserExtendUpdateModel):
    user_id: Optional[str] = Field(default=None, description='用户ID')



# 企业入驻
class AppUserEnterCheckModel(BaseModel):
    user_id: Optional[str] = Field(default=None, description='用户ID')
    need_reminder: Optional[bool] = Field(default=False, description="是否需要提醒")

class AppUserEnterCompany(BaseModel):
    # roleType: Optional[int] = Field(description="角色类型（1：服务商；2：企业）")
    companyName: Optional[str] = Field(description="公司名称")
    userName: Optional[str] = Field(description="用户姓名")
    duty: Optional[str] = Field(description="职务")
    busineId: Optional[int] = Field(description="行业id")
    plat: Optional[int] = Field(description="首次注册来源1:小程序 2:H5 3:安卓 4:ios 5:鸿蒙")
    wechatAppId: Optional[str] = Field(None, description='APP ID，前端不需要传')


class AppUserEnterPerson(BaseModel):
    groupType: Optional[int] = Field(description="主体类型（1：个人；2：企业）")
    # roleType: Optional[int] = Field(description="角色类型（1：服务商；2：企业）")
    # groupName: Optional[str] = Field(None, description="团队名称")
    companyName: Optional[str] = Field(None, description="公司名称")
    taxNo: Optional[str] = Field(None, description="统一社会信用代码")
    gender: Optional[int] = Field(default=1, description="性别，1男2女")
    busiLicenseStartTime: Optional[str] = Field(None, description="营业执照有效期开始时间")
    busiLicenseEndTime: Optional[str] = Field(None, description="营业执照有效期结束时间	")
    businessLicense: Optional[str] = Field(None, description="营业执照URL")
    idCardNo: Optional[str] = Field(None, description="身份证号")
    name: Optional[str] = Field(None, description="姓名")
    mobile: Optional[str] = Field(None, description="手机号")
    # purePhoneNumber: Optional[str] = Field(None, description="手机号")
    countryCode: Optional[str] = Field(None, description="国家编码")
    portraitPicUrl: Optional[str] = Field(None, description="身份证人像面URL")
    emblemPicUrl: Optional[str] = Field(None, description="身份证国徽面URL")
    idCardStartTime: Optional[str] = Field(None, description="身份证有效期开始时间")
    idCardEndTime: Optional[str] = Field(None, description="身份证有效期结束时间")
    bankAccount: Optional[str] = Field(None, description="银行账号")
    openBank: Optional[str] = Field(None, description="开户行")
    # bankReserveMobile: Optional[str] = Field(None, description="银行预留手机号")
    contactName: Optional[str] = Field(None, description="联系人姓名")
    contactMobile: Optional[str] = Field(None, description="联系人手机号")
    legalPersonMobile: Optional[str] = Field(None, description="法人手机号")
    address: Optional[str] = Field(None, description="联系地址")
    createUserId: Optional[int] = Field(None, description="创建人")
    createTime: Optional[str] = Field(None, description="创建时间")
    materials: Optional[list[str]] = Field(default=[], description="资质材料")
    plat: Optional[int] = Field(default=1, description="首次注册来源1:小程序 2:H5 3:安卓 4:ios 5:鸿蒙")
    systemRegionList: Optional[list] = Field(default=[], description='区域范围')
    systemBusinessId: Optional[int] = Field(None, description='业务id')
    busiLongTerm: Optional[int] = Field(default=2, description="营业执照是否长期有效 1为长期有效，2为短期")
    idLongTerm: Optional[int] = Field(default=2, description="身份证是否长期有效 1为长期有效，2为短期")
    wechatAppId: Optional[str] = Field(None, description='APP ID，前端不需要传')

    duty: Optional[str] = Field(description="职务 必填")
    serviceCount: Optional[int] = Field(description="服务客户数")
    avatar: Optional[str] = Field(description="个人头像")
    serviceLife: Optional[int] = Field(description="工作年限")

class AppUserCallbackResModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True)

    id: Optional[int] = Field(description="主键ID")
    user_id: Optional[str] = Field(description="用户id")
    customer_user_id: Optional[int] = Field(description="客服用户id")
    customer_name: Optional[str] = Field(description="客服昵称")
    callback_mobile: Optional[str] = Field(description="用户手机号")
    callback_remark: Optional[str] = Field(description="备注标签")
    callback_content: Optional[str] = Field(description="回访内容")
    create_time: Optional[Any] = Field(description="创建时间")

class AppUserInfoReqModel(BaseModel):
    mobile: str = Field(..., description="手机号")
    companyCode: str = Field(..., description="公司Code（统一社会信用代码）")
    companyName: str = Field(..., description="公司名称")
    busineId: Optional[int] = Field(description="行业id")
    duty: Optional[str] = Field(description="职务")
    userName: Optional[str] = Field(description="用户姓名")

class AppUserCallbackReqModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True)

    selId: str = Field(..., description="用户id")
    callback_content: str = Field(..., description="回访内容")
    callback_remark: Optional[str] = Field(default=None, description="备注标签")
