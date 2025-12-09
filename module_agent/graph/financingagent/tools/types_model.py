import json
from dataclasses import dataclass
from enum import Enum
from typing import List, Optional, Dict, Any, Callable, Generic, TypeVar

from fastapi.encoders import jsonable_encoder
from pydantic import BaseModel, Field

# 枚举定义
class AgentCardTypeEnum(Enum):
    FINANCING_CARD = "FINANCING_CARD"
    SHORTCUT_CARD = "SHORTCUT_CARD"


class AgentShortcutCardTypeEnum(Enum):
    Financing_Process = "FINANCING_PROCESS"


class AgentFinancingInterruptTypeEnum(Enum):
    RECHARGE = "RECHARGE"
    IS_AUTO_CONTINUE = "IS_AUTO_CONTINUE"
    REPLACE_COMPANY = "REPLACE_COMPANY"
    SELECT_COMPANY = "SELECT_COMPANY"
    SHOW_REPORT = "SHOW_REPORT"
    SHOW_CARD = "SHOW_CARD"


class AgentReportTypeEnum(Enum):
    FINANCING_REPORT = "FINANCING_REPORT"
    FINANCING_BUSINESS_REPORT = "FINANCING_BUSINESS_REPORT"
    FINANCING_OTHER_REPORT = "FINANCING_OTHER_REPORT"


# class AgentToolResponseTypeEnum(Enum):
#     NEED_HUMAN = "NEED_HUMAN"


class CompanyInfoAuthStatusEnum(Enum):
    AUTHED = 1 #已授权
    UNAUTHED = 0 #未授权


class CreateReportTypeEnum(Enum):
    """
    创建报告类型枚举
    """
    Financing = 0  # 融资报告
    Business = 1  # 工商报告
    EnterpriseDueDiligence = 5  # 企业尽调报告
    TaxRisk = 3  # 税务风险报告-税优版
    InvestmentDueDiligence = 4  # 投资尽调报告
    EnterprisePanorama = 2  # 企业全景报告
    SupplierDueDiligence = 6  # 供应商尽调报告
    FinancingServices = 7  # 融资服务报告
    FinancialSubsidies = 8  # 财政补贴报告
    BusinessAdvisor = 9  # 经营参谋报告


# class FinancingReportStatusEnum(Enum):
#     """
#     融资报告状态枚举
#     """
#     UnAuthGenerating_AuthGenerating = 11
#     UnAuthGenerating_AuthSuccess = 12
#     UnAuthGenerating_AuthFailed = 13
#     UnAuthSuccess_AuthGenerating = 21
#     UnAuthSuccess_AuthSuccess = 22
#     UnAuthSuccess_AuthFailed = 23
#     UnAuthFailed_AuthGenerating = 31
#     UnAuthFailed_AuthSuccess = 32
#     UnAuthFailed_AuthFailed = 33

# class BusinessReportStatusEnum(Enum):
#     Generating = "GENERATING"
#     Success = "SUCCESS"


class KnowledgeIncludeEnum(Enum):
    融资 = "融资"
    财税 = '财税',
    法务 = '法务',
    人力 = '人力',
    工商 = '工商',
    营销 = '营销',

@dataclass
class AgentFinancingInterruptAutoContinueCompanyPayload(BaseModel):
    message: str
    referenceMessage: str
    companyName: str

    @classmethod
    def from_json(cls, json_str: str) -> 'AgentFinancingInterruptAutoContinueCompanyPayload':
        """从 JSON 字符串创建 CompanyInfo 实例"""
        data = json.loads(json_str)
        return cls(**data)

    @classmethod
    def from_dict(cls, data: dict) -> 'AgentFinancingInterruptAutoContinueCompanyPayload':
        """从字典创建 CompanyInfo 实例"""
        return cls(**data)

    def to_json(self) -> str:
        return self.model_dump_json(ensure_ascii=False, indent=2)

    def to_dict(self) -> dict:
        return jsonable_encoder(self)


@dataclass
class AgentFinancingInterruptReplaceCompanyPayload(BaseModel):
    referenceMessage: str
    companyName: str

    @classmethod
    def from_json(cls, json_str: str) -> 'AgentFinancingInterruptReplaceCompanyPayload':
        """从 JSON 字符串创建 CompanyInfo 实例"""
        data = json.loads(json_str)
        return cls(**data)

    @classmethod
    def from_dict(cls, data: dict) -> 'AgentFinancingInterruptReplaceCompanyPayload':
        """从字典创建 CompanyInfo 实例"""
        return cls(**data)

    def to_json(self) -> str:
        """将实例转换为 JSON 字符串"""
        return json.dumps(self.__dict__, ensure_ascii=False, indent=2)

    def to_dict(self) -> dict:
        """将实例转换为字典"""
        return self.__dict__

@dataclass
class CompanyInfo2(BaseModel):  # CompanyInfo 与company.py中的CompanyInfo冲突，暂时重命名为CompanyInfo2
    auth_id: Optional[CompanyInfoAuthStatusEnum] = None
    company_name: Optional[str] = None
    uscc: Optional[str] = None
    manage_risk: Optional[Dict[str, Any]] = None
    legal_case: Optional[Dict[str, Any]] = None
    business_basic_info: Optional[Dict[str, Any]] = None
    historical_changes_market_position: Optional[List[Dict[str, Any]]] = None

    @classmethod
    def from_json(cls, json_str: str) -> 'CompanyInfo2':
        """从 JSON 字符串创建 CompanyInfo 实例"""
        data = json.loads(json_str)
        return cls(**data)

    @classmethod
    def from_dict(cls, data: dict) -> 'CompanyInfo2':
        """从字典创建 CompanyInfo 实例"""
        return cls(**data)

    def to_json(self) -> str:
        """将实例转换为 JSON 字符串"""
        return json.dumps(self.__dict__, ensure_ascii=False, indent=2)

    def to_dict(self) -> dict:
        """将实例转换为字典"""
        return self.__dict__


class AIFinancingReport(BaseModel):
    pass


# class GenerateReportPrompt(BaseModel):
#     key: str
#     systemPrompt: str
#     userMessage: str
#     search_web: bool = False
#     outputScheme: Any = None


class ApiResponse(BaseModel):
    success: bool
    data: Optional[Any] = None
    msg: Optional[str] = None


T = TypeVar('T')


class DesiredType(Generic[T]):
    pass


class LetUserChooseCompanyInput(BaseModel):
    tip: str = Field(
        ...,
        description="让用户绑定企业时的提示信息;\n模板格式: 您好，您先绑定一下xxxxxx的企业吧！\n 示例: 您好，您先绑定一下企业吧！"
    )
    isReplaceCompany: bool = Field(
        ...,
        description="用户是否明确指定需要切换(公司/企业), 如果用户还未未绑定企业情况下只能传false"
    )
    replaceCompanyName: Optional[str] = Field(
        None,
        description="企业名称, 可能是简称;未指定则为空"
    )

    # 定义第三方报告输入模型，继承自BaseModel
    # 使用Pydantic的Field为字段添加额外描述信息


class ThirdPartyReportInput(BaseModel):  # 报告名称字段，类型为字符串，必填项
    name: str = Field(..., description="第三方报告名称")

