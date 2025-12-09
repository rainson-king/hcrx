import json
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any, Union
from enum import Enum
from datetime import datetime


# 枚举定义
class CompanyInfoAuthStatusEnum(int, Enum):
    """公司信息认证状态枚举"""
    UN_AUTHED = 0  # 未授权
    AUTHED = 1  # 已授权


class BaseMessageTypeEnum(str, Enum):
    """基础消息类型枚举"""
    MESSAGE = "message"


# 基础数据模型
@dataclass
class PolicyDocument:
    """政策文档"""
    name: str  # 政策依据名称
    link: str  # 政策依据链接


@dataclass
class FinancingReportMatchingPolicy:
    """融资报告匹配政策"""
    end_date: str  # 政策结束日期
    policy_type: str  # 政策类型
    project_id: str  # 政策ID
    documents: List[PolicyDocument]  # 政策依据
    policy_object: str  # 政策对象
    policy_condition: str  # 政策条件
    begin_date: str  # 政策开始日期
    policy_support: str  # 政策内容
    policy_hint: str  # 政策关键字
    title: str  # 政策标题


@dataclass
class FinancingReportFinancialAnalysis:
    """融资报告财务分析"""
    current_year: str  # 当前年度
    industry_median: str  # 行业中位数
    years_ago_1: str  # 一年前
    years_ago_2: str  # 两年前
    years_ago_3: str  # 三年前


@dataclass
class SilverTaxInteractionResult:
    """银税互动结果"""
    bank_name: str  # 银行名称
    bank_product_name: str  # 银行产品名称
    declaration_date: str  # 申报日期
    loan_amount: float  # 贷款金额
    loan_balance: float  # 贷款余额
    date_range: str  # 贷款期限


@dataclass
class SilverTaxInteraction:
    """银税互动信息"""
    silver_tax_interaction_result: List[SilverTaxInteractionResult]  # 银税互动结果列表
    total_loan_amount: float  # 总贷款金额


# 公司信息主模型
@dataclass
class CompanyInfo:
    """公司完整信息"""

    # 税收风险
    tax_risk_summary: Dict[str, Any] = field(default_factory=dict)

    # 发票信息
    invoice_info: Dict[str, Any] = field(default_factory=dict)

    # 纳税信息
    tax_info: Dict[str, Any] = field(default_factory=dict)

    # 企业综合评级信息
    enterprise_comprehensive_rating: Dict[str, Any] = field(default_factory=dict)

    # 企业价值评估信息
    enterprise_value_assessments: Dict[str, Any] = field(default_factory=dict)

    # 企业风险披露信息
    enterprise_risk_disclosure: Dict[str, Any] = field(default_factory=dict)

    # 税务风险分析信息
    tax_risk_analysis: Dict[str, Any] = field(default_factory=dict)

    # 资金占用风险信息
    funds_occupancy_risk: Dict[str, Any] = field(default_factory=dict)

    # 客户流失信息
    customer_churn_info: Dict[str, Any] = field(default_factory=dict)

    # 供应商集中度信息
    supplier_concentration_info: Dict[str, Any] = field(default_factory=dict)

    # 产品质量信息
    product_quality_info: Dict[str, Any] = field(default_factory=dict)

    # 企业基本信息
    basic_info: Dict[str, Any] = field(default_factory=dict)

    # 业务分析信息
    business_analysis: List[Dict[str, Any]] = field(default_factory=list)

    # 具体产品业务信息
    ju_ti_product_yewu: Dict[str, Any] = field(default_factory=dict)

    # 历史市场地位变更信息
    historical_changes_market_position: List[Dict[str, Any]] = field(default_factory=list)

    # 主要子公司信息
    main_subsidiary_info: List[Dict[str, Any]] = field(default_factory=list)

    # 股权融资信息
    equity_financing_info: List[Dict[str, Any]] = field(default_factory=list)

    # 前十大供应商信息
    top_ten_suppliers_info: List[Dict[str, Any]] = field(default_factory=list)

    # 后十大客户信息
    bottom_ten_customers_info: List[Dict[str, Any]] = field(default_factory=list)

    # 经营现金流信息
    operating_cash_flow: Dict[str, Any] = field(default_factory=dict)

    # 税收收入信息
    tax_revenue_info: List[Dict[str, Any]] = field(default_factory=list)

    # 信用报告信息
    credit_report_info: Dict[str, Any] = field(default_factory=dict)

    # 信用检查信息
    credit_check_info: Dict[str, Any] = field(default_factory=dict)

    # 财务报表数据（已弃用）
    financial_statement_data: List[Dict[str, Any]] = field(default_factory=list)

    # 近期财务报表（已弃用）
    recent_financial_statements: Dict[str, Any] = field(default_factory=dict)

    # 企业创新评分
    enterprise_innovation_score: str = ""

    # 高科技认证信息
    high_tech_certifications: List[Dict[str, Any]] = field(default_factory=list)

    # 财务分析信息
    financial_analysis: Dict[str, Any] = field(default_factory=dict)

    # 以往融资匹配记录
    finance_match_record: List[Dict[str, Any]] = field(default_factory=list)

    # 经营风险分析（已弃用）
    business_risk: Dict[str, Any] = field(default_factory=dict)

    # 报告信息
    reports: Dict[str, Any] = field(default_factory=dict)

    # 企业基本信息（工商报告）
    business_basic_info: Dict[str, Any] = field(default_factory=dict)

    # 知识产权
    intellectual_property: Dict[str, Any] = field(default_factory=dict)

    # 经营风险
    manageRisk: Dict[str, Any] = field(default_factory=dict)

    # 法律诉讼
    legalCase: Dict[str, Any] = field(default_factory=dict)

    # 招投标信息
    bid_info: Dict[str, Any] = field(default_factory=dict)

    # 银税互动
    silver_tax_interaction: Optional[SilverTaxInteraction] = None

    # 认证状态
    auth_status: Optional[CompanyInfoAuthStatusEnum] = None

    # 创建时间
    create_time: str = field(default_factory=lambda: datetime.now().isoformat())

    # 更新时间
    update_time: str = field(default_factory=lambda: datetime.now().isoformat())

    @classmethod
    def from_api_response(cls, data: Dict[str, Any]) -> 'CompanyInfo':
        """从API响应数据创建CompanyInfo对象"""
        company_info = cls()

        # 映射字段
        field_mapping = {
            'taxRiskSummary': 'tax_risk_summary',
            'invoiceInfo': 'invoice_info',
            'taxInfo': 'tax_info',
            'enterpriseComprehensiveRating': 'enterprise_comprehensive_rating',
            'enterpriseValueAssessments': 'enterprise_value_assessments',
            'enterpriseRiskDisclosure': 'enterprise_risk_disclosure',
            'taxRiskAnalysis': 'tax_risk_analysis',
            'fundsOccupancyRisk': 'funds_occupancy_risk',
            'customerChurnInfo': 'customer_churn_info',
            'supplierConcentrationInfo': 'supplier_concentration_info',
            'productQualityInfo': 'product_quality_info',
            'basicInfo': 'basic_info',
            'businessAnalysis': 'business_analysis',
            'JuTiProductYewu': 'ju_ti_product_yewu',
            'historicalChangesMarketPosition': 'historical_changes_market_position',
            'mainSubsidiaryInfo': 'main_subsidiary_info',
            'equityFinancingInfo': 'equity_financing_info',
            'topTenSuppliersInfo': 'top_ten_suppliers_info',
            'bottomTenCustomersInfo': 'bottom_ten_customers_info',
            'operatingCashFlow': 'operating_cash_flow',
            'taxRevenueInfo': 'tax_revenue_info',
            'creditReportInfo': 'credit_report_info',
            'creditCheckInfo': 'credit_check_info',
            'financialStatementData': 'financial_statement_data',
            'recentFinancialStatements': 'recent_financial_statements',
            'enterpriseInnovationScore': 'enterprise_innovation_score',
            'highTechCertifications': 'high_tech_certifications',
            'financialAnalysis': 'financial_analysis',
            'financeMatchRecord': 'finance_match_record',
            'businessRisk': 'business_risk',
            'reports': 'reports',
            'businessBasicInfo': 'business_basic_info',
            'intellectualProperty': 'intellectual_property',
            'manageRisk': 'manage_risk',
            'legalCase': 'legal_case',
            'bidInfo': 'bid_info',
            'silverTaxInteraction': 'silver_tax_interaction',
            'authId': 'auth_status'
        }

        for ts_field, py_field in field_mapping.items():
            if ts_field in data:
                value = data[ts_field]

                # 特殊处理枚举字段
                if py_field == 'auth_status' and value is not None:
                    value = CompanyInfoAuthStatusEnum(value)

                # 特殊处理银税互动
                elif py_field == 'silver_tax_interaction' and value is not None:
                    value = SilverTaxInteraction(**value)

                setattr(company_info, py_field, value)

        return company_info

    def to_api_format(self) -> Dict[str, Any]:
        """转换为API格式"""
        result = {}

        # 反向映射字段
        field_mapping = {
            'tax_risk_summary': 'taxRiskSummary',
            'invoice_info': 'invoiceInfo',
            'tax_info': 'taxInfo',
            'enterprise_comprehensive_rating': 'enterpriseComprehensiveRating',
            'enterprise_value_assessments': 'enterpriseValueAssessments',
            'enterprise_risk_disclosure': 'enterpriseRiskDisclosure',
            'tax_risk_analysis': 'taxRiskAnalysis',
            'funds_occupancy_risk': 'fundsOccupancyRisk',
            'customer_churn_info': 'customerChurnInfo',
            'supplier_concentration_info': 'supplierConcentrationInfo',
            'product_quality_info': 'productQualityInfo',
            'basic_info': 'basicInfo',
            'business_analysis': 'businessAnalysis',
            'ju_ti_product_yewu': 'JuTiProductYewu',
            'historical_changes_market_position': 'historicalChangesMarketPosition',
            'main_subsidiary_info': 'mainSubsidiaryInfo',
            'equity_financing_info': 'equityFinancingInfo',
            'top_ten_suppliers_info': 'topTenSuppliersInfo',
            'bottom_ten_customers_info': 'bottomTenCustomersInfo',
            'operating_cash_flow': 'operatingCashFlow',
            'tax_revenue_info': 'taxRevenueInfo',
            'credit_report_info': 'creditReportInfo',
            'credit_check_info': 'creditCheckInfo',
            'financial_statement_data': 'financialStatementData',
            'recent_financial_statements': 'recentFinancialStatements',
            'enterprise_innovation_score': 'enterpriseInnovationScore',
            'high_tech_certifications': 'highTechCertifications',
            'financial_analysis': 'financialAnalysis',
            'finance_match_record': 'financeMatchRecord',
            'business_risk': 'businessRisk',
            'reports': 'reports',
            'business_basic_info': 'businessBasicInfo',
            'intellectual_property': 'intellectualProperty',
            'manage_risk': 'manageRisk',
            'legal_case': 'legalCase',
            'bid_info': 'bidInfo',
            'silver_tax_interaction': 'silverTaxInteraction',
            'auth_status': 'authId'
        }

        for py_field, ts_field in field_mapping.items():
            value = getattr(self, py_field)

            # 特殊处理枚举字段
            if py_field == 'auth_status' and value is not None:
                value = value.value

            # 特殊处理银税互动
            elif py_field == 'silver_tax_interaction' and value is not None:
                value = value.__dict__

            if value:  # 只添加非空值
                result[ts_field] = value

        return result

    def get_basic_info(self) -> Dict[str, Any]:
        """获取企业基本信息"""
        return self.basic_info or {}

    def get_company_name(self) -> str:
        """获取公司名称"""
        basic_info = self.get_basic_info()
        return basic_info.get('companyName', '')

    def get_uscc(self) -> str:
        """获取统一社会信用代码"""
        basic_info = self.get_basic_info()
        return basic_info.get('uscc', '')

    def get_financial_indicators(self) -> Dict[str, Any]:
        """获取财务指标"""
        return self.financial_analysis or {}

    def get_risk_assessment(self) -> Dict[str, Any]:
        """获取风险评估"""
        return self.enterprise_risk_disclosure or {}

    def is_authed(self) -> bool:
        """检查是否已授权"""
        return self.auth_status == CompanyInfoAuthStatusEnum.AUTHED

    def get_revenue_trend(self, years: int = 3) -> List[float]:
        """获取营收趋势"""
        # 实现营收趋势分析逻辑
        return []

    def get_risk_level(self) -> str:
        """获取风险等级"""
        risk_assessment = self.get_risk_assessment()
        overview = risk_assessment.get('overview', {})
        grade_count = overview.get('gradeCount', {})

        high_risk = int(grade_count.get('highRisk', 0))
        medium_risk = int(grade_count.get('mediumRisk', 0))
        low_risk = int(grade_count.get('lowRisk', 0))

        if high_risk > 0:
            return "高风险"
        elif medium_risk > 0:
            return "中风险"
        elif low_risk > 0:
            return "低风险"
        else:
            return "无风险"

    @classmethod
    def from_json(cls, json_str: str) -> 'CompanyInfo':
        """从 JSON 字符串创建 CompanyInfo 实例"""
        data = json.loads(json_str)
        return cls(**data)

    @classmethod
    def from_dict(cls, data: dict) -> 'CompanyInfo':
        """从字典创建 CompanyInfo 实例"""
        return cls(**data)

    def to_json(self) -> str:
        """将实例转换为 JSON 字符串"""
        return json.dumps(self.__dict__, ensure_ascii=False, indent=2)

    def to_dict(self) -> dict:
        """将实例转换为字典"""
        return self.__dict__


# 辅助函数
def create_sample_company_info() -> CompanyInfo:
    """创建示例公司信息"""
    return CompanyInfo(
        basic_info={
            'companyName': '示例科技有限公司',
            'uscc': '91110108MA0074R752',
            'establishmentDate': '2020-01-01',
            'registeredCapital': '1000',
            'legalRepresentative': '张三'
        },
        financial_analysis={
            'profitability': {
                'netProfitMargin': {
                    'currentYear': '15.5',
                    'yearsAgo1': '12.3',
                    'yearsAgo2': '10.8',
                    'yearsAgo3': '9.2'
                }
            }
        },
        auth_status=CompanyInfoAuthStatusEnum.AUTHED
    )


@dataclass
class BusinessReportPrompt:
    key: str  # 关键字
    interfaceId: str  # 接口ID
    showTitle: str  # 展示标题
    showType: str  # 展示类型
    showData: Any  # 展示数据
    # showData: List[Any]  # 展示数据
    children: Any  # 子节点


# 使用示例
if __name__ == "__main__":
    # 创建示例数据
    sample_data = {
        'basicInfo': {
            'companyName': '神州云合科技有限公司',
            'uscc': '91110108MA0074R752',
            'establishmentDate': '2018-05-15',
            'registeredCapital': '5000',
            'legalRepresentative': '李四'
        },
        'financialAnalysis': {
            'profitability': {
                'returnOnEquity': {
                    'currentYear': '18.2',
                    'yearsAgo1': '16.5',
                    'yearsAgo2': '14.3',
                    'yearsAgo3': '12.1'
                }
            }
        },
        'authId': 1
    }

    # 从API数据创建对象
    company = CompanyInfo.from_api_response(sample_data)

    print(f"公司名称: {company.get_company_name()}")
    print(f"统一信用代码: {company.get_uscc()}")
    print(f"认证状态: {'已授权' if company.is_authed() else '未授权'}")
    print(f"风险等级: {company.get_risk_level()}")

    # 转换为API格式
    api_format = company.to_api_format()
    print("API格式数据:", api_format)
