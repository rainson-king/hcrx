from urllib.parse import urlencode

from config.env import WeiFengQiConfig
from module_tool.util.function_business_data_util import wf_fetch_data
from utils.log_util import logger


def get_or_default(infos, key, default: any = ''):
    if isinstance(infos, list) and isinstance(key, int):
        try:
            return infos[key] or default
        except:
            logger.exception(f"{key} is not found")
            return default
    try:
        return infos.get(key, default) or default
    except:
        logger.exception(f"{key} is not found")
        return default


def get_panoramic_report(companyCode, orderNo, userId):  # 获取全景报告
    request_interface_name = ("https://api.enterpriseservice.cn/mini-program-index-api/panoramic_report/report"
                              "/panoramic_report/pdf")

    params = {
        "interfaceCode": WeiFengQiConfig.WEIFENGQI_REPORT_INTERFACE_CODE,
        "secretKey": WeiFengQiConfig.WEIFENGQI_REPORT_SECRET_KEY,
        "taxpayer_id": companyCode,
        "order_no": orderNo
    }
    url = f"{request_interface_name}?{urlencode(params)}"
    data = wf_fetch_data(url, companyCode, userId)
    items = data.get('data', {}) or {}
    data = {
        "panoramicReport": get_or_default(items, "pdf", '')  # 全景报告-pdf链接
    }

    return data


def get_tax_risk_professional_report(companyCode, orderNo, userId):  # 税务风险报告-税优版
    request_interface_name = ("https://api.enterpriseservice.cn/mini-program-index-api/ai_tax/report"
                              "/tax_risk_professional/pdf")

    params = {
        "interfaceCode": WeiFengQiConfig.WEIFENGQI_REPORT_INTERFACE_CODE,
        "secretKey": WeiFengQiConfig.WEIFENGQI_REPORT_SECRET_KEY,
        "taxpayer_id": companyCode,
        "order_no": orderNo
    }
    url = f"{request_interface_name}?{urlencode(params)}"
    data = wf_fetch_data(url, companyCode, userId)
    items = data.get('data', {}) or {}
    data = {
        "taxRiskProfessionalReport": get_or_default(items, "pdf", '')  # 税务风险报告-税优版-pdf链接
    }

    return data


# def get_tax_risk2_report(companyCode, orderNo, userId):  # 税务风险报告-通用版pdf(对接pdf)
#     request_interface_name = "https://api.enterpriseservice.cn/mini-program-index-api/ai_tax/report/tax_risk_v2/pdf"
#
#     params = {
#         "interfaceCode": WeiFengQiConfig.WEIFENGQI_REPORT_INTERFACE_CODE,
#         "secretKey": WeiFengQiConfig.WEIFENGQI_REPORT_SECRET_KEY,
#         "taxpayer_id": companyCode,
#         "order_no": orderNo
#     }
#     url = f"{request_interface_name}?{urlencode(params)}"
#     data = wf_fetch_data(url, companyCode, userId)
#     items = data.get('data', {}) or {}
#     data = {
#         "taxRisk2Report": get_or_default(items, 'pdf', '')  # 税务风险报告-通用版pdf(对接pdf)
#     }
#     return data


def get_tinvest_analysis_report(companyCode, orderNo, userId):  # 投资尽调pdf-doc
    request_interface_name = ("https://api.enterpriseservice.cn/mini-program-index-api/invest_jindiao/report"
                              "/invest_jindiao_analysis/document")

    params = {
        "interfaceCode": WeiFengQiConfig.WEIFENGQI_REPORT_INTERFACE_CODE,
        "secretKey": WeiFengQiConfig.WEIFENGQI_REPORT_SECRET_KEY,
        "taxpayer_id": companyCode,
        "order_no": orderNo
    }
    url = f"{request_interface_name}?{urlencode(params)}"
    data = wf_fetch_data(url, companyCode, userId)
    items = data.get('data', {}) or {}
    data = {
        "tinvestAnalysisReport": get_or_default(items, 'pdf', '')  # 投资尽调pdf-doc
    }

    return data


def get_jindiao_company_analysis_report(companyCode, orderNo, userId):  # 企业尽调pdf-doc
    request_interface_name = ("https://api.enterpriseservice.cn/mini-program-index-api/jindiao/report"
                              "/jindiao_company_analysis/pdf")

    params = {
        "interfaceCode": WeiFengQiConfig.WEIFENGQI_REPORT_INTERFACE_CODE,
        "secretKey": WeiFengQiConfig.WEIFENGQI_REPORT_SECRET_KEY,
        "taxpayer_id": companyCode,
        "order_no": orderNo
    }
    url = f"{request_interface_name}?{urlencode(params)}"
    data = wf_fetch_data(url, companyCode, userId)
    items = data.get('data', {}) or {}
    data = {
        "jindiaoCompanyAnalysisReport": get_or_default(items, 'report_url', '')  # 企业尽调pdf-doc
    }

    return data


def get_jindiao_supplier_analysis_report(companyCode, orderNo, userId):  # 供应商尽调pdf-doc
    request_interface_name = ("https://api.enterpriseservice.cn/mini-program-index-api/jindiao_supplier/report"
                              "/jindiao_supplier_analysis/pdf")

    params = {
        "interfaceCode": WeiFengQiConfig.WEIFENGQI_REPORT_INTERFACE_CODE,
        "secretKey": WeiFengQiConfig.WEIFENGQI_REPORT_SECRET_KEY,
        "taxpayer_id": companyCode,
        "order_no": orderNo
    }
    url = f"{request_interface_name}?{urlencode(params)}"
    data = wf_fetch_data(url, companyCode, userId)
    items = data.get('data', {}) or {}
    data = {
        "jindiaoSupplierAnalysisReport": get_or_default(items, 'report_url', '')  # 供应商尽调pdf-doc
    }

    return data


def get_finance_report_analysis_report(companyCode, orderNo, userId):  # 获取融资服务报告
    request_interface_name = "https://api.enterpriseservice.cn/mini-program-index-api/indexes/finance_report/pdf"

    params = {
        "interfaceCode": WeiFengQiConfig.WEIFENGQI_REPORT_INTERFACE_CODE,
        "secretKey": WeiFengQiConfig.WEIFENGQI_REPORT_SECRET_KEY,
        "taxpayer_id": companyCode,
        "order_no": orderNo
    }
    url = f"{request_interface_name}?{urlencode(params)}"
    data = wf_fetch_data(url, companyCode, userId)
    items = data.get('data', {}) or {}
    data = {
        "financeReportAnalysisReport": get_or_default(items, 'pdf', '')  # 获取融资服务报告
    }
    return data


def get_fiscal_subsidies_analysis_report(companyCode, orderNo, userId):  # 财政补贴文档报告
    request_interface_name = ("https://api.enterpriseservice.cn/mini-program-index-api/fiscal_subsidies/report"
                              "/fiscal_subsidies_analysis/document")

    params = {
        "interfaceCode": WeiFengQiConfig.WEIFENGQI_REPORT_INTERFACE_CODE,
        "secretKey": WeiFengQiConfig.WEIFENGQI_REPORT_SECRET_KEY,
        "taxpayer_id": companyCode,
        "order_no": orderNo
    }
    url = f"{request_interface_name}?{urlencode(params)}"
    data = wf_fetch_data(url, companyCode, userId)
    items = data.get('data', {}) or {}
    data = {
        "fiscalSubsidiesAnalysisReport": get_or_default(items, 'pdf', '')  # 财政补贴文档报告
    }
    return data


def get_business_strategy_analysis_report(companyCode, orderNo, userId):  # 经营参谋报告
    request_interface_name = ("https://api.enterpriseservice.cn/mini-program-index-api/business_strategy/report"
                              "/business_strategy_analysis/qqqm_pdf")

    params = {
        "interfaceCode": WeiFengQiConfig.WEIFENGQI_REPORT_INTERFACE_CODE,
        "secretKey": WeiFengQiConfig.WEIFENGQI_REPORT_SECRET_KEY,
        "taxpayer_id": companyCode,
        "order_no": orderNo
    }
    url = f"{request_interface_name}?{urlencode(params)}"
    data = wf_fetch_data(url, companyCode, userId)
    items = data.get('data', {}) or {}
    data = {
        "businessStrategyAnalysisReport": get_or_default(items, 'pdf', '')  # 经营参谋报告
    }

    return data
