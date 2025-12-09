from module_tool.util.business_contans import *
from module_tool.util.function_business_data_util import *

# 方法字典映射，使用字符串作为函数名
INTERFACE_ANAUTH_MAP = {
    INTERFACE_COMPONENT: get_business_analysis_WEIFENGQI,  # 1. 企业基本信息 / 企业历史沿革（不需授权）
    INTERFACE_ZHENGXIN_INFO: getZhengXin,  # 征信查询(微风企)
    INTERFACE_NEWS_OPINION: get_news_opinion,  # 新闻舆情
    INTERFACE_BUSINESS_DATA: get_business_data,  # 企业工商信息 0.1
    INTERFACE_KE_CHUANG_CODE: get_code,  # 企业科创分

    # 新版工商报告信息相关
    NEW_INTERFACE_COMPANY: get_business_analysis_TY,
    # 资质证书
    NEW_INTERFACE_ACCREDITATION: get_accreditation,  # 资质证书
    # 上市公司信息
    NEW_INTERFACE_IS_LISTED: get_isListes,  # 上市公司
    # 知识产权
    NEW_INTERFACE_INTELLECTUAL_PROPERTY: get_intellectual_property,
    # 经营风险
    NEW_INTERFACE_MANAGE_RISK: get_manage_risk_info,
    # 法律诉讼
    NEW_INTERFACE_LEGAL_CASE: get_legal_case,
    # 变更信息 企业历史沿革
    NEW_INTERFACE_CHANGE_INFORMATION: get_change,
    # 招投标题
    NEW_INTERFACE_BID_INFO: get_bid_info,
    # 股权融资情况
    NEW_INTERFACE_EQUALITY_FINANCING: get_equity_financing_tianyancha,

}

# 方法字典映射，使用字符串作为函数名
INTERFACE_AUTH_MAP = {
    # INTERFACE_YOUHUI_INFO: get_fiscal_subsidy,  # 可匹配优惠政策（财政补贴报告）
    INTERFACE_VALUE_ASSESSMENT: get_value_assessment,  # 企业价值评估,财务指标分析
    INTERFACE_TOP_BOTTOM_SUPPLIERS: get_top_supplier_bottom_customers_info,  # 授权
    # 上游前十大供应商及客户信息(表格授权) 下游前十大销售商及客户信息(表格授权)
    # 征信查询情况
    # 三大报表
    INTERFACE_RATING_OTHER_INFORMATION: get_ratting_other_information,
    # # 去年以及近期公司纳税收入纳税情况（非表格）
    # # 公司银行近半年{{进项收入总和}} ，
    # # 近俩年纳税收入基本信息
    INTERFACE_TAXMONEY_DATA: get_tax_data,  # 财务名称 纳税等级  股东 纳税人种类
    INTERFACE_BUSINESS_ANALYSIS: get_invoice_data,  # 企业经营情况分析(表格)-分析总结 -微风企授权获取 税票据分析接口-v2.24
}
