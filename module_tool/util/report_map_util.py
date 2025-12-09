from module_tool.util.function_report_data_util import *
from module_tool.util.report_contains import *

REPORT_MAP = {
    INTERFACE_Panoramic_Report: get_panoramic_report,  # 企业全景报告
    INTERFACE_Tax_Risk_Professional_Report: get_tax_risk_professional_report,  # 税务风险报告-税优版 没有绑定该订单号的报告
    INTERFACE_Tinvest_Analysis_Report: get_tinvest_analysis_report,  # 投资尽调pdf-doc
    INTERFACE_Jindiao_Company_Analysis_Report: get_jindiao_company_analysis_report,  # 企业尽调pdf-doc
    INTERFACE_Jindiao_Supplier_Analysis_Report: get_jindiao_supplier_analysis_report,  # 供应商尽调pdf-do
    INTERFACE_Finance_Report_Analysis_Report: get_finance_report_analysis_report,  # 获取融资服务报告   没有绑定该订单号的报告
    INTERFACE_Fiscal_Subsidies_Analysis_Report: get_fiscal_subsidies_analysis_report,  # 财政补贴文档报告
    INTERFACE_Business_Strategy_Analysis_Report: get_business_strategy_analysis_report  # 经营参谋报告

}

REPORT_TYPE_PANORAMIC = "2"  # 企业全景报告
REPORT_TYPE_TAX_RISK = "3"  # 税务风险报告-税优版
REPORT_TYPE_TINVEST = "4"  # 投资尽调报告
REPORT_TYPE_JINDIAO_COMPANY = "5"  # 企业尽调报告
REPORT_TYPE_JINDIAO_SUPPLIER = "6"  # 供应商尽调报告
REPORT_TYPE_FINANCE = "7"  # 融资服务报告
REPORT_TYPE_FISCAL = "8"  # 财政补贴报告
REPORT_TYPE_BUSINESS = "9"  # 经营参谋报告

REPORT_TYPE_MAP = {
    REPORT_TYPE_PANORAMIC: INTERFACE_Panoramic_Report,
    REPORT_TYPE_TAX_RISK: INTERFACE_Tax_Risk_Professional_Report,
    REPORT_TYPE_TINVEST: INTERFACE_Tinvest_Analysis_Report,
    REPORT_TYPE_JINDIAO_COMPANY: INTERFACE_Jindiao_Company_Analysis_Report,
    REPORT_TYPE_JINDIAO_SUPPLIER: INTERFACE_Jindiao_Supplier_Analysis_Report,
    REPORT_TYPE_FINANCE: INTERFACE_Finance_Report_Analysis_Report,
    REPORT_TYPE_FISCAL: INTERFACE_Fiscal_Subsidies_Analysis_Report,
    REPORT_TYPE_BUSINESS: INTERFACE_Business_Strategy_Analysis_Report
}
