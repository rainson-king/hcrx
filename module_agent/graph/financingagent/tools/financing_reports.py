from enum import Enum
from typing import Dict, Union
try:
    from typing import TypedDict
except ImportError:
    from typing_extensions import TypedDict

"""
融AI的八大报告配置
"""

class ReportInfo(TypedDict):
    """报告信息类型"""
    name: str
    desc: str


class CreateReportTypeEnum(Enum):
    """创建报告类型枚举"""
    ENTERPRISE_PANORAMA = "enterprise_panorama"
    SUPPLIER_DUE_DILIGENCE = "supplier_due_diligence"
    FINANCING_SERVICES = "financing_services"
    FINANCIAL_SUBSIDIES = "financial_subsidies"
    TAX_RISK = "tax_risk"
    INVESTMENT_DUE_DILIGENCE = "investment_due_diligence"
    ENTERPRISE_DUE_DILIGENCE = "enterprise_due_diligence"
    BUSINESS_ADVISOR = "business_advisor"

# 使用 TypedDict 版本
FinancingOtherReport: Dict[str, ReportInfo] = {
    CreateReportTypeEnum.ENTERPRISE_PANORAMA.value: {
        'name': '企业全景报告',
        'desc': '企业全景报告是一款定制化的企业推广引流辅助工具，通过零授权模式+微风企独有模型可以高效精准的了解企业客户的经营状况，为企服机构提供准确、全面的商业数据支持和洞察，协助企服机构低成本快速引起客户兴趣抢占市场，并且针对性提供更精准的企业服务。'
    },
    CreateReportTypeEnum.SUPPLIER_DUE_DILIGENCE.value: {
        'name': '供应商尽调报告',
        'desc': '系统汇集企业/供应商的基本信息、经营业务分析、企业经营规模、销售情况分析、主营产品单价分析等方面分析供应商的综合实力和潜在风险。'
    },
    CreateReportTypeEnum.FINANCING_SERVICES.value: {
        'name': '融资服务报告',
        'desc': '智能信贷产品匹配服务基于企业财务、税务、发票、工商等多维度数据的分析，结合金融机构不同信贷产品的准入模型指标，智能生成分析结果，自动匹配符合企业的信贷产品，帮助企业快速选择最佳的贷款方案，也帮助金融机构安全放贷。'
    },
    CreateReportTypeEnum.FINANCIAL_SUBSIDIES.value: {
        'name': '财政补贴报告',
        'desc': '整合全国各地区的企业优惠政策（目前支持全国税收优惠政策），通过多维度标签，360度评估企业资质，为企业提供专业的可申报方案、预测方案。实现一键授权，高效、精准、快速匹配政策项目。'
    },
    CreateReportTypeEnum.TAX_RISK.value: {
        'name': '税务风险报告',
        'desc': '微风企税务风险检测报告基于企业税务场景分为税优版和通用版，两者系统内置近百个财税风险检测指标和风控模型，综合分析企业的财务指标、 税务指标、关联交易、发票进销项风险等信息，通过线上平台直接生成涉税风险评估报告，为企业的税务风险保驾护航。'
    },
    CreateReportTypeEnum.INVESTMENT_DUE_DILIGENCE.value: {
        'name': '投资尽调报告',
        'desc': '系统汇集企业的基本信息、财务情况，行业发展情况、经营情况分析、信用情况的分析等方面分析投资企业的综合实力和潜在风险。'
    },
    CreateReportTypeEnum.ENTERPRISE_DUE_DILIGENCE.value: {
        'name': '企业尽调报告',
        'desc': '减少尽调企服机构人工核算分析时间，系统自动进行全方位评估分析，线上自动生成尽调报告，判断被调企业的业务情况、实际经营状况等企业资信能力。'
    },
    CreateReportTypeEnum.BUSINESS_ADVISOR.value: {
        'name': '经营参谋报告',
        'desc': '基于授权企业所处行业分析、产品竞争分析、经营风险、税务风险等多方数据，智能分析判断企业经营发展状况，为企业定位自身经营风险、分析行业竞争情况等提供一站式策略分析决策服务。'
    }
}


