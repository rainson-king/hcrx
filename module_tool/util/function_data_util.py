import asyncio
import json
import logging
import os
import tempfile
import uuid
from io import BytesIO
from typing import IO
from urllib.parse import urlencode, urlparse

from config.database import AsyncSessionLocal
from config.env import TianYanChaConfig
from module_app.entity.do.app_company_do import ApiCallInfo
from module_tool.util.url_id_model_util import URL_TO_ID
from utils.common_util import get_uuid

extra_formats = {
    27: 'yyyy"年"m"月"',
    28: 'm"月"d"日"',
    29: 'm"月"d"日"',
    30: "m-d-yy",
    31: 'yyyy"年"m"月"d"日"',
    32: 'h"时"mm"分"',
    33: 'h"时"mm"分"ss"秒"',
    34: '上午/下午h"时"mm"分"',
    35: '上午/下午h"时"mm"分"ss"秒"',
    36: 'yyyy"年"m"月"',
    50: 'yyyy"年"m"月"',
    51: 'm"月"d"日"',
    52: 'yyyy"年"m"月"',
    53: 'm"月"d"日"',
    54: 'm"月"d"日"',
    55: '上午/下午h"时"mm"分"',
    56: '上午/下午h"时"mm"分"ss"秒"',
    57: 'yyyy"年"m"月"',
    58: 'm"月"d"日"',
}
from openpyxl.styles.numbers import BUILTIN_FORMATS

BUILTIN_FORMATS.update(extra_formats)

import requests
from docx import Document
from fastapi import HTTPException

from config.env import TianYanChaConfig, WeiFengQiConfig
from module_tool.util.tianyan_exception_util import RequestFailed, AccountInvalid, AccountExpired, \
    AccessFrequencyTooFast, NoPermission, InsufficientBalance, InsufficientQuota, MissingParameters, \
    AccountInfoIncorrect, URLNotFound, IPNoPermission, ReportGenerating, TianYanChaException
from module_tool.util.weinfengqi_exception_util import WFQRequestFailed, WeiFengQiException, WFQSystemError, NoResult

from openpyxl import load_workbook
from datetime import datetime, timedelta

# 设置日志记录
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


# 时间戳转中文日期
def timestamp_to_chinese_date(timestamp):
    if timestamp and timestamp != 'null':
        timestamp = int(timestamp)
        dt = datetime.fromtimestamp(timestamp / 1000)
        return dt.strftime("%Y年%m月%d日")
    return ""


async def save_api_call_info(url: str, user_id: str,
                             company_code: str = None,
                             params: dict = None, error_message: dict = None,
                             ):
    async with AsyncSessionLocal() as current_db:
        # url有get和post两种情况，需要分别处理 截取是否包含在Map中，不包含不处理
        # 解析URL并提取基础部分
        parsed_url = urlparse(url)
        base_url = f"{parsed_url.scheme}://{parsed_url.netloc}{parsed_url.path}"

        # 根据基础URL查找对应的ID
        app_call_id = URL_TO_ID.get(base_url)

        # 如果找不到对应的ID，则不插入记录
        if app_call_id is None:
            logger.warning(f"No ID found for base URL: {base_url}. Skipping insertion.")
            return

        api_info = ApiCallInfo(
            id=get_uuid(),  # 生成唯一ID
            url=url,
            user_id=user_id,
            info=params,
            app_call_id=app_call_id,
            company_code=company_code,
            error_detail=error_message,
            call_time=datetime.now(),
        )
        current_db.add(api_info)
        await current_db.commit()


# 获取数据
def fetch_data(url, token, company_code, user_id):
    headers = {'Authorization': token}
    error_message = {}
    try:
        response = requests.get(url, headers=headers)
        data = response.json()

        # 检查第三方接口返回的业务状态码
        error_code = data.get('error_code')

        if error_code != 0:
            reason = data.get('reason', 'Unknown error')
            logger.error(f"Error fetching data from {url}: {error_code} - {reason}")

            if error_code == 300000 or error_code == 300005:
                # 直接返回空结果
                return {}

            error_map = {
                300001: RequestFailed,
                300002: AccountInvalid,
                300003: AccountExpired,
                300004: AccessFrequencyTooFast,
                300006: InsufficientBalance,
                300007: InsufficientQuota,
                300008: MissingParameters,
                300009: AccountInfoIncorrect,
                300010: URLNotFound,
                300011: IPNoPermission,
                300012: ReportGenerating
            }
            error_class = error_map.get(error_code, TianYanChaException)
            error_message = {
                'ErrorCode': error_code,
                'ErrorMessage': reason
            }
            raise error_class(reason=f"{reason}")
        return data
    except json.JSONDecodeError as e:
        logger.error(f"Error decoding JSON from {url}: {e}")
        error_message = {
            'ErrorCode': 500,
            'ErrorMessage': str(e)
        }
        raise HTTPException(status_code=500, detail=f"Invalid JSON response from {url}: {str(e)}")
    except TianYanChaException as e:
        error_message = {
            'ErrorCode': 400,
            'ErrorMessage': e.detail
        }
        raise HTTPException(status_code=400, detail=e.detail)
    except requests.exceptions.RequestException as e:
        logger.error(f"Error fetching data from {url}: {e}")
        error_message = {
            'ErrorCode': 500,
            'ErrorMessage': str(e)
        }
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        asyncio.create_task(
            save_api_call_info(url=url, error_message=error_message, company_code=company_code, user_id=user_id))

# 获取数据
def tyq_fetch_data(url, token, company_code, user_id):
    headers = {"Authorization": token}
    error_message = {}
    try:
        response = requests.get(url, headers=headers)
        data = response.json()

        # 检查第三方接口返回的业务状态码
        error_code = data.get("error_code")

        if error_code != 0:
            reason = data.get("reason", "Unknown error")
            logger.error(f"Error fetching data from {url}: {error_code} - {reason}")

            if error_code == 300000 or error_code == 300005:
                # 直接返回空结果
                return {}
            error_message = {
                'ErrorCode': error_code,
                'ErrorMessage': reason
            }
        return data
    except Exception as e:
        logger.error(f"tyq_fetch_data exception from {url}: {e}")
        raise e
    finally:
        asyncio.create_task(
            save_api_call_info(url=url, error_message=error_message, company_code=company_code, user_id=user_id))

# 微风企调用
def wf_fetch_data(url, company_code, user_id):
    error_message = {}
    try:
        response = requests.get(url)
        data = response.json()

        # 检查第三方接口返回的业务状态码
        code = data.get('code')
        if code != 200:
            reason = data.get('message', 'Unknown error')
            logger.error(f"Error fetching data from {url}: {code} - {reason}")

            code_map = {
                999: WFQSystemError,
                500: WFQRequestFailed,
            }
            error_class = code_map.get(code, WeiFengQiException)
            error_message = {
                'ErrorCode': code,
                'ErrorMessage': reason
            }
            raise error_class(code=code, message=f"{reason}")
        return data
    except json.JSONDecodeError as e:
        logger.error(f"Error decoding JSON from {url}: {e}")
        error_message = {
            'ErrorCode': 500,
            'ErrorMessage': str(e)
        }
        raise HTTPException(status_code=500, detail=f"Invalid JSON response from {url}: {str(e)}")
    except WeiFengQiException as e:
        error_message = {
            'ErrorCode': 400,
            'ErrorMessage': e.detail
        }
        raise HTTPException(status_code=400, detail=e.detail)
    except requests.exceptions.RequestException as e:
        logger.error(f"Error fetching data from {url}: {e}")
        error_message = {
            'ErrorCode': 500,
            'ErrorMessage': str(e)
        }
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        asyncio.create_task(
            save_api_call_info(url=url, error_message=error_message, company_code=company_code, user_id=user_id))


def write_fetch_post(url, params, ids, company_code, user_id):
    error_message = {}
    try:
        headers = {
            'wfq-api-id': ids,
            'interfaceCode': WeiFengQiConfig.WEIFENGQI_REPORT_INTERFACE_CODE,
            'secretKey': WeiFengQiConfig.WEIFENGQI_REPORT_SECRET_KEY
        }
        response = requests.post(url, json=params, headers=headers)
        data = response.json()

        # 检查第三方接口返回的业务状态码
        code = data.get('code')
        if code != 200:
            reason = data.get('message', 'Unknown error')
            logger.error(f"Error fetching data from {url}: {code} - {reason}")

            if code == 201:
                return {}
            code_map = {
                999: WFQSystemError,
                500: WFQRequestFailed
            }
            error_class = code_map.get(code, WeiFengQiException)
            error_message = {
                'ErrorCode': code,
                'ErrorMessage': reason
            }
            raise error_class(code=code, message=f"{reason}")
        return data
    except json.JSONDecodeError as e:
        logger.error(f"Error decoding JSON from {url}: {e}")
        error_message = {
            'ErrorCode': 500,
            'ErrorMessage': str(e)
        }
        raise HTTPException(status_code=500, detail=f"Invalid JSON response from {url}: {str(e)}")
    except WeiFengQiException as e:
        error_message = {
            'ErrorCode': 400,
            'ErrorMessage': e.detail
        }
        raise HTTPException(status_code=400, detail=e.detail)
    except requests.exceptions.RequestException as e:
        logger.error(f"Error fetching data from {url}: {e}")
        error_message = {
            'ErrorCode': 500,
            'ErrorMessage': str(e)
        }
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        asyncio.create_task(
            save_api_call_info(url=url + "/" + ids, params=params, error_message=error_message,
                               company_code=company_code,
                               user_id=user_id))

def wfq_fetch_data(url, company_code, user_id):
    error_message = {}
    try:
        response = requests.get(url)
        data = response.json()

        # 检查第三方接口返回的业务状态码
        code = data.get('code')
        if code != 200:
            reason = data.get('message', 'Unknown error')
            logger.error(f"Error fetching data from {url}: {code} - {reason}")
            error_message = {
                'ErrorCode': code,
                'ErrorMessage': reason
            }
        return data
    except Exception as e:
        logger.error(f"wfq_fetch_data exception from {url}: {e}")
        raise e
    finally:
        asyncio.create_task(
            save_api_call_info(url=url, error_message=error_message, company_code=company_code, user_id=user_id))

def wfq_fetch_post(url, params, ids, company_code, user_id):
    error_message = {}
    try:
        headers = {
            'wfq-api-id': ids,
            'interfaceCode': WeiFengQiConfig.WEIFENGQI_REPORT_INTERFACE_CODE,
            'secretKey': WeiFengQiConfig.WEIFENGQI_REPORT_SECRET_KEY
        }
        response = requests.post(url, json=params, headers=headers)
        data = response.json()
        # 检查第三方接口返回的业务状态码
        code = data.get('code')
        if code != 200:
            reason = data.get('message', 'Unknown error')
            logger.error(f"Error fetching data from {url}: {code} - {reason}")
            error_message = {
                'ErrorCode': code,
                'ErrorMessage': reason
            }
        return data
    except Exception as e:
        logger.error(f"wf_fetch_post exception from {url}: {e}")
        raise e
    finally:
        asyncio.create_task(
            save_api_call_info(url=url + "/" + ids, params=params, error_message=error_message,
                               company_code=company_code,
                               user_id=user_id))


# 3.主营业务分析（非表格）/10.1.去年以及近期公司纳税收入纳税情况（非表格）/ 公司银行近半年{{进项收入总和}}
def get_ratting_other_information(companyCode, orderNo, userId):
    request_interface_name = "https://api.wfq2020.com/wuneng-web-api/v2/api/originalfield/taxAnalysisBasic"
    # 票据接口
    piao = "https://api.wfq2020.com/wuneng-web-api/v2/api/originalfield/noteAnalysisBasic"

    params = {
        "interfaceCode": WeiFengQiConfig.WEIFENGQI_REPORT_INTERFACE_CODE,
        "secretKey": WeiFengQiConfig.WEIFENGQI_REPORT_SECRET_KEY,
        "taxpayerId": companyCode,
        "orderNo": orderNo
    }

    url = f"{request_interface_name}?{urlencode(params)}"

    urls = f"{piao}?{urlencode(params)}"
    data = wf_fetch_data(url, companyCode, userId)
    datas = wf_fetch_data(urls, companyCode, userId)  # 票据

    item = data.get('data', {})
    itemP = datas.get('data', {})

    # 去年纳税
    tax_Prevyr_TaxPayable = item.get('analysisOriginalFieldVatIncomeStatc1Dto', [])
    taxPrevyrTaxPayable = sum(
        float(dto.get('taxPrevyrTaxPayable', 0)) if isinstance(dto.get('taxPrevyrTaxPayable'), (int, float, str)) else 0
        for dto in tax_Prevyr_TaxPayable
    )

    # 近俩年纳税收入
    revenue_LastTwoYears = item.get('taxPaymentAnalyseDto', [])
    revenueLastTwoYears = sum(
        float(dto.get('last24MonthVatTaxSaleIncome', 0)) if isinstance(dto.get('last24MonthVatTaxSaleIncome'),
                                                                       (int, float, str)) else 0
        for dto in revenue_LastTwoYears
    )

    # 纳税前年度
    revenue_LastOneYears = item.get('taxPaymentAnalyseDto', [])
    revenueLastOneYears = sum(
        float(dto.get('las12mVatTaxSalInc', 0)) if isinstance(dto.get('las12mVatTaxSalInc'), (int, float, str)) else 0
        for dto in revenue_LastOneYears
    )

    # 去年纳税
    tax_Prevyr_TaxPayable = item.get('analysisOriginalFieldVatIncomeStatc1Dto', [])
    taxPrevyrTaxPayable = sum(
        float(dto.get('taxPrevyrTaxPayable', 0)) if isinstance(dto.get('taxPrevyrTaxPayable'), (int, float, str)) else 0
        for dto in tax_Prevyr_TaxPayable
    )

    # 近俩年纳税收入
    revenue_LastTwoYears = item.get('taxPaymentAnalyseDto', [])
    revenueLastTwoYears = sum(
        float(dto.get('last24MonthVatTaxSaleIncome', 0)) if isinstance(dto.get('last24MonthVatTaxSaleIncome'),
                                                                       (int, float, str)) else 0
        for dto in revenue_LastTwoYears
    )

    # 纳税前年度
    revenue_LastOneYears = item.get('taxPaymentAnalyseDto', [])
    revenueLastOneYears = sum(
        float(dto.get('las12mVatTaxSalInc', 0)) if isinstance(dto.get('las12mVatTaxSalInc'), (int, float, str)) else 0
        for dto in revenue_LastOneYears
    )

    # 提取 taxTaxleviedMindate 和 taxTaxleviedMaxDecdt
    taxTaxleviedMindate = item.get('analysisOriginalFieldVatIncomeStatc1Dto', [])[0].get('taxTaxleviedMindate', '')
    taxTaxleviedMaxDecdt = item.get('analysisOriginalFieldVatIncomeStatc1Dto', [])[0].get('taxTaxleviedMaxDecdt', '')

    # 提取年份
    try:
        mindate_year = int(taxTaxleviedMindate.split('-')[0]) if taxTaxleviedMindate else None
        maxdate_year = int(taxTaxleviedMaxDecdt.split('-')[0]) if taxTaxleviedMaxDecdt else None
    except (ValueError, IndexError):
        mindate_year = None
        maxdate_year = None

    # 计算纳税年限
    vatMaxContNrp_years = maxdate_year - mindate_year if mindate_year is not None and maxdate_year is not None else 0

    # 判断纳税年限是否大于两年
    vatMaxContNrp_description = "大于两年" if vatMaxContNrp_years > 2 else "小于等于两年"

    rattingOtherInformation = {
        "rattingOtherInformation": {
            "vatMaxContNrp": vatMaxContNrp_description,  # 纳税年限
            "taxPrevyrTaxPayable": taxPrevyrTaxPayable,  # 纳税收入
            # 近俩年纳税收入
            "revenueLastTwoYears": revenueLastTwoYears,
            # 纳税前年度
            "revenueLastOneYears": revenueLastOneYears,
            # 近12个月增值税应税销售收入 纳税额
            "invoiceHistoryLast12Months": [
                {
                    "las12mCusValInvAmtExcTax": itemPS.get('las12mCusValInvAmtExcTax', 0),  # 近12个月客户有效开票不含税金额
                    "las12mCusValInvFolio": itemPS.get('las12mCusValInvFolio', 0),  # 近12个月客户有效开票张数
                }
                for itemPS in itemP.get('invoiceStatisticsDtos', [])  # 近12个月的票
            ],
            "taxPaymentHistoryLast12Months": [
                {
                    "las12mTaxInc": items.get('las12mTaxInc', 0),  # 近12个月所得税应纳税额
                }
                for items in item.get('analysisOriginalFieldVatIncomeAnlsDto', [])
                # 近12个月的税 analysisOriginalFieldVatIncomeAnlsDto
            ],  #
            "financialIndicatorsAnalysis": [
                {
                    "taxPrev6mthsAvgCashToOrPct": taxs.get('taxPrev6mthsAvgCashToOrPct', 0),  # 近6个月货币资金销售比
                    "taxPrev6mthsAvgCash": taxs.get('taxPrev6mthsAvgCash', 0),  # 近6个月货币资金均值
                    "taxPrev6mthsAvgOrPm": taxs.get('taxPrev6mthsAvgCashToOrPct', 0),  # 近6个月销售金额月均值
                    "taxPrev6mthsInputTaxYoyGrowthrt": taxs.get('taxPrev6mthsInputTaxYoyGrowthrt', 0),
                    # 近6个月进项金额合计同比(%)
                    "taxPrev6mthsVatPayableYoyGrowthrt": taxs.get('taxPrev6mthsVatPayableYoyGrowthrt', 0),
                    # 近6个月应纳增值税同比(%)
                }
                for taxs in item.get('analysisOriginalFieldTaxFinancialStatisticsDto', [])  # 企业财报信息分析
            ],
            'JuTiProductYewu': [  # 主营业务分析（非表格）
                {
                    "las12mSalAmtInclTaxRank2Gdsnm": items.get('las12mSalAmtInclTaxRank2Gdsnm', ''),
                    # 近12个月销售金额rank2商品名称
                }
                for items in itemP.get('productModuleDtos', [])
            ],
            ""
            'modelBeCurrentProcessingFieldTableTaxDTO': {
                "las6mBusInc": item.get("modelBeCurrentProcessingFieldTableTaxDTO", {}).get('las6mBusInc', 0),
                # 近6个月主营业务收入
            }
        }
    }

    return rattingOtherInformation


# 企业综合评级信息(企业全景)
def get_company_rating(companyCode, orderNo, userId):
    request_interface_name = ("https://api.wfq2020.com/mini-program-index-api/panoramic_report/report/panoramic_report"
                              "/detail")

    params = {
        "interfaceCode": WeiFengQiConfig.WEIFENGQI_REPORT_INTERFACE_CODE,
        "secretKey": WeiFengQiConfig.WEIFENGQI_REPORT_SECRET_KEY,
        "taxpayer_id": companyCode,
        "order_no": orderNo
    }
    url = f"{request_interface_name}?{urlencode(params)}"
    data = wf_fetch_data(url, companyCode, userId)
    enterprise_analysis = data.get('data', {}).get('enterprise_analysis', {})

    industry_seasonal_info = enterprise_analysis.get('industry_seasonal_info', {})
    company_rating = enterprise_analysis.get('company_rating', {})
    shareholders_stability = enterprise_analysis.get('shareholders_stability', {})
    business_risk = data.get('data', {}).get('business_risk', {})

    enterpriseQualityAnalysis = {  # 企业综合评级信息
        "enterpriseQualityAnalysis": {
            "industrySeasonalInfo": {  # 行业季节性分析
                "quarterData": [  # 行业季度指数
                    {
                        "purSeasonalIndex": qd.get('pur_seasonal_index', 0.0),  # 采购季度指数
                        "saleSeasonalIndex": qd.get('sale_seasonal_index', 0.0),  # 采购季度指数
                        "timePeriod": qd.get('time_period', 0)  # 季度
                    }
                    for qd in industry_seasonal_info.get('quarter_data', [])
                ],
                "isSeasonalIndustry": industry_seasonal_info.get('is_seasonal_industry', False),  # 是否为行业季节性行业
                "hint": industry_seasonal_info.get('hint', ''),  # 分析结果
                "wordList": industry_seasonal_info.get('word_list', []),  # 模块描述
                "industry": industry_seasonal_info.get('industry', ''),  # 企业行业
                "monthData": [  # 行业月度指数
                    {
                        "purSeasonalIndex": md.get('pur_seasonal_index', 0.0),  # 采购月度指数
                        "saleSeasonalIndex": md.get('sale_seasonal_index', 0.0),  # 销售月度指数
                        "timePeriod": md.get('time_period', 0)  # 月度
                    }
                    for md in industry_seasonal_info.get('month_data', [])
                ]
            },
            "companyRating": {  # 企业优质性分析
                "entFundIndex": '欠佳' if 2 <= company_rating.get('ent_fund_index', 0.0) < 2.5 else
                '一般' if 2.5 <= company_rating.get('ent_fund_index', 0.0) < 5 else
                '良好' if 5 <= company_rating.get('ent_fund_index', 0.0) < 7.5 else
                '优秀' if 7.5 <= company_rating.get('ent_fund_index', 0.0) <= 10 else
                '未知',  # 企业基本面指标区间映射值(区间为2-10) 其中2~2.5为欠佳,2.5~5为一般,5~7.5为良好,7.5~10为优秀
                "innoAbilityIndex": '欠佳' if 2 <= company_rating.get('inno_ability_index', 0.0) < 2.5 else
                '一般' if 2.5 <= company_rating.get('inno_ability_index', 0.0) < 5 else
                '良好' if 5 <= company_rating.get('inno_ability_index', 0.0) < 7.5 else
                '优秀' if 7.5 <= company_rating.get('inno_ability_index', 0.0) <= 10 else
                '未知',  # 创新能力指标区间映射值(区间为2-10) 其中2~2.5为欠佳,2.5~5为一般,5~7.5为良好,7.5~10为优秀
                "perfCapaIndex": '欠佳' if 2 <= company_rating.get('perf_capa_index', 0.0) < 2.5 else
                '一般' if 2.5 <= company_rating.get('perf_capa_index', 0.0) < 5 else
                '良好' if 5 <= company_rating.get('perf_capa_index', 0.0) < 7.5 else
                '优秀' if 7.5 <= company_rating.get('perf_capa_index', 0.0) <= 10 else
                '未知',  # 履约能力指标区间映射值(区间为2-10) 其中2~2.5为欠佳,2.5~5为一般,5~7.5为良好,7.5~10为优秀
                "grade": company_rating.get('grade', ''),  # 综合评级
                "levelInfo": [
                    {
                        "level": li.get('level', ''),
                        "text": li.get('text', '')
                    }
                    for li in company_rating.get('level_info', [])
                ],  # 各级别描述
                "tag": company_rating.get('tag', []),  # 企业标签
                "equInvesIndex": '欠佳' if 2 <= company_rating.get('equ_inves_index', 0.0) < 2.5 else
                '一般' if 2.5 <= company_rating.get('equ_inves_index', 0.0) < 5 else
                '良好' if 5 <= company_rating.get('equ_inves_index', 0.0) < 7.5 else
                '优秀' if 7.5 <= company_rating.get('equ_inves_index', 0.0) <= 10 else
                '未知',
                # 股权与投资指标区间映射值(区间为2-10) 其中2~2.5为欠佳,2.5~5为一般,5~7.5为良好,7.5~10为优秀
                "word": company_rating.get('word', "")  # 模块描述
            },
            "shareholdersStability": {  # 股东稳定性分析
                "result": shareholders_stability.get('result', ""),  # 股东稳定性分析结果
                "hint": shareholders_stability.get('hint', ""),  # 分析结果
                "totalScore": shareholders_stability.get('total_score', 0.0),  # 股东稳定性分析总分
                "word": shareholders_stability.get('word', "")  # 模块描述
            }
        },
        "businessRisk": {  # 经营风险
            "clearingInfo": {
                "member": business_risk.get('clearing_info', {}).get('member', ''),  # 清算组成员
                "manager": business_risk.get('clearing_info', {}).get('manager', ''),  # 清算组负责人
            },  # 清算信息
            "equityPledgeInfo": [
                {
                    "regNumber": pledge.get('reg_number', ''),  # 登记编号
                    "pledgor": pledge.get('pledgor', ''),  # 出质人
                    "pledgorNumber": pledge.get('pledgor_number', ''),  # 出质人证照/证件号
                    "equityAmount": pledge.get('equity_amount', 0),  # 出质股权数额(万股)
                    "pledgee": pledge.get('pledgee', ''),  # 质权人
                    "pledgeeNumber": pledge.get('pledgee_number', ''),  # 质权人证照/证件号
                    "putDate": pledge.get('put_date', ''),  # 股权出质设立登记日期
                    "status": pledge.get('status', ''),  # 状态
                }
                for pledge in business_risk.get('equity_pledge_info', {}).get('detail', [])
            ],  # 股权出质
            "chattelMortgageInfo": [
                {
                    "regNo": pledge.get('reg_no', ''),  # 登记编号
                    "regDate": pledge.get('reg_date', ''),  # 登记日期
                    "department": pledge.get('department', ''),  # 登记机关
                    "amount": pledge.get('amount', 0),  # 被担保债权数额(万元)
                    "scope": pledge.get('scope', ''),  # 担保范围
                    "publishDate": pledge.get('publish_date', '')  # 公示日期
                }
                for pledge in business_risk.get('chattel_mortgage_info', {}).get('detail', [])
            ],  # 动产抵押
            "administrativeLicenseInfo": [
                {
                    "docNo": pledge.get('doc_no', ''),  # 行政许可决定文书号
                    "docName": pledge.get('doc_name', ''),  # 行政许可决定文书名称
                    "endDate": pledge.get('end_date', ''),  # 许可截止日期
                    "department": pledge.get('department', ''),  # 许可机关
                    "startDate": pledge.get('start_date', ''),  # 许可决定日期
                    "docContent": pledge.get('doc_content', '')  # 许可内容
                }
                for pledge in business_risk.get('administrative_license_info', {}).get('detail', [])
            ],  # 行政许可
            "administrativePenaltyInfo": [
                {
                    "docNo": pledge.get('doc_no', ''),  # 行政处罚决定文书号
                    "punishDate": pledge.get('punish_date', ''),  # 作出行政处罚决定日期
                    "punishReason": pledge.get('punish_reason', ''),  # 违法行为
                    "punishResult": pledge.get('punish_result', '')  # 行政处罚内容
                }
                for pledge in business_risk.get('administrative_penalty_info', {}).get('detail', [])
            ],  # 行政处罚
            "businessAbnormalitiesInfo": [
                {
                    "date": pledge.get('date', ''),  # 列入日期
                    "reason": pledge.get('reason', ''),  # 列入经营异常名录原因
                    "decisionOffice": pledge.get('decision_office', ''),  # 列入作出决定机关
                    "removeDate": pledge.get('remove_date', ''),  # 移出日期
                    "removeReason": pledge.get('remove_reason', ''),  # 移出经营异常名录原因
                    "removeDepartment": pledge.get('remove_department', '')  # 移出作出决定机关
                }
                for pledge in business_risk.get('business_abnormalities_info', {}).get('detail', [])
            ],  # 经营异常
            "seriousViolationsAndDishonestyInfo": [
                {
                    "inReason": pledge.get('in_reason', ''),  # 列入严重违法失信企业名单（黑名单）原因
                    "inDate": pledge.get('in_date', ''),  # 列入日期
                    "inDepartment": pledge.get('in_department', ''),  # 列入作出决定机关
                    "removeReason": pledge.get('remove_reason', ''),  # 移出严重违法失信企业名单（黑名单）原因
                    "removeDate": pledge.get('remove_date', ''),  # 移出日期
                    "removeDepartment": pledge.get('remove_department', '')  # 移出作出决定机关
                }
                for pledge in business_risk.get('serious_violations_and_dishonesty_info', {}).get('detail', [])
            ]  # 严重违法失信
        }
    }

    return enterpriseQualityAnalysis


def get_or_default(infos, key, default: any = ''):
    try:
        return infos.get(key, default)
    except:
        return default


# 企业价值评估
def get_value_assessment(companyCode, orderNo, userId):
    request_interface_name = (
        "https://api.enterpriseservice.cn/mini-program-index-api/invest_jindiao/report/invest_jindiao_analysis/detail")
    params = {
        "interfaceCode": WeiFengQiConfig.WEIFENGQI_REPORT_INTERFACE_CODE,
        "secretKey": WeiFengQiConfig.WEIFENGQI_REPORT_SECRET_KEY,
        "taxpayer_id": companyCode,
        "order_no": orderNo
    }
    url = f"{request_interface_name}?{urlencode(params)}"

    item = wf_fetch_data(url, companyCode, userId)
    items = item.get("data", {}).get("overview", {})
    zichan = item.get("data", {}).get("financial_situation", {}).get("analysis_of_main_financial_indicators", {}
                                                                     ).get("financial_index", {}).get("info", {})
    zichanriqi = item.get("data", {}).get("financial_situation", {}).get("analysis_of_main_financial_indicators", {}
                                                                         ).get("financial_index", {})
    final = item.get("data", {}).get("financial_situation", {}).get("capital_appropriation_risk", {})
    data = {
        "valueAssessment": {
            "enterpriseValueAssessments": {
                'enterpriseValue': items.get("business_valuation", {}).get("value", 0.0),
            },  # 企业估值
            "enterpriseRiskDisclosure": {  # 风险揭示-评估
                'growthAbility': items.get("risk_assess", {}).get("growth_ability", []),  # 成长能力
                'earningQuality': items.get("risk_assess", {}).get("earning_quality", []),  # 盈利质量
                'enterpriseCredit': items.get("risk_assess", {}).get("enterprise_credit", []),  # 企业信用情况
                'unusualTransaction': [  # 异常交易
                    {
                        "hint": ut.get("hint", ''),  # 提示
                        "hint_words": ut.get("hint_words", ''),  # 提示文字
                    }
                    for ut in items.get("risk_assess", {}).get("unusual_transaction", [])
                ],
                'pledgeOfStockRight': items.get("risk_assess", {}).get("pledge_of_stock_right", [])  # 股权质押
            },
            "fundsOccupancyRisk": {  # 资金占用风险
                "date": final.get("fund_occupation", {}).get("date", []),  # 年份列表
                "info": [  # 数据
                    {
                        "advPaymToOpeCosRatio": {  # 预付账款/营业成本
                            "yearsAgo1": get_or_default(get_or_default(final.get("fund_occupation", {}).get("info", {}),
                                                                       "adv_paym_to_ope_cos_ratio", {}),
                                                        "years_ago_1", 0.0),  # 去年值
                            "yearsAgo2": get_or_default(get_or_default(final.get("fund_occupation", {}).get("info", {}),
                                                                       "adv_paym_to_ope_cos_ratio", {}),
                                                        "years_ago_2", 0.0),  # 前年值
                            "yearsAgo3": get_or_default(get_or_default(final.get("fund_occupation", {}).get("info", {}),
                                                                       "adv_paym_to_ope_cos_ratio", {}),
                                                        "years_ago_3", 0.0),  # 大前年值
                        },
                        "othReceToTotAssRatio": {  # 其他应收账款/总资产
                            "yearsAgo1": get_or_default(get_or_default(final.get("fund_occupation", {}).get("info", {}),
                                                                       "oth_rece_to_tot_ass_ratio", {}),
                                                        "years_ago_1", 0.0),  # 去年值
                            "yearsAgo2": get_or_default(get_or_default(final.get("fund_occupation", {}).get("info", {}),
                                                                       "oth_rece_to_tot_ass_ratio", {}),
                                                        "years_ago_2", 0.0),  # 前年值
                            "yearsAgo3": get_or_default(get_or_default(final.get("fund_occupation", {}).get("info", {}),
                                                                       "oth_rece_to_tot_ass_ratio", {}),
                                                        "years_ago_3", 0.0),  # 大前年值
                        }
                    }
                ],
                "hintList": final.get("fund_occupation", {}).get("hint_list", []),  # 提示
            },
            "financialAnalysis": {
                "date": zichanriqi.get("date", []),
                "hint_list": zichanriqi.get("hint_list", []),
                "growthAbility": {  # 成长能力
                    "growthName": "成长能力",
                    "busIncYoyRate": {
                        "currentYear": zichan.get("roe_yoy_rate", {}).get("current_year", 0),  # 今年值
                        "industryMedian": zichan.get("roe_yoy_rate", {}).get("industry_median", 0),  # 去年行业中位值
                        "yearsAgo1": zichan.get("roe_yoy_rate", {}).get("years_ago_1", 0),  # 去年值
                        "yearsAgo2": zichan.get("roe_yoy_rate", {}).get("years_ago_2", 0),  # 前年值
                        "yearsAgo3": zichan.get("roe_yoy_rate", {}).get("years_ago_3", 0)  # 大前年值
                    },  # 销售收入同比增长率
                    "totAssRoyRate": {
                        "totName": "总资产同比增长率（%）",
                        "currentYear": zichan.get("tot_ass_yoy_rate", {}).get("current_year", 0),  # 今年值
                        "industryMedian": zichan.get("tot_ass_yoy_rate", {}).get("industry_median", 0),  # 去年行业中位值
                        "yearsAgo1": zichan.get("tot_ass_yoy_rate", {}).get("years_ago_1", 0),  # 去年值
                        "yearsAgo2": zichan.get("tot_ass_yoy_rate", {}).get("years_ago_2", 0),  # 前年值
                        "yearsAgo3": zichan.get("tot_ass_yoy_rate", {}).get("years_ago_3", 0)  # 大前年值
                    }  # 总资产同比增长率（%）
                },
                "debtCapacity": {  # 偿债能力
                    "netAssetsYoY": {
                        "current_year": zichan.get("roe_yoy_rate", {}).get("current_year", 0),  # 今年值
                        "industry_median": zichan.get("roe_yoy_rate", {}).get("industry_median", 0),  # 去年行业中位值
                        "years_ago_1": zichan.get("roe_yoy_rate", {}).get("years_ago_1", 0),  # 去年值
                        "years_ago_2": zichan.get("roe_yoy_rate", {}).get("years_ago_2", 0),  # 前年值
                        "years_ago_3": zichan.get("roe_yoy_rate", {}).get("years_ago_3", 0)  # 大前年值
                    },  # 净资产同比增长率
                    "assetLiabilityRatio": {
                        "currentYear": zichan.get("alr", {}).get("current_year", 0),  # 今年值
                        "industryMedian": zichan.get("alr", {}).get("industry_median", 0),  # 去年行业中位值
                        "yearsAgo1": zichan.get("alr", {}).get("years_ago_1", 0),  # 去年值
                        "yearsAgo2": zichan.get("alr", {}).get("years_ago_2", 0),  # 前年值
                        "yearsAgo3": zichan.get("alr", {}).get("years_ago_3", 0)  # 大前年值
                    },  # 资产负债率
                    "equityRatio": {
                        "currentYear": zichan.get("equ_rat", {}).get("current_year", 0),  # 今年值
                        "industryMedian": zichan.get("equ_rat", {}).get("industry_median", 0),  # 去年行业中位值
                        "yearsAgo1": zichan.get("equ_rat", {}).get("years_ago_1", 0),  # 去年值
                        "yearsAgo2": zichan.get("equ_rat", {}).get("years_ago_2", 0),  # 前年值
                        "yearsAgo3": zichan.get("equ_rat", {}).get("years_ago_3", 0)  # 大前年值
                    },  # 产权比率
                    "interestCoverageRatio": {
                        "currentYear": zichan.get("int_cov", {}).get("current_year", 0),  # 今年值
                        "industryMedian": zichan.get("int_cov", {}).get("industry_median", 0),  # 去年行业中位值
                        "yearsAgo1": zichan.get("int_cov", {}).get("years_ago_1", 0),  # 去年值
                        "yearsAgo2": zichan.get("int_cov", {}).get("years_ago_2", 0),  # 前年值
                        "yearsAgo3": zichan.get("int_cov", {}).get("years_ago_3", 0)  # 大前年值
                    },  # 利息保障倍数
                    "cashShortTermDebtRatio": {
                        "currentYear": zichan.get("cash_to_debt", {}).get("current_year", 0),  # 今年值
                        "industryMedian": zichan.get("cash_to_debt", {}).get("industry_median", 0),  # 去年行业中位值
                        "yearsAgo1": zichan.get("cash_to_debt", {}).get("years_ago_1", 0),  # 去年值
                        "yearsAgo2": zichan.get("cash_to_debt", {}).get("years_ago_2", 0),  # 前年值
                        "yearsAgo3": zichan.get("cash_to_debt", {}).get("years_ago_3", 0)  # 大前年值
                    },  # 现金短债比 (%)
                    "cashCurrentLiabilitiesRatio": {
                        "currentYear": zichan.get("cash_flow_rat", {}).get("current_year", 0),  # 今年值
                        "industryMedian": zichan.get("cash_flow_rat", {}).get("industry_median", 0),  # 去年行业中位值
                        "yearsAgo1": zichan.get("cash_flow_rat", {}).get("years_ago_1", 0),  # 去年值
                        "yearsAgo2": zichan.get("cash_flow_rat", {}).get("years_ago_2", 0),  # 前年值
                        "yearsAgo3": zichan.get("cash_flow_rat", {}).get("years_ago_3", 0)  # 大前年值
                    },  # 现金流动负债比
                    "currentRatio": {
                        "currentYear": zichan.get("cur_rat", {}).get("current_year", 0),  # 今年值
                        "industryMedian": zichan.get("cur_rat", {}).get("industry_median", 0),  # 去年行业中位值
                        "yearsAgo1": zichan.get("cur_rat", {}).get("years_ago_1", 0),  # 去年值
                        "yearsAgo2": zichan.get("cur_rat", {}).get("years_ago_2", 0),  # 前年值
                        "yearsAgo3": zichan.get("cur_rat", {}).get("years_ago_3", 0)  # 大前年值
                    }  # 流动比率
                },
                "operationalCapacity": {  # 营运能力
                    "accReceTurTimes": {
                        "currentYear": zichan.get("acc_rece_tur_times", {}).get("current_year", 0),  # 今年值
                        "industryMedian": zichan.get("acc_rece_tur_times", {}).get("industry_median", 0),  # 去年行业中位值
                        "yearsAgo1": zichan.get("acc_rece_tur_times", {}).get("years_ago_1", 0),  # 去年值
                        "yearsAgo2": zichan.get("acc_rece_tur_times", {}).get("years_ago_2", 0),  # 前年值
                        "yearsAgo3": zichan.get("acc_rece_tur_times", {}).get("years_ago_3", 0)  # 大前年值
                    },  # 应收账款周转率（次）
                    "totAssTurTimes": {
                        "currentYear": zichan.get("tot_ass_tur_times", {}).get("current_year", 0),  # 今年值
                        "industryMedian": zichan.get("tot_ass_tur_times", {}).get("industry_median", 0),  # 去年行业中位值
                        "yearsAgo1": zichan.get("tot_ass_tur_times", {}).get("years_ago_1", 0),  # 去年值
                        "yearsAgo2": zichan.get("tot_ass_tur_times", {}).get("years_ago_2", 0),  # 前年值
                        "yearsAgo3": zichan.get("tot_ass_tur_times", {}).get("years_ago_3", 0)  # 大前年值
                    },  # 总资产周转率（次）
                    "stocksTurTimes": {  # 存货周转率（次）
                        "currentYear": zichan.get("stocks_tur_times", {}).get("current_year", 0),  # 今年值
                        "industryMedian": zichan.get("stocks_tur_times", {}).get("industry_median", 0),  # 去年行业中位值
                        "yearsAgo1": zichan.get("stocks_tur_times", {}).get("years_ago_1", 0),  # 去年值
                        "yearsAgo2": zichan.get("stocks_tur_times", {}).get("years_ago_2", 0),  # 前年值
                        "yearsAgo3": zichan.get("stocks_tur_times", {}).get("years_ago_3", 0)  # 大前年值
                    }
                },
                "profitability": {  # 盈利能力
                    "grossProfitMargin": {
                        "currentYear": zichan.get("gpm", {}).get("current_year", 0),  # 今年值
                        "industryMedian": zichan.get("gpm", {}).get("industry_median", 0),  # 去年行业中位值
                        "yearsAgo1": zichan.get("gpm", {}).get("years_ago_1", 0),  # 去年值
                        "yearsAgo2": zichan.get("gpm", {}).get("years_ago_2", 0),  # 前年值
                        "yearsAgo3": zichan.get("gpm", {}).get("years_ago_3", 0)  # 大前年值
                    },  # 毛利率 (%)
                    "sellingExpensesRatio": {
                        "currentYear": zichan.get("ser", {}).get("current_year", 0),  # 今年值
                        "industryMedian": zichan.get("ser", {}).get("industry_median", 0),  # 去年行业中位值
                        "yearsAgo1": zichan.get("ser", {}).get("years_ago_1", 0),  # 去年值
                        "yearsAgo2": zichan.get("ser", {}).get("years_ago_2", 0),  # 前年值
                        "yearsAgo3": zichan.get("ser", {}).get("years_ago_3", 0)  # 大前年值
                    },  # 销售费用率 (%)
                    "financialExpensesRatio": {
                        "currentYear": zichan.get("fer", {}).get("current_year", 0),  # 今年值
                        "industryMedian": zichan.get("fer", {}).get("industry_median", 0),  # 去年行业中位值
                        "yearsAgo1": zichan.get("fer", {}).get("years_ago_1", 0),  # 去年值
                        "yearsAgo2": zichan.get("fer", {}).get("years_ago_2", 0),  # 前年值
                        "yearsAgo3": zichan.get("fer", {}).get("years_ago_3", 0)  # 大前年值
                    },  # 财务费用率 (%)
                    "administrativeExpensesRatio": {
                        "currentYear": zichan.get("mer", {}).get("current_year", 0),  # 今年值
                        "industryMedian": zichan.get("mer", {}).get("industry_median", 0),  # 去年行业中位值
                        "yearsAgo1": zichan.get("mer", {}).get("years_ago_1", 0),  # 去年值
                        "yearsAgo2": zichan.get("mer", {}).get("years_ago_2", 0),  # 前年值
                        "yearsAgo3": zichan.get("mer", {}).get("years_ago_3", 0)  # 大前年值
                    },  # 管理费用率 (%)
                    "returnOnEquity": {
                        "currentYear": zichan.get("ey_roe", {}).get("current_year", 0),  # 今年值
                        "industryMedian": zichan.get("ey_roe", {}).get("industry_median", 0),  # 去年行业中位值
                        "yearsAgo1": zichan.get("ey_roe", {}).get("years_ago_1", 0),  # 去年值
                        "yearsAgo2": zichan.get("ey_roe", {}).get("years_ago_2", 0),  # 前年值
                        "yearsAgo3": zichan.get("ey_roe", {}).get("years_ago_3", 0)  # 大前年值
                    },  # 权益净利率 (%)
                    "netProfitMargin": {
                        "currentYear": zichan.get("npm", {}).get("current_year", 0),  # 今年值
                        "industryMedian": zichan.get("npm", {}).get("industry_median", 0),  # 去年行业中位值
                        "yearsAgo1": zichan.get("npm", {}).get("years_ago_1", 0),  # 去年值
                        "yearsAgo2": zichan.get("npm", {}).get("years_ago_2", 0),  # 前年值
                        "yearsAgo3": zichan.get("npm", {}).get("years_ago_3", 0)  # 大前年值
                    },  # 营业净利率 (%)
                    "returnOnTotalAssets": {
                        "currentYear": zichan.get("ey_roa", {}).get("current_year", 0),  # 今年值
                        "industryMedian": zichan.get("ey_roa", {}).get("industry_median", 0),  # 去年行业中位值
                        "yearsAgo1": zichan.get("ey_roa", {}).get("years_ago_1", 0),  # 去年值
                        "yearsAgo2": zichan.get("ey_roa", {}).get("years_ago_2", 0),  # 前年值
                        "yearsAgo3": zichan.get("ey_roa", {}).get("years_ago_3", 0)  # 大前年值
                    },  # 总资产净利率 (%)
                },
            }
        }
    }

    return data


# 税务风险报告
def get_tax_risk_report(companyCode, orderNo, userId):
    request_interface_name = (
        "https://api.enterpriseservice.cn/mini-program-index-api/ai_tax/report/tax_risk_v2/pdf_detail")

    params = {
        "interfaceCode": WeiFengQiConfig.WEIFENGQI_REPORT_INTERFACE_CODE,
        "secretKey": WeiFengQiConfig.WEIFENGQI_REPORT_SECRET_KEY,
        "taxpayer_id": companyCode,
        "order_no": orderNo
    }
    url = f"{request_interface_name}?{urlencode(params)}"
    data = wf_fetch_data(url, companyCode, userId)
    item = data.get("data", {}).get("overview", {})
    taxRiskAnalysis = {
        "taxRiskAnalysis": {  # 税务风险分析
            "overview": {  # 风险项
                "gradeCount": {  # 风险等级数量
                    "highRisk": item.get("grade_count", {}).get("高风险", 0),  # 高风险数量
                    "mediumRisk": item.get("grade_count", {}).get("中风险", 0),  # 中风险数量
                    "lowRisk": item.get("grade_count", {}).get("低风险", 0)  # 低风险数量
                },
                "riskAssess": [  # 风险评级
                    {
                        "grade": risk.get("grade", ''),  # 风险等级
                        "firstRisk": risk.get("first_risk", ''),  # 一级风险
                        "secondRisk": risk.get("second_risk", '')  # 二级风险
                    }
                    for risk in item.get("risk_assess", [])
                ],
                "allRiskScan": [  # 风险项映射
                    {
                        "result": scan.get("result", ''),  # 风险结果
                        "backEndFieldName": scan.get("back_end_field_name", ''),  # 后端字段名
                        "frontEndFieldName": scan.get("front_end_field_name", '')  # 前端字段名
                    }
                    for scan in item.get("all_risk_scan", [])
                ],
                "overviewHint": item.get("overview_hint", '')  # 风险概要
            }
        }
    }

    return taxRiskAnalysis


# 经营参谋报告(大客户流失风险/供应商集中风险/产品/服务质量风险)
def get_business_consultancy(companyCode, orderNo, userId):
    request_interface_name = (
        "https://api.enterpriseservice.cn/mini-program-index-api/business_strategy/report/business_strategy_analysis"
        "/detail")

    params = {
        "interfaceCode": WeiFengQiConfig.WEIFENGQI_REPORT_INTERFACE_CODE,
        "secretKey": WeiFengQiConfig.WEIFENGQI_REPORT_SECRET_KEY,
        "taxpayer_id": companyCode,
        "order_no": orderNo
    }
    url = f"{request_interface_name}?{urlencode(params)}"
    data = wf_fetch_data(url, companyCode, userId)
    item = data.get("data", {}).get("operation_analysis", {})
    businessConsultancy = {
        "businessConsultancy": {  # 经营分析
            "customerChurnInfo": {  # 大客户流失风险
                "infoList": [  # 客户流式风险信息
                    {
                        "year": info.get("year", ''),  # 年份
                        "bigCusNumber": info.get("big_cus_number", 0),  # 大客户数量
                        "bigCusLossNumber": info.get("big_cus_loss_number", 0),  # 当年大客户流失数量
                        "bigCusLossRateNumber": info.get("big_cus_loss_rate_number", 0),  # 大客户流失率
                        "cusValInvAmt": info.get("cus_val_inv_amt", 0),  # 价值投资金额
                        "cusValInvLossAmt": info.get("cus_val_inv_loss_amt", 0),  # 当年价值投资金额
                        "cusAmtLostRate": info.get("cus_amt_lost_rate", 0)  # 价值投资金额丢失率
                    }
                    for info in item.get("customer_churn_info", {}).get("info_list", [])
                ],
                "riskAssess": [  # 风险提示
                    {
                        "fistHint": risk.get("fist_hint", ''),  # 提示文字
                        "advice": risk.get("advice", ''),  # 建议
                        "isPrompt": risk.get("is_prompt", False)  # 是否是风险
                    }
                    for risk in item.get("customer_churn_info", {}).get("risk_assess", [])
                ],
            },
            "productQualityInfo": {  # 近4年主营产品/服务质量分析
                "infoList": [  # 近4年主营产品/服务质量分析信息列表
                    {
                        "goodType": info.get("good_type", ''),  # 商品品类
                        "good": info.get("good", ''),  # 商品名称
                        "amt": info.get("amt", 0),  # 红冲作废金额金额
                        "rate": info.get("rate", 0)  # 红冲作废率
                    }
                    for info in item.get("product_quality_info", {}).get("info_list", [])
                ],
                "riskAssess": [  # 风险提示
                    {
                        "firstHint": risk.get("first_hint", ''),  # 提示文字
                        "advice": risk.get("advice", ''),  # 建议文字
                        "isPrompt": risk.get("is_prompt", False)  # 是否是风险
                    }
                    for risk in item.get("product_quality_info", {}).get("risk_assess", [])
                ],
            },
            "supplierConcentrationInfo": {  # 供应商集中度分析
                "infoList": [  # 供应商集中度分析信息列表
                    {
                        "year": info.get("year", ''),  # 年份
                        "sullierNum": info.get("sullier_num", 0),  # 供应商数量
                        "top50Num": info.get("top50_num", 0),  # 前50%采购额供应商数量
                        "top70Num": info.get("top70_num", 0),  # 前70%采购额供应商数量
                        "top90Num": info.get("top90_num", 0)  # 前90%采购额供应商数量
                    }
                    for info in item.get("supplier_concentration_info", {}).get("info_list", [])
                ],
                "riskAssess": [  # 风险提示
                    {
                        "firstHint": risk.get("first_hint", 0),  # 提示文字
                        "advice": risk.get("advice", 0),  # 建议文字
                        "isPrompt": risk.get("is_prompt", False)  # 是否是风险
                    }
                    for risk in item.get("supplier_concentration_info", {}).get("risk_assess", [])
                ],
            }
        }
    }

    return businessConsultancy


# 可匹配优惠政策（财政补贴报告）
def get_fiscal_subsidy(companyCode, orderNo, userId):
    request_interface_name = (
        "https://api.wfq2020.com/mini-program-index-api/fiscal_subsidies/report/fiscal_subsidies_analysic/v2/detail")

    params = {
        "interfaceCode": WeiFengQiConfig.WEIFENGQI_REPORT_INTERFACE_CODE,
        "secretKey": WeiFengQiConfig.WEIFENGQI_REPORT_SECRET_KEY,
        "taxpayer_id": companyCode,
        "order_no": orderNo
    }
    url = f"{request_interface_name}?{urlencode(params)}"
    data = wf_fetch_data(url, companyCode, userId)
    # 提取数据
    extracted_data = {
        "fiscalSubsidy": {
            "supportPolicy": [  # 扶持政策
                {
                    "endDate": sp.get("end_date", ''),  # 政策结束日期
                    "policyType": sp.get("policy_type", ''),  # 政策类型
                    "projectId": sp.get("project_id", ''),  # 政策ID
                    "documents": [  # 政策依据
                        {
                            "name": doc.get("name", ''),  # 政策依据名称
                            "link": doc.get("link", '')  # 政策依据链接
                        } for doc in sp.get("documents", [])
                    ],
                    "policyObject": sp.get("policy_object", ''),  # 政策对象
                    "policyCondition": sp.get("policy_condition", ''),  # 政策条件
                    "beginDate": sp.get("begin_date", ''),  # 政策开始日期
                    "policySupport": sp.get("policy_support", ''),  # 政策内容
                    "policyHint": sp.get("policy_hint", ''),  # 政策关键字
                    "title": sp.get("title", '')  # 政策标题
                } for sp in data.get("data", {}).get("support_policy", [])
            ],
            "specializationPolicy": [  # 专精特新政策
                {
                    "endDate": sp.get("end_date", ''),  # 政策结束日期
                    "result": [  # 政策结果
                        {
                            "hint": res.get("hint", ''),  # 结果提示
                            "status": res.get("status", 0)  # 结果状态
                        } for res in sp.get("result", [])
                    ],
                    "policyType": sp.get("policy_type", ''),  # 政策类型
                    "projectId": sp.get("project_id", ''),  # 政策ID
                    "documents": [  # 政策依据
                        {
                            "name": doc.get("name", ''),  # 政策依据名称
                            "link": doc.get("link", '')  # 政策依据链接
                        } for doc in sp.get("documents", [])
                    ],
                    "policyObject": sp.get("policy_object", ''),  # 政策对象
                    "policyCondition": sp.get("policy_condition", ''),  # 政策条件
                    "beginDate": sp.get("begin_date", ''),  # 政策开始日期
                    "policySupport": sp.get("policy_support", ''),  # 政策内容
                    "policyHint": sp.get("policy_hint", ''),  # 政策关键字
                    "title": sp.get("title", '')  # 政策标题
                } for sp in data.get("data", {}).get("specialization_policy", [])
            ],
            "supportPolicyAmount": data.get("data", {}).get("support_policy_amount", 0),  # 扶持补贴匹配数
            "highTechPolicy": [  # 高新技术企业认定
                {
                    "endDate": hp.get("end_date", ''),  # 政策结束日期
                    "result": [  # 政策结果
                        {
                            "hint": res.get("hint", ''),  # 结果提示
                            "status": res.get("status", 0)  # 结果状态
                        } for res in hp.get("result", [])
                    ],
                    "policyType": hp.get("policy_type", ''),  # 政策类型
                    "projectId": hp.get("project_id", ''),  # 政策ID
                    "documents": [  # 政策依据
                        {
                            "name": doc.get("name", ''),  # 政策依据名称
                            "link": doc.get("link", '')  # 政策依据链接
                        } for doc in hp.get("documents", [])
                    ],
                    "policyObject": hp.get("policy_object", ''),  # 政策对象
                    "policyCondition": hp.get("policy_condition", ''),  # 政策条件
                    "beginDate": hp.get("begin_date", ''),  # 政策开始日期
                    "policySupport": hp.get("policy_support", ''),  # 政策内容
                    "policyHint": hp.get("policy_hint", ''),  # 政策关键字
                    "title": hp.get("title", ''),  # 政策标题
                    "intellectualProperty": {  # 知识产权
                        "trademarkNum": hp.get("intellectual_property", {}).get("trademark_num", 0),  # 有效商标
                        "copyrightNum": hp.get("intellectual_property", {}).get("copyright_num", 0),  # 软件著作权
                        "patentNum": hp.get("intellectual_property", {}).get("patent_num", 0)  # 有效专利
                    }
                } for hp in data.get("data", {}).get("high_tech_policy", [])
            ],
            "companyName": data.get("data", {}).get("company_name", ''),  # 公司名称
            "taxpayerId": data.get("data", {}).get("taxpayer_id", ''),  # 公司税务号
            "taxPolicyAmount": data.get("data", {}).get("tax_policy_amount", 0),  # 税收优惠匹配数
            "subsidyAmount": data.get("data", {}).get("subsidy_amount", 0),  # 补贴金额（万元）
            "highTechPolicyAmount": data.get("data", {}).get("high_tech_policy_amount", 0),  # 高新技术企业认定匹配数
            "taxPolicy": [  # 税收优惠
                {
                    "endDate": tp.get("end_date", ''),  # 政策结束日期
                    "policyType": tp.get("policy_type", ''),  # 政策类型
                    "projectId": tp.get("project_id", ''),  # 政策id
                    "documents": [  # 政策依据
                        {
                            "name": doc.get("name", ''),  # 政策依据名称
                            "link": doc.get("link", '')  # 政策依据链接
                        } for doc in tp.get("documents", [])
                    ],
                    "policyObject": tp.get("policy_object", ''),  # 政策对象
                    "policyCondition": tp.get("policy_condition", ''),  # 政策条件
                    "beginDate": tp.get("begin_date", ''),  # 政策开始日期
                    "policySupport": tp.get("policy_support", ''),  # 政策内容
                    "policyHint": tp.get("policy_hint", ''),  # 政策关键字
                    "title": tp.get("title", '')  # 政策标题
                } for tp in data.get("data", {}).get("tax_policy", [])
            ],
            "specialization_policy_amount": data.get("data", {}).get("specialization_policy_amount", 0)  # 专精特新匹配数
        }
    }

    return extracted_data


# 企业基本信息加表格 无需授权 变更信息企业历史沿革
def get_business_analysis_WEIFENGQI(companyName, companyCode, userId):
    urls = "https://api.wfq2020.com/wuneng-web-api/v2/api/qxb/forward"

    param1 = {
        "keyword": companyName,
    }
    response1 = write_fetch_post(urls, param1, "api-1140", companyCode, userId)
    items1 = response1.get('data', {})

    param2 = {
        "name": companyName,  # 实际控制人
    }

    response2 = write_fetch_post(urls, param2, "api-1026", companyCode, userId)
    items2 = response2.get('data', {})

    param3 = {
        "keyword": companyName,  # 实际管理者
    }

    response3 = write_fetch_post(urls, param3, "api-1020", companyCode, userId)
    items3 = response3.get('data', {})

    param4 = {
        "keyword": companyName,  # 经营相关，核准日期
    }
    response4 = write_fetch_post(urls, param4, "api-1038", companyCode, userId)
    items4 = response4.get('data', {})
    current_year = datetime.now().year

    # 计算主营业务经营期限
    start_date = items4.get('startDate', '')
    if start_date and start_date != '-':
        start_year = datetime.strptime(start_date, "%Y-%m-%d").year
        main_business_period = current_year - start_year
    else:
        main_business_period = ''

    request_interface_name = (
        "https://api.enterpriseservice.cn/mini-program-index-api/third_info/company_info")

    params = {
        "interfaceCode": WeiFengQiConfig.WEIFENGQI_REPORT_INTERFACE_CODE,
        "secretKey": WeiFengQiConfig.WEIFENGQI_REPORT_SECRET_KEY,
        "company_name": companyName  # 必须是公司名称
    }
    url = f"{request_interface_name}?{urlencode(params)}"
    data = wf_fetch_data(url, companyCode, userId)
    items = data.get('data', {}).get('data', {})

    basicInfo = {
        "basicInfo": {
            'companyName': items.get("company_info", {}).get('name', ''),
            'establishmentDate': items.get("company_info", {}).get('start_date', ''),
            'registeredCapital': items.get("company_info", {}).get('regist_capi', ''),
            'paidInCapital': items.get("company_info", {}).get('rec_cap', ''),
            'legalRepresentative': items.get("company_info", {}).get('oper_name', ''),
            'shareHolders': [
                {
                    "shareHolder": shareholder.get('stock_name', ''),
                    "percentage": shareholder.get('stock_percent', 0),
                }
                for shareholder in items.get('shareholder_info', [])
            ],
            'registeredAddress': items.get("company_info", {}).get('address', ''),
            "mainBusiness": items1.get('items', [])[0].get('fareScope', '')
            if items1.get('items') and len(items1.get('items', [])) > 0
            else '',  # 增加列表判空,  # 主营业务
            "businessLicenseExpiry": items.get('team_end', ''),  # 营业执照过期时间
            "registrationAddress": items1.get('items', [])[0].get('address', '')
            if items1.get('items') and len(items1.get('items', [])) > 0
            else '',  # 增加列表判空,  # 企业通信地址
            "annualInspectionDate": items4.get('checkDate', ''),  # 年审时间
            "businessScope": items.get("company_info", {}).get('scope', ''),  # 经营范围
            "actualMainBusiness": items.get("company_info", {}).get('industry_name', ''),  # 实际主营业务
            "mainBusinessPeriod": main_business_period,  # 主营业务经营期限
            "mainBusinessChanges": len(items.get('eci_change_info', [])),  # 主营业务变更次数
            "mainBusinessChangeItems": [
                {
                    "changeItem": change.get('project_name_std', ''),
                    "createTime": change.get('project_name', ''),
                    "contentBefore": change.get('before_info', []),
                    "contentAfter": change.get('after_info', []),
                    "changeTime": change.get('change_date', '')
                }
                for change in items.get('eci_change_info', [])  # 主营业务变更项目
            ],
            "actualControllerPerson": items2.get("entityName", ''),  # 实际控制人
            "actualManager": [
                {
                    "name": item.get('beneficiary', '')
                }
                for item in items3.get("items", [])
            ]
        }
    }
    return basicInfo


# 资质证书
def get_accreditation(token, companyCode, userId):
    request_interface_name = "http://open.api.tianyancha.com/services/open/m/certificate/2.0"
    url = f"{request_interface_name}?name={companyCode}"
    data = fetch_data(url, token, companyCode, userId)
    result = data.get('result', {})
    items = result.get('items', [])

    certificate_info = {
        "certificateList": [
            {
                "certificateNumber": item.get('certNo', ''),
                "UUID": item.get('id', ''),
                "certificateType": item.get('certificateName', ''),
                "issueDate": item.get('startDate', ''),
                "expiryDate": item.get('endDate', ''),
                "details": [
                    {
                        "content": detail.get('content', ''),
                        "title": detail.get('title', '')
                    }
                    for detail in item.get('detail', [])
                ]
            }
            for item in items  # 遍历 items 列表
        ]
    }

    return certificate_info


# 获取企业资质信息 微风企  不需要授权
# def get_accreditation_WeiFengQi(companyName, companyCode, userId):
#     request_interface_name = (
#         "https://api.enterpriseservice.cn/mini-program-index-api/third_info/qualification_info")
#
#     params = {
#         "interfaceCode": WeiFengQiConfig.WEIFENGQI_REPORT_INTERFACE_CODE,
#         "secretKey": WeiFengQiConfig.WEIFENGQI_REPORT_SECRET_KEY,
#         "company_name": companyName  # 必须是公司名称
#     }
#     url = f"{request_interface_name}?{urlencode(params)}"
#     data = wf_fetch_data(url, companyCode, userId)
#     items = data.get('data', {}).get('data', [])
#
#     certificate_infos = {
#         "certificateList": [
#             {
#                 "certificateNumber": item.get('cert_no', ''),
#                 "UUID": '',
#                 "certificateType": item.get('cert_type', ''),
#                 "issueDate": item.get('start_date', ''),
#                 "expiryDate": item.get('end_date', ''),
#                 "details": [
#                     {
#                         "content": detail.get('content', ''),
#                         "title": detail.get('title', '')
#                     }
#                     for detail in (item.get('detail', []) if item.get('detail', []) not in (None, 'null') else [])
#                 ]
#             }
#             for item in items  # 遍历 items 列表
#         ]
#     }
#
#     return certificate_infos


# 上市公司
def get_isListes(token, companyCode, userId):
    request_interface_name = "http://open.api.tianyancha.com/services/open/stock/list"
    url = f"{request_interface_name}?keyword={companyCode}"
    data = fetch_data(url, token, companyCode, userId)
    listingStatusRecord = {
        "isListed": [
            {
                "listingStatus": item.get('listingStatus', '')
            }
            for item in data.get('result', {}).get('items', [])  # 遍历 items 列表
        ]
    }

    return listingStatusRecord


# 变更信息
def get_change(token, companyCode, userId):
    request_interface_name = "http://open.api.tianyancha.com/services/open/ic/changeinfo/2.0"
    url = f"{request_interface_name}?keyword={companyCode}"
    data = fetch_data(url, token, companyCode, userId)

    changRecord = {
        "changeTotal": data.get('result', {}).get('total', '0'),
        "changeInfoList": [
            {
                "changeItem": changeInfo.get('changeItem', ''),
                "createTime": changeInfo.get('createTime', ''),
                "contentBefore": changeInfo.get('contentBefore', ''),
                "contentAfter": changeInfo.get('contentAfter', ''),
                "changeTime": changeInfo.get('changeTime', '')
            }
            for changeInfo in data.get('result', {}).get('items', [])  # 遍历 items 列表
        ]
    }

    return {"historicalChangesMarketPosition": changRecord}


# 主要子公司信息(表格)
def get_subsidiary_info(companyName, companyCode, userId):
    urls = "https://api.wfq2020.com/wuneng-web-api/v2/api/qxb/forward"
    param1 = {
        "keyword": companyName,
    }
    response1 = write_fetch_post(urls, param1, "api-1140", companyCode, userId)
    item = response1.get('data', {})
    # 提取所有的 investItems
    invest_items = []
    for sub_item in item.get('items', []):
        invest_items.extend(sub_item.get('investItems', []))

    mainSubsidiaryInfo = {
        "mainSubsidiaryInfo": [
            {
                'subsidiaryName': items.get('investName', ''),
                'equityRatio': items.get('investPercent', ''),
                'contributionForm': items.get("investCapi", ''),
                'mainBusiness': ''
            }
            for items in invest_items
        ]
    }

    return mainSubsidiaryInfo


# 股权融资情况(不需要授权)
def get_equity_financings(companyName, companyCode, userId):
    request_interface_name = (
        "https://api.enterpriseservice.cn/mini-program-index-api/third_info/company_financing")

    params = {
        "interfaceCode": WeiFengQiConfig.WEIFENGQI_REPORT_INTERFACE_CODE,
        "secretKey": WeiFengQiConfig.WEIFENGQI_REPORT_SECRET_KEY,
        "company_name": companyName
    }
    url = f"{request_interface_name}?{urlencode(params)}"
    data = wf_fetch_data(url, companyCode, userId)
    item = data.get('data', {})
    invest_items = []
    for sub_item in item.get('data', []):
        invest_items.extend(sub_item.get('financing_list', []))
    equityFinancingInfo = {
        "equityFinancingInfo": [
            {
                "round": items.get('financing_round', ''),  # 融资轮次
                "financingAmount": items.get('financing_amount', ''),  # 融资金额，单位：人民币
                "currency": '币种',  # 融资金额，单位：人民币
                "valuation": '',
                "investors": items.get('investors', []),  # 投资方
                "financingDate": "未公布",
                "news": [
                    {
                        "title": news.get('title', ''),  # 融资新闻
                        "url": news.get('content', '')  # 融资链接
                    }
                    for news in items.get('news', [])
                ],
                "companyShortName": items.get('company_short_name', ''),  # 公司简称
                "companyDesc": items.get('company_desc', ''),  # 公司简介
                "status": items.get('status', ''),  # 运营状态
                "website": items.get('website', ''),  # 网站
            }
            for items in invest_items
        ]
    }

    return equityFinancingInfo


# 企业尽调报告 # 上游前十大供应商及客户信息(表格授权) 下游前十大销售商及客户信息(表格授权) / 征信查询情况
# 三大报表
def get_top_supplier_bottom_customers_info(companyCode, orderNo, userId):
    request_interface_name = ("https://api.enterpriseservice.cn/mini-program-index-api/jindiao/report"
                              "/jindiao_company_analysis/detail")

    params = {
        "interfaceCode": WeiFengQiConfig.WEIFENGQI_REPORT_INTERFACE_CODE,
        "secretKey": WeiFengQiConfig.WEIFENGQI_REPORT_SECRET_KEY,
        "taxpayer_id": companyCode,
        "order_no": orderNo
    }
    url = f"{request_interface_name}?{urlencode(params)}"
    datas = wf_fetch_data(url, companyCode, userId)
    item = datas.get('data', {})

    last_three_years_financial_statements = item.get('finance_info', {}).get('last_three_years_financial_statements',
                                                                             {})  # 三大报表
    # 提取资产负债表数据
    asset_liability_data = last_three_years_financial_statements.get('balance_sheet', {}).get('info_list', [])
    # 提取利润表数据
    income_statement_data = last_three_years_financial_statements.get('income_statement', {}).get('info_list', [])
    # 提取现金流量表数据
    cash_flow_statement_data = last_three_years_financial_statements.get('cash_flow_statement', {}).get('info_list', [])

    # 创建字典来存储按年份合并的数据
    merged_data = {}

    # 处理资产负债表数据
    for item in asset_liability_data:
        year = item.get("year", "")
        if year not in merged_data:
            merged_data[year] = {}
        merged_data[year].update({
            'currencyFunds': item.get("hbzj_qm", {}).get("amount", 0),  # 货币资金
            'inventory': item.get("ch_qm", {}).get("amount", 0),  # 存货
            'accountsReceivable': item.get("yszk_qm", {}).get("amount", 0),  # 应收账款
            'otherReceivables': item.get("qtysk_qm", {}).get("amount", 0),  # 其他应收款
            'prepayments': item.get("yfkx_qm", {}).get("amount", 0),  # 预付款项
            'longTermInvestments': item.get("cqgqtz_qm", {}).get("amount", 0),  # 长期投资
            'fixedAssets': item.get("gdzc_qm", {}).get("amount", 0),  # 固定资产
            'constructionInProgress': item.get("zjgc_qm", {}).get("amount", 0),  # 在建工程
            'intangibleAssets': item.get("zczj_qm", {}).get("amount", 0),  # 无形资产
            'shortTermBorrowings': item.get("dqjk_qm", {}).get("amount", 0),  # 短期借款
            'accountsPayable': item.get("ysfzk_qm", {}).get("amount", 0),  # 应付账款
            'advancesFromCustomers': item.get("yskx_qm", {}).get("amount", 0),  # 预收账款
            'wagesPayable': item.get("yjsf_qm", {}).get("amount", 0),  # 应付工资
        })

    # 处理利润表数据
    for item in income_statement_data:
        year = item.get("year", "")
        if year not in merged_data:
            merged_data[year] = {}
        merged_data[year].update({
            'operatingRevenue': item.get("yysr_lj", {}).get("amount", 0),  # 营业收入
            'otherOperatingIncome': item.get("yywsr_lj", {}).get("amount", 0),  # 其他业务收入
            'operatingCosts': item.get("yycb_lj", {}).get("amount", 0),  # 营业成本
            'otherOperatingCosts': item.get("glfy_lj", {}).get("amount", 0),  # 其他业务成本
            'totalSellingExpenses': item.get("yywzc_lj", {}).get("amount", 0),  # 销售费用总额
            'totalAdministrativeExpenses': item.get("glfy_lj", {}).get("amount", 0),  # 管理费用总额
            'totalRdExpenses': item.get("yjsf_lj", {}).get("amount", 0),  # 研发费用总额
            'operatingIncome': item.get("yysr_lj", {}).get("amount", 0),  # 营业收入
            'costOfGoodsSold': item.get("yycb_lj", {}).get("amount", 0),  # 营业成本
            'taxesAndSurcharges': item.get("yjsf_lj", {}).get("amount", 0),  # 税金及附加
            'financialExpenses': item.get("cwfy_lj", {}).get("amount", 0),  # 财务费用
            'incomeTaxExpense': item.get("sdse_lj", {}).get("amount", 0),  # 所得税费用
        })

    # 处理现金流量表数据
    for item in cash_flow_statement_data:
        year = item.get("year", "")
        if year not in merged_data:
            merged_data[year] = {}
        merged_data[year].update({
            'netCashFlowFromOperatingActivities': item.get('jyhdcsdxjllje_bnlj', {}).get("amount", 0),  # 经营活动产生的现金流量净额
            'netCashFlowFromInvestingActivities': item.get('tzhdcsdxjllje_bnlj', {}).get("amount", 0),  # 投资活动产生的现金流量净额
            'netCashFlowFromFinancingActivities': item.get('czhdcsdxjllje_bnlj', {}).get("amount", 0),  # 筹资活动产生的现金流量净额
        })

    for year, data in merged_data.items():
        data.update({
            'totalAssets': (
                    (data.get('currencyFunds') or 0) + (data.get('inventory') or 0) + (
                    data.get('accountsReceivable') or 0) +
                    (data.get('otherReceivables') or 0) + (data.get('prepayments') or 0) + (
                            data.get('longTermInvestments') or 0) +
                    (data.get('fixedAssets') or 0) + (data.get('constructionInProgress') or 0) + (
                            data.get('intangibleAssets') or 0)
            ),  # 总资产
            'netAssets': (
                    (data.get('totalAssets') or 0) - (data.get('shortTermBorrowings') or 0) - (
                    data.get('accountsPayable') or 0) -
                    (data.get('advancesFromCustomers') or 0) - (data.get('wagesPayable') or 0) - (
                            data.get('financialExpenses') or 0)
            ),  # 净资产
            'grossProfitMargin': (
                ((data.get('operatingIncome') or 0) - (data.get('costOfGoodsSold') or 0)) / (
                        data.get('operatingIncome') or 1)
                if (data.get('operatingIncome') or 0) != 0 else 0
            ),  # 销售毛利率
            'assetLiabilityRatio': (
                (data.get('shortTermBorrowings') or 0) / (data.get('totalAssets') or 1)
                if (data.get('totalAssets') or 0) != 0 else 0
            ),  # 资产负债率
            'currentRatio': (
                ((data.get('currencyFunds') or 0) + (data.get('inventory') or 0) + (
                        data.get('accountsReceivable') or 0) +
                 (data.get('otherReceivables') or 0)) / (
                        (data.get('shortTermBorrowings') or 0) + (data.get('accountsPayable') or 0) +
                        (data.get('advancesFromCustomers') or 0)
                )
                if ((data.get('shortTermBorrowings') or 0) + (data.get('accountsPayable') or 0) +
                    (data.get('advancesFromCustomers') or 0)) != 0 else 0
            ),  # 流动比率
            'quickRatio': (
                ((data.get('currencyFunds') or 0) + (data.get('accountsReceivable') or 0)) / (
                        (data.get('shortTermBorrowings') or 0) + (data.get('accountsPayable') or 0) +
                        (data.get('advancesFromCustomers') or 0)
                )
                if ((data.get('shortTermBorrowings') or 0) + (data.get('accountsPayable') or 0) +
                    (data.get('advancesFromCustomers') or 0)) != 0 else 0
            ),  # 速动比率
            'inventoryTurnoverRatio': (
                (data.get('operatingRevenue') or 0) / (data.get('inventory') or 1)
                if (data.get('inventory') or 0) != 0 else 0
            ),  # 存货周转率
            'accountsReceivableTurnoverRatio': (
                (data.get('operatingRevenue') or 0) / (data.get('accountsReceivable') or 1)
                if (data.get('accountsReceivable') or 0) != 0 else 0
            ),  # 应收账款周转率
            'retainedEarnings': (
                    (data.get('netAssets') or 0) + (data.get('operatingIncome') or 0) - (
                    data.get('costOfGoodsSold') or 0) -
                    (data.get('totalSellingExpenses') or 0) - (data.get('totalAdministrativeExpenses') or 0) -
                    (data.get('totalRdExpenses') or 0) - (data.get('taxesAndSurcharges') or 0) -
                    (data.get('financialExpenses') or 0) - (data.get('incomeTaxExpense') or 0)
            ),  # 留存收益
            'totalProfit': (
                    (data.get('operatingIncome') or 0) - (data.get('costOfGoodsSold') or 0) -
                    (data.get('totalSellingExpenses') or 0) - (data.get('totalAdministrativeExpenses') or 0) -
                    (data.get('totalRdExpenses') or 0) - (data.get('taxesAndSurcharges') or 0) -
                    (data.get('financialExpenses') or 0)
            ),  # 总利润
            'netProfit': (
                    (data.get('operatingIncome') or 0) - (data.get('costOfGoodsSold') or 0) -
                    (data.get('totalSellingExpenses') or 0) - (data.get('totalAdministrativeExpenses') or 0) -
                    (data.get('totalRdExpenses') or 0) - (data.get('taxesAndSurcharges') or 0) -
                    (data.get('financialExpenses') or 0) - (data.get('incomeTaxExpense') or 0)
            ),  # 净利润
        })

    # 将合并后的数据转换为目标格式
    financial_statement_data = []
    for year, data in merged_data.items():
        financial_statement_data.append({
            'date': year,  # 日期
            'totalAssets': data.get('totalAssets', 0),  # 总资产
            'cashAndCashEquivalents': data.get('currencyFunds', 0),  # 货币资金及现金等价物
            'inventory': data.get('inventory', 0),  # 存货
            'accountsReceivable': data.get('accountsReceivable', 0),  # 应收账款
            'otherReceivables': data.get('otherReceivables', 0),  # 其他应收款
            'prepayments': data.get('prepayments', 0),  # 预付款项
            'longTermInvestments': data.get('longTermInvestments', 0),  # 长期投资
            'fixedAssets': data.get('fixedAssets', 0),  # 固定资产
            'constructionInProgress': data.get('constructionInProgress', 0),  # 在建工程
            'intangibleAssets': data.get('intangibleAssets', 0),  # 无形资产
            'shortTermBorrowings': data.get('shortTermBorrowings', 0),  # 短期借款
            'accountsPayable': data.get('accountsPayable', 0),  # 应付账款
            'otherPayables': data.get('advancesFromCustomers', 0),  # 其他应付款
            'longTermBorrowings': data.get('longTermBorrowings', 0),  # 长期借款
            'retainedEarnings': data.get('retainedEarnings', 0),  # 留存收益
            'netAssets': data.get('netAssets', 0),  # 净资产
            'salesRevenue': data.get('operatingRevenue', 0),  # 销售收入
            'costOfGoodsSold': data.get('costOfGoodsSold', 0),  # 营业成本
            'salesExpenses': data.get('totalSellingExpenses', 0),  # 销售费用
            'administrativeExpenses': data.get('totalAdministrativeExpenses', 0),  # 管理费用
            'researchAndDevelopmentExpenses': data.get('totalRdExpenses', 0),  # 研发费用
            'totalProfit': data.get('totalProfit', 0),  # 总利润
            'netProfit': data.get('netProfit', 0),  # 净利润
            'grossProfitMargin': data.get('grossProfitMargin', 0),  # 销售毛利率
            'operatingCashFlow': data.get('netCashFlowFromOperatingActivities', 0),  # 经营活动产生的现金流量净额
            'investingCashFlow': data.get('netCashFlowFromInvestingActivities', 0),  # 投资活动产生的现金流量净额
            'cashFlow': ((data.get('netCashFlowFromOperatingActivities') or 0) + (data.get(
                'netCashFlowFromInvestingActivities') or 0) + (data.get('netCashFlowFromFinancingActivities') or 0)),
            # 现金及现金等价物净增加额
            'assetLiabilityRatio': data.get('assetLiabilityRatio', 0),  # 资产负债率
            'currentRatio': data.get('currentRatio', 0),  # 流动比率
            'quickRatio': data.get('quickRatio', 0),  # 速动比率
            'inventoryTurnoverRatio': data.get('inventoryTurnoverRatio', 0),  # 存货周转率
            'accountsReceivableTurnoverRatio': data.get('accountsReceivableTurnoverRatio', 0)  # 应收账款周转率
        })

    top_suppliers = datas.get('data', {}).get('supplier_info', {}).get('supplier_info', [])
    product_info = datas.get('data', {}).get('product_info', {}).get('sales_info', [])
    sss = datas.get('data', {}).get('customer_info', {})

    # 创建一个字典来快速查找产品信息
    product_map = {product['name']: product for product in product_info}

    top_ten_suppliers_info = [
        {
            'supplierName': items.get('supplier', {}).get('company_name', ''),
            'cooperationYears': "大于3年",  # 合作年限
            'settlementPeriod': "",  # 结算周期
            'proportion': items.get('amt_proportion', 0),  # 占比
            'futureCooperationDirections': items.get('stability_of_major_supplier', 0),  # 未来合作方向
            "isRelation": items.get('is_related_party', False),  # 是否关联企业
            'totalAmount': items.get('amt_purchase', 0)
        }
        for items in top_suppliers[:10]
    ]

    # 将产品信息插入到每个供应商信息中
    for supplier_info in top_ten_suppliers_info:
        supplier_name = supplier_info['supplierName']
        if supplier_name in product_map:
            product_details = product_map[supplier_name]
            supplier_info['supplyProducts'] = product_details.get('name', '')
            supplier_info['lastYearSupplyNums'] = product_details.get('trade_num', '')

    customer_all_data = {
        "customerAllData": {
            "topTenSuppliersInfo": top_ten_suppliers_info,
            "bottomTenCustomersInfo": [
                {
                    'customerName': items.get('name', {}).get('company_name', ''),
                    'cooperationYears': "大于3年",
                    'settlementPeriod': "",  # 结算周期
                    'salesProducts': '',
                    # 销售产品
                    'lastYearSaleNums': '',  # 上年销售数量
                    'proportion': items.get('amt_proportion', ''),  # 占比
                    'futureCooperationDirections': sss.get('customer_stability', 0),
                    "isRelation": items.get('is_related_party', False),  # 是否关联企业
                    'totalAmount': items.get('amount', {})  # 累计销售金额，单位：人民币
                }
                for items in sss.get('main_customer_info', [])[:10]
            ],
        },
        "judicial_info": {  # 司法相关
            "litigation_record": [  # 诉讼记录
                {
                    "caseCode": item.get('case_no', ''),
                    "trialTime": item.get('publish_date', ''),
                    "caseIdentity": item.get('prosecutor_list', []),  # 公诉人/原告/上诉人/申请人
                    "uuid": '',
                    "trialProcedure": '',
                    "caseReason": item.get('reason', ''),
                    "case_type": item.get("case_type", [""])[0],
                }
            ],
        },
        "assetLiability": [  # 资产负债表
            {
                "date": items.get("year", ''),  # 日期, 可能只有年, 也可能带有月份也有, 例如: 2023年01月 或者 2023年
                "currencyFunds": items.get("hbzj_qm", {}).get("amount", 0),  # 货币资金
                "inventory": items.get("ch_qm", {}).get("amount", 0),  # 存货
                "accountsReceivable": items.get("yszk_qm", {}).get("amount", 0),  # 应收账款
                "otherReceivables": items.get("qtysk_qm", {}).get("amount", 0),  # 其他应收款
                "prepayments": items.get("yfkx_qm", {}).get("amount", 0),  # 预付款项
                "shortTermInvestments": 0,  # 短期投资
                "otherCurrentAssets": 0,  # 其他流动资产
                "longTermInvestments": items.get("cqgqtz_qm", {}).get("amount", 0),  # 长期投资
                "fixedAssets": items.get("gdzc_qm", {}).get("amount", 0),  # 固定资产
                "constructionInProgress": items.get("zjgc_qm", {}).get("amount", 0),  # 在建工程
                "intangibleAssets": items.get("zczj_qm", {}).get("amount", 0),  # 无形资产
                "otherNonCurrentAssets": 0,  # 其他非流动资产
                "shortTermBorrowings": items.get("dqjk_qm", {}).get("amount", 0),  # 短期借款
                "accountsPayable": items.get("yszk_qm", {}).get("amount", 0),  # 应付账款
                "advancesFromCustomers": items.get("yskx_qm", {}).get("amount", 0),  # 预收账款
                "wagesPayable": items.get("yjsf_qm", {}).get("amount", 0)  # 应付工资
            }
            for items in last_three_years_financial_statements.get('balance_sheet', {}).get('info_list', [])
        ],
        "incomeStatement": [  # 利润表
            {
                "date": items.get("year", ''),  # 日期
                "operatingRevenue": items.get("yysr_lj", {}).get("amount", 0),  # 主营业务收入
                "otherOperatingIncome": items.get("yywsr_lj", {}).get("amount", 0),  # 其他业务收入
                "operatingCosts": items.get("yjsf_qm", {}).get("amount", 0),  # 主营业务成本
                "otherOperatingCosts": items.get("glfy_lj", {}).get("amount", 0),  # 其他业务成本
                "totalSellingExpenses": items.get("yywzc_lj", {}).get("amount", 0),  # 销售费用总额
                "totalAdministrativeExpenses": items.get("glfy_lj", {}).get("amount", 0),  # 管理费用总额
                "totalRdExpenses": items.get("yjsf_qm", {}).get("amount", 0),  # 研发费用总额
                "operatingIncome": items.get("yysr_lj", {}).get("amount", 0),  # 营业收入
                "costOfGoodsSold": items.get("yycb_lj", {}).get("amount", 0),  # 营业成本
                "taxesAndSurcharges": items.get("yjsf_qm", {}).get("amount", 0),  # 税金及附加
                "financialExpenses": items.get("cwfy_lj", {}).get("amount", 0),  # 财务费用
                "assetImpairmentLoss": 0,  # 资产减值损失
                "fairValueChangeIncome": 0,  # 公允价值变动收益
                "investmentIncome": 0,  # 投资收益
                "incomeTaxExpense": 0,  # 所得税费用
            }
            for items in last_three_years_financial_statements.get('income_statement', {}).get('info_list', [])
        ],
        "cashFlowStatement": [  # 现金流量表
            {
                "date": item.get('year', ''),
                "netCashFlowFromOperatingActivities": item.get('jyhdcsdxjllje_bnlj', 0),  # 经营活动产生的现金流量净额
                "netCashFlowFromInvestingActivities":
                    item.get('tzhdcsdxjllje_bnlj', 0),  # 投资活动产生的现金流量净额
                "netCashFlowFromFinancingActivities": item.get('czhdcsdxjllje_bnlj', 0),  # 筹资活动产生的现金流量净额
                "averageInventory": 0,  # 平均存货
                "averageAccountsReceivable": 0,  # 平均应收账款
                "costOfSales": 0  # 销售成本
            }
            for item in last_three_years_financial_statements.get('cash_flow_statement', {}).get('info_list', [])
        ],
        "financialStatementData": financial_statement_data
    }
    return customer_all_data


# 征信信息
def getZhengXin(companyName, companyCode, userId):
    data = {
        "zhegnxing": {
            "companyFinancingCreditSchemeConclusion": [
                {
                    "type": "",
                    "name": "",
                    "institution": "",
                    "creditLimit": 0,
                    "balanceAmount": 0,
                    "businessType": "",
                    "releaseDate": "",
                    "currentStatus": ""
                }
            ],
            "personFinancingCreditSchemeConclusion": [
                {
                    "type": "",
                    "name": "",
                    "institution": "",
                    "creditLimit": 0,
                    "balanceAmount": 0,
                    "businessType": "",
                    "releaseDate": "",
                    "currentStatus": ""
                }
            ]
        }
    }
    return data


# 立案查询
def get_filing_check(token, companyCode, userId):
    request_interface_name = "http://open.api.tianyancha.com/services/open/jr/courtRegister/2.0"
    url = f"{request_interface_name}?keyword={companyCode}"
    data = fetch_data(url, token, companyCode, userId)
    items = data.get('result', {}).get('items', [])
    filing_information = {
        "filingInformation": [
            {
                "litigant": item.get('litigant', ''),
                "filingDate": timestamp_to_chinese_date(item.get('filingDate', '')),
                "caseStatus": item.get('caseStatus', ''),
                "source": item.get('source', ''),
                "caseDetails": item.get('content', ''),
                "caseType": item.get('caseType', ''),
                "defendant": item.get('defendant', ''),
                "presidingJudge": item.get('juge', ''),
                "startTime": timestamp_to_chinese_date(item.get('startTime', '')),
                "department": item.get('department', ''),
                "area": item.get('area', ''),
                "plaintiff": item.get('plaintiff', ''),
                "courtAssistant": item.get('assistant', ''),
                "court": item.get('court', ''),
                "caseNumber": item.get('caseNo', ''),
                "caseReason": item.get('caseReason', ''),
                "closeDate": item.get('closeDate', ''),
                "thirdParty": item.get('third', ''),
                "createTime": timestamp_to_chinese_date(item.get('createTime', '')),
                "companyId": item.get('cid', '')
            }
            for item in items
        ]
    }

    return filing_information


# 不需要授权  立案查询
# def get_filing_check_WeiFengQi(companyName, companyCode, userId):
#     request_interface_name = (
#         "https://api.enterpriseservice.cn/mini-program-index-api/third_info/case_filing")
#
#     params = {
#         "interfaceCode": WeiFengQiConfig.WEIFENGQI_REPORT_INTERFACE_CODE,
#         "secretKey": WeiFengQiConfig.WEIFENGQI_REPORT_SECRET_KEY,
#         "company_name": companyName
#     }
#     url = f"{request_interface_name}?{urlencode(params)}"
#     data = wf_fetch_data(url, companyCode, userId)
#     item = data.get('data', {})
#
#     equityFinancingInfo = {
#         "filingInformation": [
#             {
#                 "litigant": items.get('litigant', []),
#                 "filingDate": items.get('publish_date', ''),
#                 "caseStatus": items.get('case_status', ''),
#                 "source": items.get('cas_source', ''),
#                 "caseDetails": items.get('content', ''),
#                 "caseType": items.get('case_type', ''),
#                 "defendant": items.get('defendant_list', []),
#                 "presidingJudge": items.get('juge', ''),
#                 "startTime": items.get('hold_date', ''),
#                 "department": items.get('department', ''),
#                 "area": items.get('area', ''),
#                 "plaintiff": items.get('prosecutor_list', []),
#                 "courtAssistant": items.get('assistant', ''),
#                 "court": items.get('court', ''),
#                 "caseNumber": items.get('case_no', ''),
#                 "caseReason": items.get('reason', ''),
#                 "closeDate": items.get('finish_date', ''),
#                 "thirdParty": items.get('third', ''),
#                 "createTime": items.get('hold_date', ''),
#                 "companyId": items.get('cid', '')
#             }
#             for items in item.get('data', [])
#         ]
#     }
#
#     return equityFinancingInfo


# 司法解析
def get_judicial_case(token, companyCode, userId):
    request_interface_name = "http://open.api.tianyancha.com/services/open/jr/judicialCase/2.0"
    url = f"{request_interface_name}?keyword={companyCode}"
    data = fetch_data(url, token, companyCode, userId)
    items = data.get('result', {}).get('items', [])
    judicialInformation = {
        "judicialAnalysis": [
            {
                "caseCode": item.get('caseCode', ''),
                "trialTime": item.get('trialTime', ''),
                "caseIdentity": item.get('caseIdentity', []),
                "caseTitle": item.get('caseTitle', ''),
                "uuid": item.get('uuid', ''),
                "trialProcedure": item.get('trialProcedure', ''),
                "caseReason": item.get('caseReason', ''),
                "caseType": item.get('caseType', '')
            }
            for item in items
        ]
    }

    return judicialInformation


# 新闻舆情
def get_news_opinion(token, companyCode, userId):
    request_interface_name = "http://open.api.tianyancha.com/services/open/ps/news/2.0"
    url = f"{request_interface_name}?name={companyCode}"
    data = fetch_data(url, token, companyCode, userId)
    items = data.get('result', {}).get('items', [])
    news_opinion = {
        "newsSentiment": [
            {
                "dataSource": item.get('website', ''),
                "abstracts": item.get('abstracts', ''),
                "newsIdentifier": item.get('docid', ''),
                "publicationTime": timestamp_to_chinese_date(item.get('rtm', '')),
                "title": item.get('title', ''),
                "newsLink": item.get('url', ''),
                "tags": item.get('tags', []),
                "sentimentClassification": '正面' if item.get('emotion', '') == 1 else
                '中性' if item.get('emotion', '') == 0 else '负面'

            }
            for item in items
        ]
    }

    return news_opinion


# 舆情微风企
# def get_news_opinion_weifengqi(companyName, companyCode, userId):
#     urls = "https://api.wfq2020.com/wuneng-web-api/v2/api/qxb/forward"
#     param1 = {
#         "name": companyName,
#     }
#     response1 = write_fetch_post(urls, param1, "api-1057", companyCode, userId)
#     items = response1.get('data', {})
#
#     judicialInformations = {
#         "newsSentiment": [
#             {
#                 "dataSource": item.get('source', ''),
#                 "abstracts": item.get('content', ''),
#                 "newsIdentifier": item.get('oid', ''),
#                 "publicationTime": item.get('time', ''),
#                 "title": item.get('title', ''),
#                 "newsLink": item.get('url', ''),
#                 "tags": [item.get('tag', '')],
#                 "sentimentClassification": item.get('companySentiment', '')
#
#             }
#             for item in items.get('items', [])
#         ]
#     }
#
#     return judicialInformations


# 被执行人（人员）
def get_executors_person(token, companyCode, userId):
    request_interface_name = "http://open.api.tianyancha.com/services/v4/open/human/zhixinginfo"
    url = f"{request_interface_name}?name={companyCode}"
    data = fetch_data(url, token, companyCode, userId)
    items = data.get('result', {}).get('items', [])
    executors_info = {
        "executionEnforcementInfo": [
            {
                "executorName": item.get('pname', ''),
                "idOrOrgCode": item.get('partyCardNum', ''),
                "executingCourt": item.get('execCourtName', ''),
                "caseNumber": item.get('caseCode', ''),
                "executionTargetAmount": item.get('execMoney', ''),
                "filingDate": timestamp_to_chinese_date(item.get('caseCreateTime', ''))
            }
            for item in items
        ]
    }

    return executors_info


# 微风企  被执行人（人员,不需要授权）
# def get_executors_person_WEIFENGQI(companyName, companyCode, userId):
#     request_interface_name = "https://api.enterpriseservice.cn/mini-program-index-api/third_info/defaulter_person_check"
#
#     params = {
#         "interfaceCode": WeiFengQiConfig.WEIFENGQI_REPORT_INTERFACE_CODE,
#         "secretKey": WeiFengQiConfig.WEIFENGQI_REPORT_SECRET_KEY,
#         "company_name": companyName
#     }
#     url = f"{request_interface_name}?{urlencode(params)}"
#     data = wf_fetch_data(url, companyCode, userId)
#     items = data.get('data', {}).get('data', [])
#
#     executors_infos = {
#         "executionEnforcementInfos": [
#             {
#                 "executorName": item.get('person_name', ''),
#                 "idOrOrgCode": item.get('execute_gov', ''),
#                 "executingCourt": item.get('biaodi', ''),
#                 "caseNumber": item.get('anno', ''),
#                 "executionTargetAmount": item.get('execMoney', ''),
#                 "filingDate": item.get('lian_date', '')
#             }
#             for item in items
#         ]
#     }
#
#     return executors_infos


# 企业工商信息 0.15
def get_business_data(token, companyCode, userId):
    request_interface_name = "http://open.api.tianyancha.com/services/open/ic/baseinfo/normal"
    url = f"{request_interface_name}?keyword={companyCode}"
    data = fetch_data(url, token, companyCode, userId)
    result = data.get('result', {})
    businessInformation = {
        "businessRegistrationInfo": {
            "staffSizeRange": result.get('staffNumRange', ''),
            "businessStartDate": timestamp_to_chinese_date(result.get('fromTime', '')),
            "legalPersonType": '人' if result.get('type', '') == 1 else '公司',
            "stockName": result.get('bondName', ''),
            "companyId": result.get('id', ''),
            "isMicroEnterprise": '不是' if result.get('isMicroEnt', '') == 0 else '是',
            "previousStockName": result.get('usedBondName', ''),
            "registrationNumber": result.get('regNumber', ''),
            "enterpriseScorePermyriad": result.get('percentileScore', ''),
            "registeredCapital": result.get('regCapital', ''),
            "companyName": result.get('name', ''),
            "registrationAuthority": result.get('regInstitute', ''),
            "registeredAddress": result.get('regLocation', ''),
            "industry": result.get('industry', ''),
            "approvalDate": timestamp_to_chinese_date(result.get('approvedTime', '')),
            "socialSecurityEmployees": result.get('socialStaffNum', ''),
            "enterpriseTags": result.get('tags', ''),
            "taxpayerIdentificationNumber": result.get('taxNumber', ''),
            "businessScope": result.get('businessScope', ''),
            "englishName": result.get('property3', ''),
            "shortName": result.get('alias', ''),
            "organizationCode": result.get('orgNumber', ''),
            "enterpriseStatus": result.get('regStatus', ''),
            "establishmentDate": timestamp_to_chinese_date(result.get('estiblishTime', '')),
            "updateDate": timestamp_to_chinese_date(result.get('updateTimes', '')),
            "stockType": result.get('bondType', ''),
            "legalRepresentative": result.get('legalPersonName', ''),
            "businessEndDate": timestamp_to_chinese_date(result.get('toTime', '')),
            "paidInRegisteredCapital": result.get('actualCapital', ''),
            "companyType": result.get('companyOrgType', ''),
            "formationType": '个人经营' if result.get('compForm', '') == 1 else '家庭经营',
            "provinceAbbreviation": result.get('base', ''),
            "unifiedSocialCreditCode": result.get('creditCode', ''),
            "formerNames": result.get('historyNames', ''),
            "formerNameList": result.get('historyNameList', []),
            "cancellationDate": timestamp_to_chinese_date(result.get('cancelDate', '')),
            "cancellationReason": result.get('cancelReason', ''),
            "revocationDate": timestamp_to_chinese_date(result.get('revokeDate', '')),
            "revocationReason": result.get('revokeReason', ''),
            "nationalEconomicIndustryClassificationCategory": result.get('industryAll', {}).get('category', ''),
            "nationalEconomicIndustryClassificationMajorCategory": result.get('industryAll', {}).get('categoryBig', ''),
            "nationalEconomicIndustryClassificationIntermediateCategory": result.get('industryAll', {}).get(
                'categoryMiddle', ''),
            "nationalEconomicIndustryClassificationMinorCategory": result.get('industryAll', {}).get('categorySmall',
                                                                                                     '')
        }
    }

    return businessInformation


# 企业科创分
def get_code(token, companyCode, userId):
    tokens = TianYanChaConfig.TIANYAN_JUHE_TOKEN
    request_interface_name = "http://open.api.tianyancha.com/services/open/ipr/score"
    url = f"{request_interface_name}?keyword={companyCode}"
    data = fetch_data(url, tokens, companyCode, userId)
    code = data.get('result', {}).get('scienceAndTechnologyScore', 0)
    return {"enterpriseInnovationScore": code}


def native_parse_docx(buffer: IO[bytes]):
    doc = Document(buffer)

    # 提取文本内容
    text = []
    for paragraph in doc.paragraphs:
        text.append(paragraph.text)

    # 将文本内容合并为一个字符串
    full_text = '\n'.join(text)
    return full_text


def native_parse_xlsx(buffer: BytesIO):
    # 将 BytesIO 对象保存为临时文件
    with tempfile.NamedTemporaryFile(delete=False, suffix='.xlsx') as tmp_file:
        tmp_file.write(buffer.getvalue())
        tmp_file_path = tmp_file.name

    try:
        # 使用 openpyxl 加载 Excel 文件
        wb = load_workbook(tmp_file_path, data_only=True)

        # 生成 Markdown 内容
        markdown_content = []

        # 遍历所有工作表
        for sheet_name in wb.sheetnames:
            ws = wb[sheet_name]  # 获取当前工作表

            # 添加工作表标题作为 Markdown 二级标题
            markdown_content.append(f"## {sheet_name}\n")

            # 获取所有行和列的数据
            data = list(ws.iter_rows(values_only=True))

            # 检查每一列是否全为空
            non_empty_cols = set()  # 存储非空列的索引
            for row in ws.iter_rows():
                for cell in row:
                    if cell.value is not None and cell.value != "":
                        non_empty_cols.add(cell.column - 1)  # 列索引从 0 开始

            # 生成当前工作表的 Markdown 表格
            markdown_table = []

            # 遍历每一行
            for row in ws.iter_rows():
                # 过滤掉全为空的行
                if all(cell.value is None or cell.value == "" for cell in row):
                    continue

                # 处理每一行的数据
                filtered_row = []
                for col_idx in sorted(non_empty_cols):
                    cell = row[col_idx]
                    cell_value = cell.value
                    # 如果单元格是日期格式或值为 datetime 类型，尝试将其转换为日期
                    is_date = False
                    try:
                        is_date = cell.is_date
                    except:
                        is_date = False

                    if is_date:
                        try:
                            cell_value = cell.value.strftime("%Y-%m-%d")
                        except:
                            cell_value = str(cell_value)  # 如果转换失败，保留原始值
                    else:
                        cell_value = str(cell_value) if cell_value is not None else ""
                    filtered_row.append(cell_value)

                # 将行数据转换为 Markdown 表格行
                markdown_table.append("| " + " | ".join(filtered_row) + " |")

                # 如果是第一行，添加表头分隔线
                if len(markdown_table) == 1:
                    markdown_table.append("| " + " | ".join("---" for _ in filtered_row) + " |")

            # 将当前工作表的 Markdown 表格添加到内容中
            markdown_content.append("\n".join(markdown_table))
            markdown_content.append("\n")  # 添加空行分隔

        # 将所有 Markdown 内容拼接为字符串
        markdown_content = "\n".join(markdown_content)
        # 返回生成的 Markdown 文本
        return markdown_content

    finally:
        # 删除临时文件
        os.remove(tmp_file_path)


# 微风企税务V3接口
def get_tax_data(companyCode, orderNo, userId):
    request_interface_name = "https://api.wfq2020.com/wuneng-web-api/v2/api/tax/taxMerge/v3"
    params = {
        "interfaceCode": WeiFengQiConfig.WEIFENGQI_REPORT_INTERFACE_CODE,
        "secretKey": WeiFengQiConfig.WEIFENGQI_REPORT_SECRET_KEY,
        "taxpayerId": companyCode,
        "orderNo": orderNo
    }
    url = f"{request_interface_name}?{urlencode(params)}"
    data = wf_fetch_data(url, companyCode, userId)
    items = data.get('data', {})

    parsedTaxData = {
        "parsedTaxInfo":
            {
                "taxCompanyBasicInfo": [
                    {
                        "startOperationDate": item.get('startOperationDate', ''),
                        "mainBusinessPeriod": item.get('endOperationDate', ''),  # 生产经营日期止
                        "financeManagerName": item.get('financeManagerName', ''),  # 财务负责人姓名
                    }
                    for item in items.get('taxCompanyBasicInfoDtoPageResult', [])
                ],
                "taxCompanyShareholder": [
                    {
                        "shareHolder": item.get('shareholderName', ''),
                        "percentage": item.get('sharesRate', ''),
                    }
                    for item in items.get('taxCompanyShareholderDtoPageResult', [])
                ],
                "taxCompanyCreditLevel": [
                    {
                        "taxRating": item.get('creditLevel', '')  # 纳税信用等级
                    }
                    for item in items.get('taxCompanyCreditLevelDtoPageResult', [])
                ],
            }
    }

    return parsedTaxData


# 发票合并接口
def get_invoice_data(companyCode, orderNo, userId):
    request_interface_name = "https://api.wfq2020.com/wuneng-web-api/v2/api/invoice/getInvoiceMergeList"

    # 票据接口
    piao = "https://api.wfq2020.com/wuneng-web-api/v2/api/originalfield/noteAnalysisBasic"

    params = {
        "interfaceCode": WeiFengQiConfig.WEIFENGQI_REPORT_INTERFACE_CODE,
        "secretKey": WeiFengQiConfig.WEIFENGQI_REPORT_SECRET_KEY,
        "taxpayerId": companyCode,
        "orderNo": orderNo
    }
    url = f"{request_interface_name}?{urlencode(params)}"
    data = wf_fetch_data(url, companyCode, userId)
    items = data.get('data', {})
    result = items.get('result', [])

    urls = f"{piao}?{urlencode(params)}"
    datas = wf_fetch_data(urls, companyCode, userId)  # 票据

    itemP = datas.get('data', {})

    # 提取票据中的商品名称
    product_module_dtos = itemP.get('productModuleDtos', [])
    product_names_in_piao = set(des.get('las12mSalAmtInclTaxRank1Gdsnm', '') for des in product_module_dtos)

    last_year_product_sales = {}  # 创建一个字典，用于存储去年每个产品的销售额
    this_year_product_sales = {}  # 创建一个字典，用于存储今年每个产品的销售额

    current_year = datetime.now().year
    last_year = current_year - 1

    for invoice in result:  # 遍历发票列表
        details = invoice.get('details', [])  # 获取发票中的商品明细列表
        kprq = invoice.get('kprq')  # 获取开票日期

        try:
            year = int(kprq.split('-')[0]) if kprq else None  # 尝试从开票日期中提取年份
        except (ValueError, AttributeError):  # 捕获日期格式错误或空值的异常
            continue  # 跳过当前发票，处理下一张发票

        if details:  # 如果商品明细列表不为空
            for detail in details:  # 遍历商品明细列表
                product_name = detail.get('spmc', '')  # 获取商品名称

                # 只对票据中存在的商品名称进行计算
                if product_name not in product_names_in_piao:
                    continue

                try:
                    sales_amount = float(detail.get('hsdj', 0) or 0) * float(
                        detail.get('spsl', 0) or 0)  # 计算销售额，如果 hsdj 或 spsl 为空，则默认为 0
                except ValueError:  # 捕获数据转换错误
                    continue  # 跳过当前商品明细，处理下一个商品明细

                if year == last_year:  # 如果年份是去年
                    last_year_product_sales[product_name] = last_year_product_sales.get(product_name,
                                                                                        0) + sales_amount
                    # 累加到去年对应产品的销售额
                elif year == current_year:  # 如果年份是今年
                    this_year_product_sales[product_name] = this_year_product_sales.get(product_name,
                                                                                        0) + sales_amount
                    # 累加到今年对应产品的销售额
        else:
            logging.info(f"Empty details list in invoice: {invoice}. Skipping invoice.")  # 打印错误信息
            continue  # 跳过当前发票，处理下一张发票

    # 计算去年和今年的销售总额
    last_year_total_sales = sum(last_year_product_sales.values()) if last_year_product_sales else 0  # 计算去年的销售总额
    this_year_total_sales = sum(this_year_product_sales.values()) if this_year_product_sales else 0  # 计算今年的销售总额

    # 准备业务分析数据
    business_analysis_data = []  # 创建一个空列表，用于存储业务分析数据
    all_products = set(last_year_product_sales.keys()).union(this_year_product_sales.keys())  # 获取所有产品的唯一名称

    for product_name in all_products:  # 遍历所有产品名称
        last_year_sales_revenue = last_year_product_sales.get(product_name, 0)  # 获取去年该产品的销售额，如果不存在则默认为 0
        this_year_sales_revenue = this_year_product_sales.get(product_name, 0)  # 获取今年该产品的销售额，如果不存在则默认为 0

        last_year_sales_revenue_percentage = (
                                                     last_year_sales_revenue / last_year_total_sales) * 100 if (
            last_year_total_sales) else 0  # 计算去年该产品的销售额占比
        this_year_sales_revenue_percentage = (
                                                     this_year_sales_revenue / this_year_total_sales) * 100 if (
            this_year_total_sales) else 0  # 计算今年该产品的销售额占比

        business_analysis_data.append({
            'productName': product_name,  # 产品名称
            'lastYearSalesRevenueAmount': str(round(last_year_sales_revenue, 2)),  # 去年销售额，保留两位小数，并转换为字符串
            'lastYearSalesRevenuePercentage': f"{round(last_year_sales_revenue_percentage, 2)}%",
            # 去年销售额占比
            'thisYearSalesRevenueAmount': str(round(this_year_sales_revenue, 2)),  # 今年销售额，保留两位小数，并转换为字符串
            'thisYearSalesRevenuePercentage': f"{round(this_year_sales_revenue_percentage, 2)}%"
            # 今年销售额占比
        })

    return {"businessAnalysis": business_analysis_data}  # 返回包含业务分析数据的字典


# 融资服务报告 产品银行推荐
def get_finance_product_report(companyCode, orderNo, userId):
    request_interface_name = "https://api.enterpriseservice.cn/mini-program-index-api/indexes/product_match_info"
    params = {
        "interfaceCode": WeiFengQiConfig.WEIFENGQI_REPORT_INTERFACE_CODE,
        "secretKey": WeiFengQiConfig.WEIFENGQI_REPORT_SECRET_KEY,
        "taxpayer_id": companyCode,
        "order_no": orderNo,
        "pageSize": 500
    }

    url = f"{request_interface_name}?{urlencode(params)}"
    data = wf_fetch_data(url, companyCode, userId)
    items = data.get('data', {})

    FinanceProductReport = {
        "financeProductReport":  # 产品推荐
            [
                {
                    "code": item.get('code', ''),  # 产品编码
                    "productLogo": item.get('product_logo', ''),  # 产品logo
                    "maxLoan": item.get('max_loan', ''),  # 最大额度（单位：万元）
                    "hintWords": item.get('hint_words', []),  # 匹配提示
                    "judgeState": '通过' if item.get('judge_state', 0) == 1
                    else '不通过' if item.get('judge_state', 0) == -1
                    else '未判断' if item.get('judge_state', 0) == -2
                    else '未知',
                    "productName": item.get('product_name', ''),  # 产品名称
                    "linkUrl": item.get('link_url', ''),  # 产品进件地址
                    "evaluate": item.get('evaluate', []),  # 预估额度（单位：万元）（数组形式代表范围）（也可能是一个具体的值）
                    "interestRate": item.get('interest_rate', ''),  # 产品利率范围
                    "interestRateTypeName": item.get('interest_rate_type_name', ''),  # 产品利率计算方式,(年利率、月利率、日利率)
                    "repayPeriod": item.get('repay_period', ''),  # 还款周期（单位：月）
                    "repayMethod": item.get('repay_method', []),  # 还款方式
                }
                for item in items.get('result', [])
            ]
    }

    return FinanceProductReport


# 以往融资匹配记录
def get_finance_match_record(companyCode, orderNo, userId):
    request_interface_name = "https://api.enterpriseservice.cn/mini-program-index-api/indexes/multipoint_info"
    params = {
        "interfaceCode": WeiFengQiConfig.WEIFENGQI_REPORT_INTERFACE_CODE,
        "secretKey": WeiFengQiConfig.WEIFENGQI_REPORT_SECRET_KEY,
        "taxpayer_id": companyCode,
        "order_no": orderNo
    }
    url = f"{request_interface_name}?{urlencode(params)}"
    data = wf_fetch_data(url, companyCode, userId)
    items = data.get('data', {})
    FinanceMatchRecord = {
        "financeMatchRecord":  # 以往融资匹配记录
            [
                {
                    "timeLimit": item.get('timeLimit', ''),  # 时间范围
                    "nonBankAuthorizeOrgCount": item.get('nonBankAuthorizeOrgCount', 0),  # 非银行授权机构数
                    "authorizeCount": item.get('authorizeCount', 0),  # 授权成功次数
                    "authorizeTotalCount": item.get('authorizeTotalCount', 0),  # 授权总次数
                    "authorizeOrgCount": item.get('authorizeOrgCount', 0),  # 授权机构数
                    "companyName": item.get('companyName', ''),  # 企业名称
                    "bankAuthorizeOrgCount": item.get('bankAuthorizeOrgCount', 0),  # 银行授权机构数
                    "taxpayerId": item.get('taxpayerId', ''),  # 纳税人识别号
                }
                for item in items.get('multipoint_info', [])
            ]
    }
    return FinanceMatchRecord


# 公司信贷记录
def get_credit_record(companyCode, orderNo, userId):
    request_interface_name = "https://api.enterpriseservice.cn/mini-program-index-api/indexes/company_basic_info"
    params = {
        "interfaceCode": WeiFengQiConfig.WEIFENGQI_REPORT_INTERFACE_CODE,
        "secretKey": WeiFengQiConfig.WEIFENGQI_REPORT_SECRET_KEY,
        "taxpayer_id": companyCode,
        "order_no": orderNo
    }
    url = f"{request_interface_name}?{urlencode(params)}"
    data = wf_fetch_data(url, companyCode, userId)
    items = data.get('data', {})

    CreditRecord = {
        "creditRecord":  # 公司信贷记录
            [
                {
                    "declarationDate": item.get('declaration_date', ''),  # 申报日期
                    "bankName": item.get('bank_name', ''),  # 银行名称
                    "status": item.get('status', ''),  # 状态
                    "bankProduct": item.get('bank_product', ''),  # 产品名称
                    "applicationAmount": item.get('application_amount', 0),  # 授信额度
                    "loanBalance": item.get('loan_balance', 0),  # 贷款余额
                    "loanAmount": item.get('loan_amount', 0),  # 贷款金额
                }
                for item in items.get('bank_and_tax_interactive', [])
            ]
    }

    return CreditRecord


# 税收风险
def get_tax_risk_professional_report(companyCode, orderNo, userId):
    request_interface_name = ("https://api.enterpriseservice.cn/mini-program-index-api/ai_tax/report"
                              "/tax_risk_professional/pdf_detail")
    params = {
        "interfaceCode": WeiFengQiConfig.WEIFENGQI_REPORT_INTERFACE_CODE,
        "secretKey": WeiFengQiConfig.WEIFENGQI_REPORT_SECRET_KEY,
        "taxpayer_id": companyCode,
        "order_no": orderNo
    }
    url = f"{request_interface_name}?{urlencode(params)}"
    data = wf_fetch_data(url, companyCode, userId)
    items = data.get('data', {}).get('overview', {})
    riskProfessional = {
        "taxRiskSummary": {  # 税收风险
            "riskProfessional":  # 风险相关
                [
                    {
                        'grade': item.get('grade', ''),  # 风险等级
                        'primaryIndicator': item.get('first_risk', ''),  # 一级指标
                        'secondaryIndicator': item.get('second_risk', ''),  # 二级指标
                    }
                    for item in items.get('risk_assess', [])
                ],
            "riskAdjust": [  # 风险建议
                {
                    "result": item.get('result', ''),  # 风险等级
                    "advice": item.get('advice', ''),  # 应对建议
                    "exceptionalEvents": item.get('exceptional_events', ''),  # 异常事项
                    "riskEvent": item.get('risk_even', ''),  # 风险事项
                }
                for item in items.get('risk_scan_data', [])
            ]
        }
    }

    return riskProfessional
