from module_tool.util.constans import *
from module_tool.util.function_data_util import *

# 方法字典映射，使用字符串作为函数名
INTERFACE_ANAUTH_MAP = {
    INTERFACE_COMPONENT: get_business_analysis_WEIFENGQI,  # 1. 企业基本信息 / 企业历史沿革（不需授权）
    INTERFACE_ACCREDITATION: get_accreditation,  # 资质证书
    # INTERFACE_ACCREDITATION_WF: get_accreditation_WeiFengQi,  # 2. 资质证书(不需要授权)
    INTERFACE_IS_LISTED: get_isListes,  # 上市公司
    INTERFACE_CHANGE_INFORMATION: get_change,  # 变更信息 企业历史沿革
    INTERFACE_EQUALITY_FINANCING: get_equity_financings,  # 股权融资情况 (微风企 不需授权)
    INTERFACE_ZHENGXIN_INFO: getZhengXin,  # 征信查询(微风企)
    INTERFACE_FILING_CHECK: get_filing_check,  # 立案查询
    # INTERFACE_FILING_CHECK_WEIFENGQI: get_filing_check_WeiFengQi,  # 立案查询微风企
    INTERFACE_JUDICIAL_CASE: get_judicial_case,  # 司法解析
    INTERFACE_NEWS_OPINION: get_news_opinion,  # 新闻舆情
    # INTERFACE_NEWS_OPINION_WEIFENGQI: get_news_opinion_weifengqi,  # 新闻舆情微风企
    INTERFACE_EXECUTORS_PERSON: get_executors_person,  # 被执行人（人员）
    # INTERFACE_EXECUTORS_PERSON_WEIFENGQI: get_executors_person_WEIFENGQI,  # 3.  被执行人（人员）(微风企)无需授权
    INTERFACE_SUBSIDIARY_INFO: get_subsidiary_info,  # 主要子公司信息(表格) 微风企授权不需要获取
    INTERFACE_BUSINESS_DATA: get_business_data,  # 企业工商信息 0.1
    INTERFACE_KE_CHUANG_CODE: get_code,  # 企业科创分
}

# 方法字典映射，使用字符串作为函数名
INTERFACE_AUTH_MAP = {
    INTERFACE_PINGJI_INFO: get_company_rating,  # 企业综合评级信息(企业全景)
    INTERFACE_VALUE_ASSESSMENT: get_value_assessment,  # 企业价值评估,财务指标分析
    INTERFACE_TAX_RISK_REPORT: get_tax_risk_report,  # 税务风险及建议
    INTERFACE_CANMO_INFO: get_business_consultancy,
    # 经营参谋报告(大客户流失风险/供应商集中风险/产品/服务质量风险)
    INTERFACE_YOUHUI_INFO: get_fiscal_subsidy,  # 可匹配优惠政策（财政补贴报告）

    INTERFACE_TOP_BOTTOM_SUPPLIERS: get_top_supplier_bottom_customers_info,  # 授权
    INTERFACE_CREDIT_RECORD: get_credit_record,  # 公司信贷记录
    INTERFACE_FINANCE_PRODUCT_REPORT: get_finance_product_report,  # 融资服务报告 产品推荐
    INTERFACE_FINANCE_MATCH_RECORD: get_finance_match_record,  # 以往融资匹配记录
    # 上游前十大供应商及客户信息(表格授权) 下游前十大销售商及客户信息(表格授权)
    # 征信查询情况
    # 三大报表
    INTERFACE_RATING_OTHER_INFORMATION: get_ratting_other_information,
    # # 去年以及近期公司纳税收入纳税情况（非表格）
    # # 公司银行近半年{{进项收入总和}} ，
    # # 近俩年纳税收入基本信息
    INTERFACE_TAXMONEY_DATA: get_tax_data,  # 财务名称 纳税等级  股东
    INTERFACE_BUSINESS_ANALYSIS: get_invoice_data,  # 企业经营情况分析(表格)-分析总结 -微风企授权获取
    INTERFACE_RISK_PROFESSION: get_tax_risk_professional_report  # 税收风险
}
