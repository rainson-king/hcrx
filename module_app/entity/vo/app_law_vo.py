from datetime import datetime
from typing import Optional, Any, List

from pydantic import BaseModel, Field, ConfigDict
from pydantic.alias_generators import to_camel

from module_admin.annotation.pydantic_annotation import as_query
from module_admin.entity.vo.common_vo import BasePageModel


class LawMessageModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True)
    type: Optional[str] = Field(default=None, description='消息类型')
    content: Optional[str] = Field(default=None, description='消息内容')
    payload: Optional[Any] = Field(default=None, description='命令内容')
    command: Optional[str] = Field(default=None, description='命令')


class LawParams(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True)
    deep_search_enable: Optional[bool] = Field(default=None, description='是否开启深度搜索')
    deep_thinking_enable: Optional[bool] = Field(default=None, description='是否开启思考')
    search_enable: Optional[bool] = Field(default=None, description='是否开启联网搜索')


class LawChatModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True)

    message: Optional[LawMessageModel] = Field(default=None, description='用户消息')
    session_id: Optional[str] = Field(default=None, description='会话ID')

    params: Optional[LawParams] = Field(default=None, description='参数')
    agent_id: Optional[str] = Field(default=None, description='agentId')


class AppDocumentUpdateModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True)
    document_version_id: Optional[str] = Field(default=None, description='文档版本ID')
    document_id: Optional[str] = Field(default=None, description='文档ID')
    content: Optional[str] = Field(default=None, description='文档内容')
    name: Optional[str] = Field(default=None,
                                description='文档版本名称,或文档名,如果传递了版本id就是更新版本名,如果只传递了文档id那就更新的是文档名')


class AppDocumentModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True)
    id: Optional[str] = Field(default=None, description='文档ID')
    name: Optional[str] = Field(default=None, description='文档名称')
    user_id: Optional[str] = Field(default=None, description='用户ID')
    document_version_id: Optional[str] = Field(default=None, description='文档版本ID')
    document_version_name: Optional[str] = Field(default=None, description='文档版本名称')
    session_id: Optional[str] = Field(default=None, description='会话ID')
    content: Optional[str] = Field(default=None, description='文档内容')
    version: Optional[str] = Field(default=None, description='文档版本')
    auto_review: Optional[bool] = Field(default=None, description='是否开始文档审核')
    create_time: Optional[str] = Field(default=None, description='创建时间')
    update_time: Optional[str] = Field(default=None, description='更新时间')


class AppDocumentVersionModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True)
    id: Optional[str] = Field(default=None, description='文档版本ID')
    document_id: Optional[str] = Field(default=None, description='文档ID')
    document_version_name: Optional[str] = Field(default=None, description='文档版本名称')
    version: Optional[str] = Field(default=None, description='版本号')
    content: Optional[str] = Field(default=None, description='文档内容')
    user_id: Optional[str] = Field(default=None, description='用户ID')
    session_id: Optional[str] = Field(default=None, description='会话ID')
    create_time: Optional[str] = Field(default=None, description='创建时间')


@as_query
class AppDocumentQueryModel(BasePageModel):
    id: Optional[str] = Field(default=None, description='文档ID')
    name: Optional[str] = Field(default=None, description='文档名称')
    session_id: Optional[str] = Field(default=None, description='会话ID')



@as_query
class AppHistoryDocumentVersionQueryModel(BasePageModel):
    document_id: Optional[str] = Field(default=None, description='文档ID')


class PromptTemplateModel(BaseModel):
    """
    提示词模板模型
    """
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True)
    id: Optional[str] = Field(default=None, description='模板ID')
    agent_id: str = Field(default=None, description='关联AgentID')
    prompt_name: Optional[str] = Field(default=None, description='模板名称')
    prompt_content: Optional[str] = Field(default=None, description='模板内容')
    create_time: Optional[str] = Field(default=None, description='创建时间')
    update_time: Optional[str] = Field(default=None, description='更新时间')


@as_query
class PromptTemplateQueryModel(BasePageModel):
    """
    提示词模板查询模型
    """
    id: Optional[str] = Field(default=None, description='模板ID')
    agent_id: Optional[str] = Field(None, description='关联AgentID')
    prompt_name: Optional[str] = Field(default=None, description='模板名称')
    # prompt_content: Optional[str] = Field(default=None, description='模板分类')


class AddPromptTemplateModel(BaseModel):
    """
    创建提示词模板模型
    """
    prompt_name: Optional[str] = Field(default=None, description='模板名称')
    prompt_content: Optional[Any] = Field(default=None, description='模板内容')


class UpdatePromptTemplateModel(AddPromptTemplateModel):
    """
    更新提示词模板模型
    """
    prompt_id: str = Field(..., description='模板ID')


class DeletePromptTemplateModel(BaseModel):
    """
    删除提示词模板模型
    """
    prompt_id: str = Field(..., description='模板ID')


class AppDocumentRiskModel(BaseModel):
    """文档审核清单模型"""
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True)

    id: Optional[str] = Field(default=None, description='风险点ID')
    type: Optional[str] = Field(default=None, description='文档类型')
    ch_type: Optional[str] = Field(default=None, description='文档类型中文')
    review_content: Optional[dict] = Field(default=None, description='风险点内容(JSON)')
    create_time: Optional[datetime] = Field(default=None, description='创建时间')
    update_time: Optional[datetime] = Field(default=None, description='更新时间')


class AppSysUserRiskModel(AppDocumentRiskModel):
    """系统用户风险点模型"""
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True)
    user_review_content: Optional[dict] = Field(default=None, description='风险点内容(JSON)')


class AddAppDocumentRiskModel(BaseModel):
    """添加文档审核清单模型"""
    document_type: Optional[str] = Field(..., description='文档类型')
    document_ch_type: Optional[str] = Field(..., description='文档类型中文')
    review_content: Optional[dict] = Field(..., description='风险点内容(JSON)')


class UpdateAppDocumentRiskModel(BaseModel):
    """更新文档审核清单模型"""
    review_id: Optional[str] = Field(..., description='风险点ID')
    document_type: Optional[str] = Field(default=None, description='文档类型')
    document_ch_type: Optional[str] = Field(default=None, description='文档类型中文')
    review_content: Optional[dict] = Field(default=None, description='风险点内容(JSON)')


class DeleteAppDocumentRiskModel(BaseModel):
    """删除文档审核清单模型"""
    review_id: Optional[str] = Field(..., description='风险点ID')


@as_query
class AppDocumentRiskQueryModel(BasePageModel):
    """
    文档审核清单模型
    """
    review_id: Optional[str] = Field(default=None, description='风险点ID')
    document_type: Optional[str] = Field(default=None, description='文档类型')
    document_ch_type: Optional[str] = Field(default=None, description='文档类型中文')


class AppDocumentRiskResultModel(BaseModel):
    """文档审核结果模型"""
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True)
    id: Optional[str] = Field(default=None, description='审核记录ID')
    document_id: Optional[str] = Field(default=None, description='文档ID')
    user_id: Optional[str] = Field(default=None, description='用户ID')
    session_id: Optional[str] = Field(default=None, description='会话ID')
    review_result: Optional[dict] = Field(default=None, description='审核结果(JSON)')
    create_time: Optional[datetime] = Field(default=None, description='创建时间')
    update_time: Optional[datetime] = Field(default=None, description='更新时间')


class AddAppDocumentRiskResultModel(BaseModel):
    """添加文档审核结果模型"""
    document_id: Optional[str] = Field(default=None, description='文档ID')
    session_id: Optional[str] = Field(..., description='会话ID')
    review_result: Optional[dict] = Field(..., description='审核结果(JSON)')


class UpdateAppDocumentRiskResultModel(BaseModel):
    """更新文档审核结果模型"""
    review_id: Optional[str] = Field(..., description='审核记录ID')
    review_result: Optional[dict] = Field(..., description='审核结果(JSON)')


class DeleteAppDocumentRiskResultModel(BaseModel):
    """删除文档审核结果模型"""
    review_id: Optional[str] = Field(..., description='审核记录ID')


@as_query
class AppDocumentRiskResultQueryModel(BasePageModel):
    """
    文档审核结果模型
    """
    review_id: Optional[str] = Field(default=None, description='审核记录ID')
    document_id: Optional[str] = Field(default=None, description='文档ID')
    user_id: Optional[str] = Field(default=None, description='用户ID')
    session_id: Optional[str] = Field(default=None, description='会话ID')


# 用户审核规则库 2025年7月9日14:05:47

class AppUserDocumentVerificationRulesModel(BaseModel):
    """用户文档审核规则库模型"""
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True)

    id: Optional[str] = Field(default=None, description='用户风险规则 ID')
    sys_risk_id: Optional[str] = Field(default=None, description='系统风险点ID')
    custom_risk_id: Optional[str] = Field(default=None, description='用户风险点ID')
    user_id: Optional[str] = Field(default=None, description='用户ID')
    rule_name: Optional[str] = Field(default=None, description='规则类型名称')
    select_type: Optional[str] = Field(default=None, description='选择绑定的规则类型')
    rule_type: Optional[str] = Field(default=None, description='类型/system或者user')
    review_content: Optional[dict] = Field(default=None, description='系统的审核清单内容')
    create_time: Optional[datetime] = Field(default=None, description='创建时间')
    update_time: Optional[datetime] = Field(default=None, description='更新时间')


class AppUserDocumentVerificationRulesBaseModel(BaseModel):
    """用户文档审核规则库模型"""
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True)

    id: Optional[str] = Field(default=None, description='用户风险规则 ID')
    user_id: Optional[str] = Field(default=None, description='用户ID')
    rule_name: Optional[str] = Field(default=None, description='规则类型名称')
    select_type: Optional[str] = Field(default=None, description='选择绑定的规则类型')
    rule_type: Optional[str] = Field(default=None, description='类型/system或者user')
    review_content: Optional[dict] = Field(default=None, description='自建审核清单内容/系统的审核清单内容')
    create_time: Optional[datetime] = Field(default=None, description='创建时间')
    update_time: Optional[datetime] = Field(default=None, description='更新时间')


class AddUserAppDocumentVerificationRulesModel(BaseModel):
    """添加用户文档审核规则库模型"""
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True)
    rule_name: str = Field(default=None, description='规则类型名称')
    rule_type: str = Field(default=None, description='类型/system或者user')
    review_content: Optional[dict] = Field(default=None, description='自建审核清单内容/系统的审核清单内容')


class UpdateUserAppDocumentVerificationRulesModel(BaseModel):
    """更新用户文档审核规则库模型"""
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True)
    id: Optional[str] = Field(default=None, description='规则组ID')
    current_risk_name: Optional[str] = Field(default=None, description='规则类型名称')
    migrated_risk_name: Optional[str] = Field(default=None, description='迁移的风险规则类型名')
    review_content: Optional[dict] = Field(default=None, description='自建审核清单内容/系统的审核清单内容')
    risks_id: Optional[List] = Field(default=None, description='迁移的规则风险Id/删除所有规则的就是列表这种')


class DeleteUserAppDocumentVerificationRulesModel(BaseModel):
    """删除用用户文档审核规则库模型"""
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True)
    rule_group_ids: List[str] = Field(None, description='规则库ID')
    rule_id: Optional[str] = Field(default=None, description='迁移的规则ID/删除所有规则的就是列表这种')
    risks_id: List[str] = Field(default=None, description='迁移的规则风险Id/删除所有规则的就是列表这种')


@as_query
class AppDocumentSysUserVerificationRulesQueryByTypeModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True)
    rule_name: Optional[str] = Field(default=None, description='规则类型名')
    risk_name: Optional[str] = Field(default=None, description='风险点名称')


# 用户审核清单 2025年7月9日14:04:47


class AppUserDocumentReviewListModel(BaseModel):
    """用户文档审核清单模型"""
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True)
    id: Optional[str] = Field(default=None, description='审核记录ID')
    kind: Optional[str] = Field(default=None, description='用户风险清单类型')
    name: Optional[str] = Field(default=None, description='审查清单名')
    user_id: Optional[str] = Field(default=None, description='用户ID')
    type_list: List[str] = Field(default=None, description='选择的文档类型json')
    total_risks: Optional[int] = Field(default=None, description='风险数量')
    create_time: Optional[datetime] = Field(default=None, description='创建时间')
    update_time: Optional[datetime] = Field(default=None, description='更新时间')


class AddAppUserDocumentReviewListModel(BaseModel):
    """
    添加用户审核清单模型
    """
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True)
    name: Optional[str] = Field(..., description='审核列表名')
    kind: Optional[str] = Field(default=None, description='审核列表类型')
    type_list: List[str] = Field(..., description='选择的文档类型json')


class UpdateUserAppDocumentReviewListModel(BaseModel):
    """
    更新用户审核清单模型
    """
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True)
    review_id: Optional[str] = Field(..., description='审查ID')
    name: Optional[str] = Field(default=None, description='审核列表名')
    kind: Optional[str] = Field(default=None, description='用户风险清单类型')
    type_list: List[str] = Field(None, description='选择的文档类型json')


class DeleteUserAppDocumentReviewListModel(BaseModel):
    """
    删除用户审核清单模型
    """
    review_ids: List[str] = Field(..., description='审查清单ID')


@as_query
class AppUserDocumentReviewQueryModel(BasePageModel):
    """
    审查清单列表
    """
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True)
    review_id: Optional[str] = Field(default=None, description='审核记录ID')
    name: Optional[str] = Field(default=None, description='用户风险清单名称')
    kind: Optional[str] = Field(default=None, description='用户风险清单类型')


class UpdateFyDocumentReviewRuleModel(BaseModel):
    """
    更新法研审核
    """
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True)
    id: Optional[str] = Field(default=None, description='法研审核记录ID')
    document_id: Optional[str] = Field(default=None, description='文档ID')
    fy_task_id: Optional[str] = Field(default=None, description='法研任务ID')
    user_id: Optional[str] = Field(default=None, description='用户ID')
    fy_risks: Optional[str] = Field(..., description='法研审核结果')
    status: Optional[int] = Field(default=None, description='审核状态')
    progress: Optional[str] = Field(default=None, description='审核进度')
