import json
from typing import Dict, Any
from dataclasses import dataclass
from enum import Enum


# 枚举定义
class GenerateAgentReportTypeEnum(str, Enum):
    # 融资可行性分析报告 授权的数据
    FinancingAuth = "financing_auth"
    # 融资可行性分析报告 非授权的数据
    FinancingUnauth = "financing_unauth"
    # 工商报告
    FinancingBusiness = "financing_business"
    # 工商报告 中 经营风险 报告 卡片上方
    FinancingBusinessRisk = "financing_business_risk"
    # 工商报告 的 分析摘要 跟随 工商报告生成的
    FinancingBusinessAnalysisSummary = "financing_business_analysis_summary"
    # 融AI的 其他报告(八大报告)
    FinancingOtherReport = 'FinancingOtherReport'


class BusinessReportStatusEnum(int, Enum):
    # 0: 生成中
    Generating = 1
    # 1: 成功
    Success = 2
    # 2: 失败
    Failed = 3


class FinancingReportBaseStatusEnum(int, Enum):
    Generating = 1
    Success = 2
    Failed = 3


class FinancingReportStatusEnum(int, Enum):
    UnAuthGenerating_AuthGenerating = 11,
    UnAuthGenerating_AuthSuccess = 12,
    UnAuthGenerating_AuthFailed = 13,
    UnAuthSuccess_AuthGenerating = 21,
    UnAuthSuccess_AuthSuccess = 22,
    UnAuthSuccess_AuthFailed = 23,
    UnAuthFailed_AuthGenerating = 31,
    UnAuthFailed_AuthSuccess = 32,


class ReportQueueJobNameEnum(str, Enum):
    GenerateUnAuthedFinancingReport = "GenerateUnAuthedFinancingReport"
    GenerateAuthedFinancingReport = "GenerateAuthedFinancingReport"
    GenerateBusinessReport = "GenerateBusinessReport"


@dataclass
class GenerateReportNeedType:
    reportId: str
    payload: Dict[str, Any]

    @classmethod
    def from_json(cls, json_str: str) -> 'GenerateReportNeedType':
        """从 JSON 字符串创建 CompanyInfo 实例"""
        data = json.loads(json_str)
        return cls(**data)

    @classmethod
    def from_dict(cls, data: dict) -> 'GenerateReportNeedType':
        """从字典创建 CompanyInfo 实例"""
        return cls(**data)

    def to_json(self) -> str:
        """将实例转换为 JSON 字符串"""
        return json.dumps(self.__dict__, ensure_ascii=False, indent=2)

    def to_dict(self) -> dict:
        """将实例转换为字典"""
        return self.__dict__


@dataclass
class GenerateAgentReportDto:
    reportId: str
    type: GenerateAgentReportTypeEnum
    payload: Dict[str, Any]
    failRetriesNum: int = 3

    @classmethod
    def from_json(cls, json_str: str) -> 'GenerateAgentReportDto':
        """从 JSON 字符串创建 CompanyInfo 实例"""
        data = json.loads(json_str)
        return cls(**data)

    @classmethod
    def from_dict(cls, data: dict) -> 'GenerateAgentReportDto':
        """从字典创建 CompanyInfo 实例"""
        return cls(**data)

    def to_json(self) -> str:
        """将实例转换为 JSON 字符串"""
        return json.dumps(self.__dict__, ensure_ascii=False, indent=2)

    def to_dict(self) -> dict:
        """将实例转换为字典"""
        return self.__dict__


@dataclass
class GenerateFinancingAgentOtherReportPayloadDto:
    url: str

    @classmethod
    def from_json(cls, json_str: str) -> 'GenerateFinancingAgentOtherReportPayloadDto':
        """从 JSON 字符串创建 CompanyInfo 实例"""
        data = json.loads(json_str)
        return cls(**data)

    @classmethod
    def from_dict(cls, data: dict) -> 'GenerateFinancingAgentOtherReportPayloadDto':
        """从字典创建 CompanyInfo 实例"""
        return cls(**data)

    def to_json(self) -> str:
        """将实例转换为 JSON 字符串"""
        return json.dumps(self.__dict__, ensure_ascii=False, indent=2)

    def to_dict(self) -> dict:
        """将实例转换为字典"""
        return self.__dict__


@dataclass
class FinancingAmountOptions:
    """融资额度计算选项"""
    companyType: str = "A"  # 根据经营范围判断企业类型 A: 普通企业, B: 高端制造业/科技企业
    businessConditionScore: float = 0.0  # 分数 经营情况（35分）：根据企业持续经营年限评分。
    financingCapabilityScore: float = 0.0  # 分数 融资能力（6分）：根据企业融资记录和能力评分。
    customerTypeScore: float = 0.0  # 分数  客户类型（5分）：根据主要客户质量和合作年限评分。
    creditStatusScore: float = 0.0  # 分数 信用状况（10分）：根据企业信用记录和银行融资记录评分。
    listedCompaniesScore: float = 0.0  # 分数 名单企业（8分）：根据企业是否纳入专精特新、高新企业等名单评分。
    profitabilityScore: float = 0.0  # 分数 盈利能力（16分）：根据企业净利润和盈利情况评分。
    revenueGrowthScore: float = 0.0  # 分数 营收增幅（10分）：根据企业营收增长情况评分。
    debtToAssetRatioScore: float = 0.0  # 分数 资产负债率（8分）：根据企业资产负债率评分。
    incomeDebtRatioScore: float = 0.0  # 分数 收入负债比（8分）：根据企业销售收入与负债比评分。
    cashFlowScore: float = 0.0  # 分数 现金流（7分）：根据企业现金流量情况评分。

    @classmethod
    def from_json(cls, json_str: str) -> 'FinancingAmountOptions':
        """从 JSON 字符串创建 CompanyInfo 实例"""
        data = json.loads(json_str)
        return cls(**data)

    @classmethod
    def from_dict(cls, data: dict) -> 'FinancingAmountOptions':
        """从字典创建 CompanyInfo 实例"""
        return cls(**data)

    def to_json(self) -> str:
        """将实例转换为 JSON 字符串"""
        return json.dumps(self.__dict__, ensure_ascii=False, indent=2)

    def to_dict(self) -> dict:
        """将实例转换为字典"""
        return self.__dict__
