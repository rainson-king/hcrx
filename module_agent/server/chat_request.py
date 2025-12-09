from datetime import datetime
from typing import List, Optional, Union, Literal

from pydantic import BaseModel, Field, ConfigDict
from pydantic.alias_generators import to_camel

from module_admin.annotation.pydantic_annotation import as_query
from module_admin.entity.vo.common_vo import BasePageModel
from module_agent.rag.retriever import Resource
from module_app.entity.vo.app_law_vo import LawMessageModel


class ContentItem(BaseModel):
    type: str = Field(..., description="The type of content (text, image, etc.)")
    text: Optional[str] = Field(None, description="The text content if type is 'text'")
    image_url: Optional[str] = Field(
        None, description="The image URL if type is 'image'"
    )


class ChatMessage(BaseModel):
    role: str = Field(
        ..., description="The role of the message sender (user or assistant)"
    )
    content: Union[str, List[ContentItem]] = Field(
        ...,
        description="The content of the message, either a string or a list of content items",
    )


class ChatRequest(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel)
    message: Optional[LawMessageModel] = Field(..., description="消息内容")
    resources: Optional[List[Resource]] = Field(
        [], description="Resources to be used for the research"
    )
    session_id: Optional[str] = Field(None, description="会话ID")
    max_plan_iterations: Optional[int] = Field(
        1, description="The maximum number of plan iterations"
    )
    max_step_num: Optional[int] = Field(
        None, description="The maximum number of steps in a plan"
    )
    max_search_results: Optional[int] = Field(
        4, description="最大查询结果"
    )
    auto_accepted_plan: Optional[bool] = Field(
        False, description="自动接受计划"
    )
    mcp_settings: Optional[dict] = Field(
        None, description="MCP settings for the chat request"
    )
    enable_background_investigation: Optional[bool] = Field(
        False, description="Whether to get background investigation before plan"
    )
    deep_research: Optional[bool] = Field(
        False, description="是否进行深度搜索"
    )
    deep_search: Optional[bool] = Field(
        False, description="是否进行深度思考,thinking"
    )
    network_query: Optional[bool] = Field(
        True, description="网络搜索"
    )


class GenerateProseRequest(BaseModel):
    prompt: str = Field(..., description="The content of the prose")
    option: str = Field(..., description="The option of the prose writer")
    command: Optional[str] = Field(
        "", description="The user custom command of the prose writer"
    )


class ReviewCreateModel(BaseModel):
    file_id: Optional[str] = Field(None, description="要审查的文件ID,通过common/upload获得")
    session_id: Optional[str] = Field(None, description="会话ID")
    document_version_id: Optional[str] = Field(None, description="文档版本ID")
    job_id: Optional[str] = Field(None, description="任务ID,可为空")

class RiskProcessResult(BaseModel):
    id:int = Field(None, description="风险点ID")
    contract_risk:Optional[str]=Field(None, description="风险点")
    status:Optional[Literal["approved","rejected","pending"]]=Field(None, description="处理结果")

class ReviewUpdateModel(BaseModel):
    id: Optional[str] = Field(..., description="要更新的ID")
    content: Optional[str] = Field(None, description="文档内容")
    risk_result: Optional[list[RiskProcessResult]] = Field(None, description="操作的AI识别的文档风险ID列表")

class ClassifyContractModel(BaseModel):
    content: str = Field(..., description="合同内容")


class DocumentRiskListMacthModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True)
    content: Optional[str]= Field(None, description="识别的条款文本")
    risk_list_id: Optional[List] = Field(None, description="选择风险清单列表id")

class ContractRisk(BaseModel):
    """
    合同审查结果模型，包含风险分析及修改建议
    """
    contract_risk: Optional[str] = Field(
        ..., description="识别的合同风险等级及类型说明", examples=["违约责任条款未明确赔偿上限"])
    original_text: Optional[str] = Field(
        ..., description="合同中存在风险的原始条款文本", examples=["甲方违约时应赔偿乙方一切损失"])
    suggested_text: Optional[str] = Field(
        ..., description="针对风险条款的修改建议文本",
        examples=["甲方违约时应赔偿乙方直接经济损失，最高不超过合同总额的30%"])
    risk_level: Optional[str] = Field("低", description="风险等级：高/中/低", examples=["中"])

class ContractRiskSaveModel(BaseModel):
    status: Optional[str] = Field("待处理", description="风险处理状态：待处理/已处理/不处理")
    selected: Optional[bool] = Field(True, description="是否审查")

class RiskAbleModel(ContractRiskSaveModel):
    id: Optional[int] = Field(None, description="risk的排序ID")
    risk_name: Optional[str] = Field(None, description="风险名称")
    risk_level: Optional[str] = Field(None, description="风险等级")
    risk_description: Optional[List[str]] = Field(None, description="风险描述")
    related_knowledge: Optional[List[str]] = Field(None, description="关联知识点")
    risks: Optional[List[ContractRisk]] = Field(None, description="风险点")



class DifferentModel(BaseModel):
    """
    合同对比模型
    """
    item: Optional[str] = Field(..., description="对比项",examples=["条款细节","格式文字","文件内容","文件属性","结构差异","语义"])
    left_content: Optional[str] = Field(..., description="合同1内容")
    right_content: Optional[str] = Field(..., description="合同2内容")
    summary: Optional[str] = Field(..., description="差异说明")
class DifferentResponse(BaseModel):
    summary: Optional[str]=Field(..., description="差异总结")
    differences: Optional[List[DifferentModel]]=Field(..., description="差异明细")

class ReviewStartModel(BaseModel):
    id: Optional[str] = Field(..., description="要处理的审查ID")
    selected_risk_ids: Optional[List[int]] = Field([], description="用户选择的风险清单")

class ReviewGenerateModel(BaseModel):
    id: Optional[str] = Field(..., description="要处理的审查ID")
    type: Optional[Literal[
        "labor_contract", "independent_contractor_agreement", "employee_confidentiality_agreement", "mutual_termination_agreement", "divorce_settlement_agreement", "franchise_agreement", "private_loan_contract", "celebrity_endorsement_contract", "advertising_placement_contract", "share_endorsement_contract", "financial_leasing_purchase_contract", "shareholders_agreement", "nominee_shareholding_agreement", "limited_partnership_agreement", "contract_for_work_with_physical_deliverables", "software_contract", "IP_production_contract", "training_service_bond_agreement", "endorsement_contract", "software_development_contract","sales_contract",
        "loan_agreement",
        "lease_agreement",
        "contract_for_work",
        "construction_contract",
        "transportation_contract",
        "bailment_agreement",
        "warehousing_contract",
        "commission_agency_agreement",
        "intermediary_agreement",
        "property_management_agreement",
        "factoring_agreement",
        "partnership_agreement",
        "building_materials_lease_agreement",
        "labor_contract",
        "consulting_services_agreement",
        "construction_design_contract",
        "construction_supervision_contract",
        "technology_development_contract",
        "building_materials_sales_contract",
        "shareholder_capital_contribution_agreement",
        "share_transfer_agreement",
        "general_capital_contribution_agreement",
        "share_entrustment_agreement",
        "guarantee_contract",
        "pledge_agreement",
        "mortgage_contract",
        "advertising_contract"]] = Field(
        None, description="合同类型,非必填,如果没填会用大模型归类合同类型")
    review_degree: Optional[Literal["强势", "弱势", "均势"]] = Field(
        "均势", description="审查程度,非必填,如果没填会用大模型判断合同态度")
    review_stance: Optional[Literal["甲方", "乙方", "中立"]] = Field(
        "中立", description="审查立场,非必填,如果没填会用大模型判断合同风险等级")
    review_id_list: Optional[List[str]] = Field(
        default=None, description="审查清单内容列表")


class AppDocumentReviewModel(BaseModel):
    id: Optional[str] = Field(None, description="文档审核ID")
    type: Optional[Literal[
        "labor_contract", "independent_contractor_agreement", "employee_confidentiality_agreement", "mutual_termination_agreement", "divorce_settlement_agreement", "franchise_agreement", "private_loan_contract", "celebrity_endorsement_contract", "advertising_placement_contract", "share_endorsement_contract", "financial_leasing_purchase_contract", "shareholders_agreement", "nominee_shareholding_agreement", "limited_partnership_agreement", "contract_for_work_with_physical_deliverables", "software_contract", "IP_production_contract", "training_service_bond_agreement", "endorsement_contract", "software_development_contract", "sales_contract",
        "loan_agreement",
        "lease_agreement",
        "contract_for_work",
        "construction_contract",
        "transportation_contract",
        "bailment_agreement",
        "warehousing_contract",
        "commission_agency_agreement",
        "intermediary_agreement",
        "property_management_agreement",
        "factoring_agreement",
        "partnership_agreement",
        "building_materials_lease_agreement",
        "labor_contract",
        "consulting_services_agreement",
        "construction_design_contract",
        "construction_supervision_contract",
        "technology_development_contract",
        "building_materials_sales_contract",
        "shareholder_capital_contribution_agreement",
        "share_transfer_agreement",
        "general_capital_contribution_agreement",
        "share_entrustment_agreement",
        "guarantee_contract",
        "pledge_agreement",
        "mortgage_contract",
        "advertising_contract"]] = Field(None, description="合同类型,非必填,如果没填会用大模型归类合同类型")
    name: Optional[str] = Field(default=None, description='文档名称')
    risks: Optional[list[dict]] = Field(default=None, description='审核清单内容(JSON)')
    user_risks: Optional[list[dict]] = Field(default=None, description='用户提供的审核清单内容(JSON)')
    file_id: Optional[str] = Field(default=None, description='文档ID')
    document_version_id: Optional[str] = Field(default=None, description='文档版本ID')
    user_id: Optional[str] = Field(default=None, description='用户ID')
    session_id: Optional[str] = Field(default=None, description='会话ID')
    content: Optional[str] = Field(default=None, description='文档内容')
    create_time: Optional[datetime] = Field(default=datetime.now(), description='创建时间')
    update_time: Optional[datetime] = Field(default=datetime.now(), description='更新时间')


@as_query
class ReviewQueryModel(BasePageModel):
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True)
    session_id: Optional[str] = Field(default=None, description='会话ID')
