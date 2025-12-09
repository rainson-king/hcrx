from datetime import datetime
from typing import Optional, Union

from pydantic import BaseModel, Field, ConfigDict
from pydantic.alias_generators import to_camel

from module_admin.annotation.pydantic_annotation import as_query
from module_admin.entity.vo.common_vo import BasePageModel


class AppCompanyModel(BaseModel):
    company_code: Optional[str] = Field(default=None, description='公司统一信用代码')
    company_name: Optional[str] = Field(default=None, description='公司名称')
    id: Optional[Union[str, None]] = Field(default=None, description='公司UUID')
    authorized: Optional[int] = Field(default=0, description='授权状态,0 未授权,1 已授权,2授权过期')
    info: Optional[Union[dict, None]] = Field(default=None, description='扩展字段')


class AppReportModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True)

    id: Optional[Union[str, None]] = Field(default=None, description='报告ID')
    user_id: Optional[Union[str, None]] = Field(default=None, description='用户ID')
    session_id: Optional[str] = Field(default=None, description="会话ID")
    message_id: Optional[str] = Field(default=None, description="消息ID")
    company_id: Optional[str] = Field(default=None, description="公司ID")
    user_input_info: Optional[dict] = Field(default=None, description="用户输入信息")
    extend: Optional[dict] = Field(default=None, description="扩展信息")
    company_info: Optional[dict] = Field(default=None, description="企业信息")
    create_time: Optional[datetime] = Field(default=None, description="创建时间")
    update_time: Optional[datetime] = Field(default=None, description="更新时间")
    authorized: Optional[int] = Field(default=0,
                                      description="授权状态,0 未授权,1 授权中(微风企暂未拉取数据),2 授权成功(从微风企拉取数据),3 数据拉取成功,4 报告生成成功,"
                                                  "-1 授权失败")
    status: Optional[int] = Field(default=0, description="报告状态,0 未生成,1 生成中,2 已生成报告, -1 生成失败")
    authorized_time: Optional[datetime] = Field(default=None, description="授权完成时间")
    update_by: Optional[str] = Field(default=None, description="后台更新人")
    notify_mask: Optional[int] = Field(default=0, description="状态位")
    remark: Optional[str] = Field(default=None, description="备注")
    cost_report_count: Optional[int] = Field(default=1, description="生成报告是否扣减次数0否,1是")
    type: Optional[int] = Field(default=None, description="报告类型,0 融资报告,1 工商报告,2 企业全局报告,3 税务风险报告-税优版,4 投资尽调报告,"
                                                          "5 企业尽调报告,6 供应商尽调报告, 7 融资服务报告, 8 财政补贴报告, 9 经营参谋报告 ")
    progress_status: Optional[int] = Field(default=1, description="生成报告进度状态，范围0-100")


class AppReportAuthResultModel(AppReportModel):
    auth_request_status: Optional[int] = Field(default=0,
                                               description="授权请求状态,-1:已过期,0:未申请,1:授权中,2:已授权,-2:已拒绝")


# 简易返回内容，不包含扩展信息和公司信息
class AppReportAuthResultSimpleModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True)

    id: Optional[Union[str, None]] = Field(default=None, description='报告ID')
    user_id: Optional[Union[str, None]] = Field(default=None, description='用户ID')
    session_id: Optional[str] = Field(default=None, description="会话ID")
    message_id: Optional[str] = Field(default=None, description="消息ID")
    company_id: Optional[str] = Field(default=None, description="公司ID")
    user_input_info: Optional[dict] = Field(default=None, description="用户输入信息")
    create_time: Optional[datetime] = Field(default=None, description="创建时间")
    update_time: Optional[datetime] = Field(default=None, description="更新时间")
    authorized: Optional[int] = Field(default=0,
                                      description="授权状态,0 未授权,1 授权中(微风企暂未拉取数据),2 授权成功(从微风企拉取数据),3 数据拉取成功,4 报告生成成功,"
                                                  "-1 授权失败")
    status: Optional[int] = Field(default=0, description="报告状态,0 未生成,1 生成中,2 已生成报告, -1 生成失败")
    authorized_time: Optional[datetime] = Field(default=None, description="授权完成时间")
    update_by: Optional[str] = Field(default=None, description="后台更新人")
    notify_mask: Optional[int] = Field(default=0, description="状态位")
    remark: Optional[str] = Field(default=None, description="备注")
    cost_report_count: Optional[int] = Field(default=1, description="生成报告是否扣减次数0否,1是")
    type: Optional[int] = Field(default=None, description="报告类型,0 融资报告,1 工商报告,2 企业全局报告,3 税务风险报告-税优版,4 投资尽调报告,"
                                                          "5 企业尽调报告,6 供应商尽调报告, 7 融资服务报告, 8 财政补贴报告, 9 经营参谋报告 ")
    auth_request_status: Optional[int] = Field(default=0,
                                               description="授权请求状态,-1:已过期,0:未申请,1:授权中,2:已授权,-2:已拒绝")

    extend: Optional[dict] = Field(default=None, description="扩展信息")
    company_info: Optional[dict] = Field(default=None, description="企业信息")


class AppReportCountBaseModel(AppReportModel):
    count: Optional[int] = Field(default=5, description="工商报告数量")


class AppReportCreateModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True) # ,populate_by_name=True
    session_id: Optional[str] = Field(default=None, description="会话ID")
    message_id: Optional[str] = Field(default=None, description="消息ID")
    user_input_info: Optional[dict] = Field(default=None, description="用户输入信息")
    extend: Optional[dict] = Field(default=None, description="扩展信息")
    report_analysis: Optional[dict] = Field(default=None, description="报告分析结果")
    company_info: Optional[dict] = Field(default=None, description="企业信息")
    type: Optional[int] = Field(default=None, description="报告类型,0 融资报告,1 工商报告,2 企业尽调报告,3 税务风险报告-税优版,4 投资尽调报告,"
                                                          "5 企业全景报告,6 供应商尽调报告, 7 融资服务报告, 8 财政补贴报告, 9 经营参谋报告 ")
    status: Optional[int] = Field(default=None, description="报告状态,前端定义")
    progress_status: Optional[int] = Field(default=None, description="生成报告进度状态，范围0-100")
    templateid: Optional[int] = Field(default=None, description="模版ID")
    id: Optional[str] = Field(default=None, description="报告ID")


class AppReportNodeUpdateModel(AppReportCreateModel):
    status: Optional[int] = Field(default=None, description="报告状态,0 未生成,1 生成中,2 已生成报告, -1 生成失败")
    remark: Optional[str] = Field(default=None, description="备注")


@as_query
class ApiUrlQueryModel(BasePageModel):
    user_id: Optional[str] = Field(default=None, description='用户ID')
    phone_number: Optional[str] = Field(default=None, description='手机号码')


@as_query
class ApiUrlCountQueryModel(BasePageModel):
    user_id: Optional[str] = Field(default=None, description='用户ID')
    url_name: Optional[str] = Field(default=None, description='接口名称')
    phone_number: Optional[str] = Field(default=None, description='手机号码')


@as_query
class AppReportQueryModel(BasePageModel):
    user_id: Optional[str] = Field(default=None, description='用户ID')
    session_id: Optional[str] = Field(default=None, description='会话ID')
    company_id: Optional[str] = Field(default=None, description='公司ID')
    report_id: Optional[str] = Field(default=None, description='报告ID')
    type: Optional[int] = Field(default=None, description="报告类型,0 融资报告,1 工商报告,2 企业尽调报告,3 税务风险报告-税优版,4 投资尽调报告,"
                                                          "5 企业全景报告,6 供应商尽调报告, 7 融资服务报告, 8 财政补贴报告, 9 经营参谋报告 ")


class AuthRequestResultModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True)
    id: Optional[list[str]] = Field(default=None, description='授权请求ID')
    message_ids: Optional[list[str]] = Field(default=None, description='消息id')
    result: Optional[int] = Field(default=None, description='授权结果,-2:拒绝,-1:过期,2:同意')


@as_query
class AppDocumentCompareQueryModel(BasePageModel):
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True)
    user_id: Optional[str] = Field(default=None, description='用户ID')
    status: Optional[int] = Field(default=None, description='状态: 0:未开始, 1:比对中,2:对比完成')
    id: Optional[str] = Field(default=None, description='对比ID')


class AppDocumentCompareModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True)

    id: Optional[str] = Field(default=None, description='对比ID')
    user_id: Optional[str] = Field(default=None, description='用户ID')
    left_file_id: Optional[str] = Field(default=None, description='左文件ID')
    right_file_id: Optional[str] = Field(default=None, description='右文件ID')
    status: Optional[int] = Field(default=None, description='状态: 0:未开始, 1:比对中,2:对比完成')
    left_content: Optional[str] = Field(default=None, description='左文件内容')
    right_content: Optional[str] = Field(default=None, description='右文件内容')
    compare_result: Optional[dict] = Field(default=None, description='对比结果')
    ai_compare_result: Optional[dict] = Field(default=None, description='AI对比结果')
    create_time: Optional[datetime] = Field(default=None, description='创建时间')
    update_time: Optional[datetime] = Field(default=None, description='更新时间')
    left_file_name: Optional[str] = Field(default=None, description='左文件名称')
    right_file_name: Optional[str] = Field(default=None, description='右文件名称')


class AppReportProcessStatusModel(BaseModel):
    report_id: Optional[str] = Field(default=0, description="报告ID")
    progress_status: Optional[int] = Field(default=0, description="进度状态")
    report_status: Optional[int] = Field(default=0, description="报告状态")
