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
from utils.log_util import logger


# 设置日志记录

# 时间戳转中文日期
def timestamp_to_chinese_date(timestamp):
    if timestamp and timestamp != 'null':
        try:
            # 尝试将输入解析为时间戳
            timestamp = int(timestamp)
            dt = datetime.fromtimestamp(timestamp / 1000)
            return dt.strftime("%Y年%m月%d日")
        except ValueError:
            try:
                # 如果解析为时间戳失败，尝试将输入解析为 YYYY-MM-DD 格式的日期字符串
                dt = datetime.strptime(timestamp, "%Y-%m-%d")
                return dt.strftime("%Y年%m月%d日")
            except ValueError:
                logger.error(f"Invalid date format: {timestamp}")
                return ""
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
            logger.warning(f"Error fetching data from {url}: {error_code} - {reason}")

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


# 3.主营业务分析（非表格）/10.1.去年以及近期公司纳税收入纳税情况（非表格）/ 公司银行近半年{{进项收入总和}}
def get_ratting_other_information(companyCode, orderNo, userId, taxNo):
    request_interface_name = "https://api.wfq2020.com/wuneng-web-api/v2/api/originalfield/taxAnalysisBasic"  # 税据
    # 票据接口
    piao = "https://api.wfq2020.com/wuneng-web-api/v2/api/originalfield/noteAnalysisBasic"

    taxTable = "https://api.wfq2020.com/wuneng-web-api/v2/api/tax/analysis/service/01"

    params = {
        "interfaceCode": WeiFengQiConfig.WEIFENGQI_REPORT_INTERFACE_CODE,
        "secretKey": WeiFengQiConfig.WEIFENGQI_REPORT_SECRET_KEY,
        "taxpayerId": companyCode,
        "orderNo": orderNo
    }

    url = f"{request_interface_name}?{urlencode(params)}"

    urls = f"{piao}?{urlencode(params)}"

    params3 = {
        "interfaceCode": WeiFengQiConfig.WEIFENGQI_REPORT_INTERFACE_CODE,
        "secretKey": WeiFengQiConfig.WEIFENGQI_REPORT_SECRET_KEY,
        "taxpayerId": companyCode,
        "taxNo": taxNo
    }
    url3 = f"{taxTable}?{urlencode(params3)}"

    data = wf_fetch_data(url, companyCode, userId)
    datas = wf_fetch_data(urls, companyCode, userId)  # 票据
    dataTable = wf_fetch_data(url3, companyCode, userId)  # 表格

    item = data.get('data', {}) or {}
    itemP = datas.get('data', {}) or {}
    itemTable = dataTable.get('data', {}) or {}

    # 去年纳税
    tax_Prevyr_TaxPayable = get_or_default(item, 'analysisOriginalFieldVatIncomeStatc1Dto', [])
    if tax_Prevyr_TaxPayable is None:
        taxPrevyrTaxPayable = 0
    else:
        taxPrevyrTaxPayable = sum(
            float(get_or_default(dto, 'taxPrevyrTaxPayable', 0)) if isinstance(
                get_or_default(dto, 'taxPrevyrTaxPayable', 0),
                (int, float, str)) else 0
            for dto in tax_Prevyr_TaxPayable
        )

        # 近俩年纳税收入
    revenue_LastTwoYears = get_or_default(item, 'taxPaymentAnalyseDto', [])
    if revenue_LastTwoYears is None:
        revenueLastTwoYears = 0
    else:
        revenueLastTwoYears = sum(
            float(get_or_default(dto, 'last24MonthVatTaxSaleIncome', 0)) if isinstance(
                get_or_default(dto, 'last24MonthVatTaxSaleIncome', 0),
                (int, float, str)) else 0
            for dto in revenue_LastTwoYears
        )

        # 纳税前年度
    revenue_LastOneYears = get_or_default(item, 'taxPaymentAnalyseDto', [])
    if revenue_LastOneYears is None:
        revenueLastOneYears = 0
    else:
        revenueLastOneYears = sum(
            float(get_or_default(dto, 'las12mVatTaxSalInc', 0)) if isinstance(
                get_or_default(dto, 'las12mVatTaxSalInc', 0),
                (int, float, str)) else 0
            for dto in revenue_LastOneYears
        )

    taxTaxleviedMindates = get_or_default(item, 'analysisOriginalFieldVatIncomeStatc1Dto', [])
    taxTaxleviedMindate = get_or_default(get_or_default(taxTaxleviedMindates, 0, {}), 'taxTaxleviedMindate',
                                         '')  # 纳税人类型
    # 提取 taxTaxleviedMindate 和 taxTaxleviedMaxDecdt
    taxTaxleviedMaxDecdts = get_or_default(item, 'analysisOriginalFieldVatIncomeStatc1Dto', [])
    taxTaxleviedMaxDecdt = get_or_default(get_or_default(taxTaxleviedMaxDecdts, 0, {}), 'taxTaxleviedMaxDecdt',
                                          '')  # 纳税人类型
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
                    "las12mCusValInvAmtExcTax": get_or_default(itemPS, 'las12mCusValInvAmtExcTax', 0),
                    # 近12个月客户有效开票不含税金额
                    "las12mCusValInvFolio": get_or_default(itemPS, 'las12mCusValInvFolio', 0),  # 近12个月客户有效开票张数
                    "fpMaxBilldtCu": get_or_default(itemPS, 'fpMaxBilldtCu', ''),
                    # 最近开票日期（含当月，近45天） 2022-09-13 00:00:00
                    "las3mthsCusQty": get_or_default(itemPS, 'las3mthsCusQty', 0),  # 近3个月下游客户统计
                    "las12mCusQtyList": get_or_default(itemPS, 'las12mCusQtyList', 0),  # 近12月下游客户数量
                    "fpPrev12mthsMaxMthsinseriesWoFp": get_or_default(itemPS, 'fpPrev12mthsMaxMthsinseriesWoFp', 0),
                    # 近12个月最长连续断票月数
                    "fpPrev12mthsMthsWoFp": get_or_default(itemPS, 'fpPrev12mthsMthsWoFp', 0),  # 近12个月断票月数
                    "fpPrev12mthsTotFpqty": get_or_default(itemPS, 'fpPrev12mthsTotFpqty', 0),  # 近12个月开票总张数
                    "las12mValInvAmtMomIncrRateMmv": get_or_default(itemPS, 'las12mValInvAmtMomIncrRateMmv', 0),
                    # 近12月月均开票金额增长率
                }
                for itemPS in get_or_default(itemP, 'invoiceStatisticsDtos', [])
            ],
            "financialIndicatorsAnalysis": [
                {
                    "taxPrev6mthsAvgCashToOrPct": get_or_default(taxs, 'taxPrev6mthsAvgCashToOrPct', 0),  # 近6个月货币资金销售比
                    "taxPrev6mthsAvgCash": get_or_default(taxs, 'taxPrev6mthsAvgCash', 0),  # 近6个月货币资金均值
                    "taxPrev6mthsAvgOrPm": get_or_default(taxs, 'taxPrev6mthsAvgCashToOrPct', 0),  # 近6个月销售金额月均值
                    "taxPrev6mthsInputTaxYoyGrowthrt": get_or_default(taxs, 'taxPrev6mthsInputTaxYoyGrowthrt', 0),
                    # 近6个月进项金额合计同比(%)
                    "taxPrev6mthsVatPayableYoyGrowthrt": get_or_default(taxs, 'taxPrev6mthsVatPayableYoyGrowthrt', 0),
                    # 近6个月应纳增值税同比(%)
                }
                for taxs in get_or_default(item, 'analysisOriginalFieldTaxFinancialStatisticsDto', [])
            ],
            'modelBeCurrentProcessingFieldTableTaxDTO': {
                "las6mBusInc": get_or_default(get_or_default(item, "modelBeCurrentProcessingFieldTableTaxDTO", {}),
                                              'las6mBusInc', 0),
                # 近6个月主营业务收入
            },
            "taxPaymentHistoryLast12Months": [
                {
                    "las12mTaxInc": get_or_default(items, 'las12mTaxInc', 0),  # 近12个月所得税应纳税额
                }
                for items in get_or_default(item, 'analysisOriginalFieldVatIncomeAnlsDto', [])
                # 近12个月的税 analysisOriginalFieldVatIncomeAnlsDto
            ],
            "taxInformation": [
                {
                    "cntOfPrev12mthsTaxarrearcase": get_or_default(items, 'cntOfPrev12mthsTaxarrearcase', 0),
                    # 近12个月欠税记录次数
                    "curTaxTaAmtYdr": get_or_default(items, 'curTaxTaAmtYdr', 0),  # 当前欠税金额
                    "las6mAllTaxLateFeeAmt": get_or_default(items, 'las6mAllTaxLateFeeAmt', 0),  # 近6个月全税种滞纳金金额
                    "las12mAllTaxLateFeeAmt": get_or_default(items, 'las12mAllTaxLateFeeAmt', 0),  # 近12个月全税种滞纳金金额
                    "las24mAllTaxLateFeeAmt": get_or_default(items, 'las24mAllTaxLateFeeAmt', 0),  # 近24个月全税种滞纳金金额
                    "las12mLateFeeTimes": get_or_default(items, 'swSbzsZnjcs12mCnt', 0),  # 近 12个月滞纳金次数
                    "last12mTaxCit": get_or_default(items, 'last12mTaxCit', 0),  # 近12月纳税总额(元)
                    "las24mthsTaxPaid": get_or_default(items, 'las24mthsTaxPaid', 0),  # 近24月纳税总额(元)
                    "taxPre12mthsMaxMthsinseriesZerodec": get_or_default(items, 'taxPre12mthsMaxMthsinseriesZerodec',
                                                                         0),
                    #  近12月最长连续0纳税申报月数
                    "las3mLateFeeTimes": get_or_default(items, 'las3mLateFeeTimes', 0),  # 近3个月滞纳金次数
                    "las6mLateFeeTimes": get_or_default(items, 'las6mLateFeeTimes', 0),  # 近6个月滞纳金次数
                    "las24mAllTaxLateFeeTimes": get_or_default(items, 'las24mAllTaxLateFeeTimes', 0),  # 近24个月滞纳金次数
                }
                for items in get_or_default(item, 'analysisOriginalFieldVatIncomeStatc1Dto', [])
            ],
            "taxPaymentAnalyseDto": [
                {
                    "las12mVatTaxSalInc": get_or_default(items, 'las12mVatTaxSalInc', 0),  # 近12个月增值税应税销售收入
                    "las15mVatTaxSalInc": get_or_default(items, 'las15mVatTaxSalInc', 0),  # 近15个月增值税应税销售收入
                }
                for items in get_or_default(item, 'taxPaymentAnalyseDto', [])
            ],
            "taxPunishment": [  # 税务处罚
                {
                    "las3mTaxVioLawReguTimes": get_or_default(items, 'las3mTaxVioLawReguTimes', 0),  # 近3个月税务违规数量
                    "las6mTaxVioLawReguTimes": get_or_default(items, 'las6mTaxVioLawReguTimes', 0),  # 近6个月税务违规数量
                    "las12mTaxVioLawReguTimes": get_or_default(items, 'las12mTaxVioLawReguTimes', 0),  # 近12个月税务违规数量
                    "las24mTaxVioLawReguTimes": get_or_default(items, 'las24mTaxVioLawReguTimes', 0),  # 近24个月税务违规数量
                    "taxPrev12mthsMthsZerodec": get_or_default(items, 'taxPrev12mthsMthsZerodec', 0),  # 近12个月零申报月数
                }
                for items in get_or_default(item, 'analysisOriginalFieldVatIncomeAnlsDto', [])
            ],
            "piaoList": [
                {
                    'fp3ytdListOfMthInicedSales': get_or_default(items, 'fp3ytdListOfMthInicedSales', ''),
                    # 近三年月开票销售额列表
                    'fpPrev12mthsMaxconDayNoinvoice': get_or_default(items, 'fpPrev12mthsMaxconDayNoinvoice', 0),
                    # 近12个月最大连续未开票间隔天数（销项）
                    'fpCurmthTotAmt': get_or_default(items, 'fpCurmthTotAmt', 0),  # 近一个月开票总金额
                    'fpPrev6mthsTotAmt': get_or_default(items, 'fpPrev6mthsTotAmt', 0),  # 近6个月开票总金额
                    'fpPrev12mthsTotAmt': get_or_default(items, 'fpPrev12mthsTotAmt', 0),  # 近12个月开票总金额
                    'fpPrev24mthsTotAmt': get_or_default(items, 'fpPrev24mthsTotAmt', 0),  # 近24个月开票总金额
                }
                for items in get_or_default(itemP, 'salesStatusDtos', [])
            ],
            "zengzhang": {
                'las3mTaxSalIncMomRate': get_or_default(get_or_default(itemP, 'customizedFieldsOfFuminBank', {}),
                                                        'las3mTaxSalIncMomRate'
                                                        , 0),  # 近3个月开票环比增长率
                'las6mTaxSalIncMomRate': get_or_default(get_or_default(itemP, 'customizedFieldsOfFuminBank', {}),
                                                        'las6mTaxSalIncMomRate'
                                                        , 0),  # 近6个月开票环比增长率
                'las12mTaxSalIncMomRate': get_or_default(get_or_default(itemP, 'customizedFieldsOfFuminBank', {}),
                                                         'las12mTaxSalIncMomRate'
                                                         , 0),  # 近12个月开票环比增长率
            },
            'zhanbi': {
                'las12mVoidInvFolioRate': get_or_default(
                    get_or_default(itemP, 'modelBeCurrentProcessingFieldTableInvoiceDTO', {}),
                    'las12mVoidInvFolioRate', 0),  # 近12月作废发票数量占比
                'las6mTaxSalIncMomRate': get_or_default(
                    get_or_default(itemP, 'modelBeCurrentProcessingFieldTableInvoiceDTO', {}),
                    'las6mTaxSalIncMomRate', 0),  # 近6个月开票环比增长率
            },
            'redBi': {
                'las12mInRedInkInvAmtRate': get_or_default(get_or_default(itemP, 'thirdBatchOfFields', {}),
                                                           'las12mInRedInkInvAmtRate', 0),
                # 近12个月进项红冲金额占比
            }
            ,
            "lastThreeYearsTaxTable": {  # 近3年全税种已缴税额月列表
                "las3yPerTaxPaidEmList": get_or_default(get_or_default(itemTable, "taxPaidStatistics", {}),
                                                        "las3yPerTaxPaidEmList", ''),
                # "las3yPerTaxPaidEmList": get_or_default(get_or_default(item, 'analysisOriginalFieldVatIncomeStatc1Dto', [])[0], "taxListOf3ytdVatSalesPa", ''),
            }
        }
    }

    return rattingOtherInformation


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


# 定义一个辅助函数来处理数值格式
def format_value(value):
    if value is not None and isinstance(value, (int, float)):
        return round(value, 3)
    return 0


def format_value_2(value):
    if value is not None and isinstance(value, (int, float)):
        return round(value / 100, 2)
    return 0


# 企业价值评估
def get_value_assessment(companyCode, orderNo, userId):
    request_interface_name = "https://api.enterpriseservice.cn/mini-program-index-api/invest_jindiao/report/invest_jindiao_analysis/detail"
    params = {
        "interfaceCode": WeiFengQiConfig.WEIFENGQI_REPORT_INTERFACE_CODE,
        "secretKey": WeiFengQiConfig.WEIFENGQI_REPORT_SECRET_KEY,
        "taxpayer_id": companyCode,
        "order_no": orderNo
    }
    url = f"{request_interface_name}?{urlencode(params)}"

    item = wf_fetch_data(url, companyCode, userId)
    # items = item.get("data", {}).get("overview", {})
    zichan = get_or_default(
        get_or_default(get_or_default(get_or_default(get_or_default(item, "data", {}), "financial_situation", {}),
                                      "analysis_of_main_financial_indicators", {}), "financial_index", {}), "info", {})

    zichanriqi = get_or_default(
        get_or_default(get_or_default(get_or_default(item, "data", {}), "financial_situation", {}),
                       "analysis_of_main_financial_indicators", {}), "financial_index", {})
    # final = item.get("data", {}).get("financial_situation", {}).get("capital_appropriation_risk", {})
    data = {
        "valueAssessment": {
            "financialAnalysis": {
                "date": get_or_default(zichanriqi, "date", []),
                "hint_list": get_or_default(zichanriqi, "hint_list", []),
                "growthAbility": {  # 成长能力
                    "busIncYoyRate": {
                        "currentYear": format_value(
                            get_or_default(get_or_default(zichan, "roe_yoy_rate", {}), "current_year", 0)),
                        # 今年值
                        "industryMedian": format_value(
                            get_or_default(get_or_default(zichan, "roe_yoy_rate", {}), "industry_median",
                                           0)),  # 去年行业中位值
                        "yearsAgo1": format_value(
                            get_or_default(get_or_default(zichan, "roe_yoy_rate", {}), "years_ago_1", 0)),
                        # 去年值
                        "yearsAgo2": format_value(
                            get_or_default(get_or_default(zichan, "roe_yoy_rate", {}), "years_ago_2", 0)),
                        # 前年值
                        "yearsAgo3": format_value(
                            get_or_default(get_or_default(zichan, "roe_yoy_rate", {}), "years_ago_3", 0))
                        # 大前年值
                    },  # 销售收入同比增长率 (%)
                    "totAssRoyRate": {
                        "currentYear": format_value(
                            get_or_default(get_or_default(zichan, "tot_ass_yoy_rate", {}), "current_year",
                                           0)),  # 今年值
                        "industryMedian": format_value(get_or_default(get_or_default(zichan, "tot_ass_yoy_rate", {}),
                                                                      "industry_median", 0)),  # 去年行业中位值
                        "yearsAgo1": format_value(
                            get_or_default(get_or_default(zichan, "tot_ass_yoy_rate", {}), "years_ago_1", 0)),
                        # 去年值
                        "yearsAgo2": format_value(
                            get_or_default(get_or_default(zichan, "tot_ass_yoy_rate", {}), "years_ago_2", 0)),
                        # 前年值
                        "yearsAgo3": format_value(
                            get_or_default(get_or_default(zichan, "tot_ass_yoy_rate", {}), "years_ago_3", 0))
                        # 大前年值
                    }  # 总资产同比增长率（%）
                },
                "debtCapacity": {  # 偿债能力
                    "netAssetsYoY": {
                        "current_year": format_value(
                            get_or_default(get_or_default(zichan, "roe_yoy_rate", {}), "current_year", 0)),
                        # 今年值
                        "industry_median": format_value(
                            get_or_default(get_or_default(zichan, "roe_yoy_rate", {}), "industry_median",
                                           0)),  # 去年行业中位值
                        "years_ago_1": format_value(
                            get_or_default(get_or_default(zichan, "roe_yoy_rate", {}), "years_ago_1", 0)),
                        # 去年值
                        "years_ago_2": format_value(
                            get_or_default(get_or_default(zichan, "roe_yoy_rate", {}), "years_ago_2", 0)),
                        # 前年值
                        "years_ago_3": format_value(
                            get_or_default(get_or_default(zichan, "roe_yoy_rate", {}), "years_ago_3", 0))
                        # 大前年值
                    },  # 净资产同比增长率
                    "assetLiabilityRatio": {
                        "currentYear": format_value(
                            get_or_default(get_or_default(zichan, "alr", {}), "current_year", 0)),  # 今年值
                        "industryMedian": format_value(
                            get_or_default(get_or_default(zichan, "alr", {}), "industry_median", 0)),
                        # 去年行业中位值
                        "yearsAgo1": format_value(get_or_default(get_or_default(zichan, "alr", {}), "years_ago_1", 0)),
                        # 去年值
                        "yearsAgo2": format_value(get_or_default(get_or_default(zichan, "alr", {}), "years_ago_2", 0)),
                        # 前年值
                        "yearsAgo3": format_value(get_or_default(get_or_default(zichan, "alr", {}), "years_ago_3", 0))
                        # 大前年值
                    },  # 资产负债率
                    "equityRatio": {
                        "currentYear": format_value(
                            get_or_default(get_or_default(zichan, "equ_rat", {}), "current_year", 0)),  # 今年值
                        "industryMedian": format_value(
                            get_or_default(get_or_default(zichan, "equ_rat", {}), "industry_median", 0)),
                        # 去年行业中位值
                        "yearsAgo1": format_value(
                            get_or_default(get_or_default(zichan, "equ_rat", {}), "years_ago_1", 0)),  # 去年值
                        "yearsAgo2": format_value(
                            get_or_default(get_or_default(zichan, "equ_rat", {}), "years_ago_2", 0)),  # 前年值
                        "yearsAgo3": format_value(
                            get_or_default(get_or_default(zichan, "equ_rat", {}), "years_ago_3", 0))  # 大前年值
                    },  # 产权比率
                    "interestCoverageRatio": {
                        "currentYear": format_value(
                            get_or_default(get_or_default(zichan, "int_cov", {}), "current_year", 0)),  # 今年值
                        "industryMedian": format_value(
                            get_or_default(get_or_default(zichan, "int_cov", {}), "industry_median", 0)),
                        # 去年行业中位值
                        "yearsAgo1": format_value(
                            get_or_default(get_or_default(zichan, "int_cov", {}), "years_ago_1", 0)),  # 去年值
                        "yearsAgo2": format_value(
                            get_or_default(get_or_default(zichan, "int_cov", {}), "years_ago_2", 0)),  # 前年값
                        "yearsAgo3": format_value(
                            get_or_default(get_or_default(zichan, "int_cov", {}), "years_ago_3", 0))
                    },  # 利息保障倍数
                    "cashShortTermDebtRatio": {
                        "currentYear": format_value(
                            get_or_default(get_or_default(zichan, "cash_to_debt", {}), "current_year", 0)),
                        # 今年值
                        "industryMedian": format_value(
                            get_or_default(get_or_default(zichan, "cash_to_debt", {}), "industry_median",
                                           0)),  # 去年行业中位值
                        "yearsAgo1": format_value(
                            get_or_default(get_or_default(zichan, "cash_to_debt", {}), "years_ago_1", 0)),
                        # 去年값
                        "yearsAgo2": format_value(
                            get_or_default(get_or_default(zichan, "cash_to_debt", {}), "years_ago_2", 0)),
                        # 前年값
                        "yearsAgo3": format_value(
                            get_or_default(get_or_default(zichan, "cash_to_debt", {}), "years_ago_3", 0))
                        # 大前年값
                    },  # 现金短债比 (%)
                    "cashCurrentLiabilitiesRatio": {
                        "currentYear": format_value(
                            get_or_default(get_or_default(zichan, "cash_flow_rat", {}), "current_year", 0)),
                        # 今年值
                        "industryMedian": format_value(
                            get_or_default(get_or_default(zichan, "cash_flow_rat", {}), "industry_median",
                                           0)),  #去年行业中位值
                        "yearsAgo1": format_value(
                            get_or_default(get_or_default(zichan, "cash_flow_rat", {}), "years_ago_1", 0)),
                        # 去年
                        "yearsAgo2": format_value(
                            get_or_default(get_or_default(zichan, "cash_flow_rat", {}), "years_ago_2", 0)),
                        # 前年
                        "yearsAgo3": format_value(
                            get_or_default(get_or_default(zichan, "cash_flow_rat", {}), "years_ago_3", 0))
                        # 大前年
                    },  # 现金流动负债比
                    "currentRatio": {
                        "currentYear": format_value_2(
                            get_or_default(get_or_default(zichan, "cur_rat", {}), "current_year", 0)),  # 今年值
                        "industryMedian": format_value_2(
                            get_or_default(get_or_default(zichan, "cur_rat", {}), "industry_median", 0)),
                        # 去年行业中位值
                        "yearsAgo1": format_value_2(
                            get_or_default(get_or_default(zichan, "cur_rat", {}), "years_ago_1", 0)),  # 去年
                        "yearsAgo2": format_value_2(
                            get_or_default(get_or_default(zichan, "cur_rat", {}), "years_ago_2", 0)),  # 前年
                        "yearsAgo3": format_value_2(
                            get_or_default(get_or_default(zichan, "cur_rat", {}), "years_ago_3", 0))  # 大前年
                    }  # 流动比率
                },
                "operationalCapacity": {  # 营运能力
                    "accReceTurTimes": {
                        "currentYear": format_value(
                            get_or_default(get_or_default(zichan, "acc_rece_tur_times", {}), "current_year",
                                           0)),  # 今年值
                        "industryMedian": format_value(get_or_default(get_or_default(zichan, "acc_rece_tur_times", {}),
                                                                      "industry_median", 0)),
                        # 去年行业中位值
                        "yearsAgo1": format_value(
                            get_or_default(get_or_default(zichan, "acc_rece_tur_times", {}), "years_ago_1", 0)),
                        # 去年值
                        "yearsAgo2": format_value(
                            get_or_default(get_or_default(zichan, "acc_rece_tur_times", {}), "years_ago_2", 0)),
                        # 前年值
                        "yearsAgo3": format_value(
                            get_or_default(get_or_default(zichan, "acc_rece_tur_times", {}), "years_ago_3", 0))
                        # 大前年值
                    },  # 应收账款周转率（次）
                    "totAssTurTimes": {
                        "currentYear": format_value(
                            get_or_default(get_or_default(zichan, "tot_ass_tur_times", {}), "current_year",
                                           0)),  # 今年值
                        "industryMedian": format_value(get_or_default(get_or_default(zichan, "tot_ass_tur_times", {}),
                                                                      "industry_median", 0)),
                        # 去年行业中位值
                        "yearsAgo1": format_value(
                            get_or_default(get_or_default(zichan, "tot_ass_tur_times", {}), "years_ago_1", 0)),
                        # 去年值
                        "yearsAgo2": format_value(
                            get_or_default(get_or_default(zichan, "tot_ass_tur_times", {}), "years_ago_2", 0)),
                        # 前年值
                        "yearsAgo3": format_value(
                            get_or_default(get_or_default(zichan, "tot_ass_tur_times", {}), "years_ago_3", 0))
                        # 大前年值
                    },  # 总资产周转率（次）
                    "stocksTurTimes": {  # 存货周转率（次）
                        "currentYear": format_value(
                            get_or_default(get_or_default(zichan, "stocks_tur_times", {}), "current_year",
                                           0)),  # 今年值
                        "industryMedian": format_value(get_or_default(get_or_default(zichan, "stocks_tur_times", {}),
                                                                      "industry_median", 0)),
                        # 去年行业中位值
                        "yearsAgo1": format_value(
                            get_or_default(get_or_default(zichan, "stocks_tur_times", {}), "years_ago_1", 0)),
                        # 去年值
                        "yearsAgo2": format_value(
                            get_or_default(get_or_default(zichan, "stocks_tur_times", {}), "years_ago_2", 0)),
                        # 前年值
                        "yearsAgo3": format_value(
                            get_or_default(get_or_default(zichan, "stocks_tur_times", {}), "years_ago_3", 0))
                    }
                },
                "profitability": {  # 盈利能力
                    "grossProfitMargin": {
                        "currentYear": format_value(get_or_default(get_or_default(zichan, "gpm", {}), "current_year",
                                                                   0)),  # 今年值
                        "industryMedian": format_value(get_or_default(get_or_default(zichan, "gpm", {}),
                                                                      "industry_median", 0)),
                        # 去年行业中位值
                        "yearsAgo1": format_value(get_or_default(get_or_default(zichan, "gpm", {}), "years_ago_1", 0)),
                        # 去年值
                        "yearsAgo2": format_value(get_or_default(get_or_default(zichan, "gpm", {}), "years_ago_2", 0)),
                        # 前年值
                        "yearsAgo3": format_value(get_or_default(get_or_default(zichan, "gpm", {}), "years_ago_3", 0))
                    },  # 毛利率 (%)
                    "sellingExpensesRatio": {
                        "currentYear": format_value(get_or_default(get_or_default(zichan, "ser", {}), "current_year",
                                                                   0)),  # 今年值
                        "industryMedian": format_value(get_or_default(get_or_default(zichan, "ser", {}),
                                                                      "industry_median", 0)),
                        # 去年行业中位值
                        "yearsAgo1": format_value(
                            format_value(get_or_default(get_or_default(zichan, "ser", {}), "years_ago_1", 0))),
                        # 去年值
                        "yearsAgo2": format_value(get_or_default(get_or_default(zichan, "ser", {}), "years_ago_2", 0)),
                        # 前年值
                        "yearsAgo3": format_value(get_or_default(get_or_default(zichan, "ser", {}), "years_ago_3", 0))
                    },  # 销售费用率 (%)
                    "financialExpensesRatio": {
                        "currentYear": format_value(get_or_default(get_or_default(zichan, "fer", {}), "current_year",
                                                                   0)),  # 今年值
                        "industryMedian": format_value(get_or_default(get_or_default(zichan, "fer", {}),
                                                                      "industry_median", 0)),
                        # 去年行业中位值
                        "yearsAgo1": format_value(get_or_default(get_or_default(zichan, "fer", {}), "years_ago_1", 0)),
                        # 去年值
                        "yearsAgo2": format_value(get_or_default(get_or_default(zichan, "fer", {}), "years_ago_2", 0)),
                        # 前年值
                        "yearsAgo3": format_value(get_or_default(get_or_default(zichan, "fer", {}), "years_ago_3", 0))
                    },  # 财务费用率 (%)
                    "administrativeExpensesRatio": {
                        "currentYear": format_value(get_or_default(get_or_default(zichan, "mer", {}), "current_year",
                                                                   0)),  # 今年值
                        "industryMedian": format_value(get_or_default(get_or_default(zichan, "mer", {}),
                                                                      "industry_median", 0)),
                        # 去年行业中位值
                        "yearsAgo1": format_value(get_or_default(get_or_default(zichan, "mer", {}), "years_ago_1", 0)),
                        # 去年值
                        "yearsAgo2": format_value(get_or_default(get_or_default(zichan, "mer", {}), "years_ago_2", 0)),
                        # 前年值
                        "yearsAgo3": format_value(get_or_default(get_or_default(zichan, "mer", {}), "years_ago_3", 0))
                    },  # 管理费用率 (%)
                    "returnOnEquity": {
                        "currentYear": format_value(get_or_default(get_or_default(zichan, "ey_roe", {}), "current_year",
                                                                   0)),  # 今年值
                        "industryMedian": format_value(get_or_default(get_or_default(zichan, "ey_roe", {}),
                                                                      "industry_median", 0)),
                        # 去年行业中位值
                        "yearsAgo1": format_value(
                            get_or_default(get_or_default(zichan, "ey_roe", {}), "years_ago_1", 0)),
                        # 去年值
                        "yearsAgo2": format_value(
                            get_or_default(get_or_default(zichan, "ey_roe", {}), "years_ago_2", 0)),
                        # 前年值
                        "yearsAgo3": format_value(
                            get_or_default(get_or_default(zichan, "ey_roe", {}), "years_ago_3", 0))
                    },  # 权益净利率 (%)
                    "netProfitMargin": {
                        "currentYear": format_value(get_or_default(get_or_default(zichan, "npm", {}), "current_year",
                                                                   0)),  # 今年值
                        "industryMedian": format_value(get_or_default(get_or_default(zichan, "npm", {}),
                                                                      "industry_median", 0)),
                        # 去年行业中位值
                        "yearsAgo1": format_value(get_or_default(get_or_default(zichan, "npm", {}), "years_ago_1", 0)),
                        # 去年值
                        "yearsAgo2": format_value(get_or_default(get_or_default(zichan, "npm", {}), "years_ago_2", 0)),
                        # 前年值
                        "yearsAgo3": format_value(get_or_default(get_or_default(zichan, "npm", {}), "years_ago_3", 0))
                    },  # 营业净利率 (%)
                    "returnOnTotalAssets": {
                        "currentYear": format_value(get_or_default(get_or_default(zichan, "ey_roa", {}), "current_year",
                                                                   0)),  # 今年值
                        "industryMedian": format_value(get_or_default(get_or_default(zichan, "ey_roa", {}),
                                                                      "industry_median", 0)),
                        # 去年行业中位值
                        "yearsAgo1": format_value(
                            get_or_default(get_or_default(zichan, "ey_roa", {}), "years_ago_1", 0)),
                        # 去年值
                        "yearsAgo2": format_value(
                            get_or_default(get_or_default(zichan, "ey_roa", {}), "years_ago_2", 0)),
                        # 前年值
                        "yearsAgo3": format_value(
                            get_or_default(get_or_default(zichan, "ey_roa", {}), "years_ago_3", 0))
                    },  # 总资产净利率 (%)
                },
            }
        }
    }

    return data


# 可匹配优惠政策（财政补贴报告） 留下
# def get_fiscal_subsidy(companyCode, orderNo, userId):
#     request_interface_name = (
#         "https://api.wfq2020.com/mini-program-index-api/fiscal_subsidies/report/fiscal_subsidies_analysic/v2/detail")
#
#     params = {
#         "interfaceCode": WeiFengQiConfig.WEIFENGQI_REPORT_INTERFACE_CODE,
#         "secretKey": WeiFengQiConfig.WEIFENGQI_REPORT_SECRET_KEY,
#         "taxpayer_id": companyCode,
#         "order_no": orderNo
#     }
#     url = f"{request_interface_name}?{urlencode(params)}"
#     data = wf_fetch_data(url, companyCode, userId)
#     # 提取数据
#     extracted_data = {
#         "fiscalSubsidy": {
#             "supportPolicy": [  # 扶持政策
#                 {
#                     "endDate": sp.get("end_date", ''),  # 政策结束日期
#                     "policyType": sp.get("policy_type", ''),  # 政策类型
#                     "projectId": sp.get("project_id", ''),  # 政策ID
#                     "documents": [  # 政策依据
#                         {
#                             "name": doc.get("name", ''),  # 政策依据名称
#                             "link": doc.get("link", '')  # 政策依据链接
#                         } for doc in sp.get("documents", [])
#                     ],
#                     "policyObject": sp.get("policy_object", ''),  # 政策对象
#                     "policyCondition": sp.get("policy_condition", ''),  # 政策条件
#                     "beginDate": sp.get("begin_date", ''),  # 政策开始日期
#                     "policySupport": sp.get("policy_support", ''),  # 政策内容
#                     "policyHint": sp.get("policy_hint", ''),  # 政策关键字
#                     "title": sp.get("title", '')  # 政策标题
#                 } for sp in data.get("data", {}).get("support_policy", [])
#             ],
#             "specializationPolicy": [  # 专精特新政策
#                 {
#                     "endDate": sp.get("end_date", ''),  # 政策结束日期
#                     "result": [  # 政策结果
#                         {
#                             "hint": res.get("hint", ''),  # 结果提示
#                             "status": res.get("status", 0)  # 结果状态
#                         } for res in sp.get("result", [])
#                     ],
#                     "policyType": sp.get("policy_type", ''),  # 政策类型
#                     "projectId": sp.get("project_id", ''),  # 政策ID
#                     "documents": [  # 政策依据
#                         {
#                             "name": doc.get("name", ''),  # 政策依据名称
#                             "link": doc.get("link", '')  # 政策依据链接
#                         } for doc in sp.get("documents", [])
#                     ],
#                     "policyObject": sp.get("policy_object", ''),  # 政策对象
#                     "policyCondition": sp.get("policy_condition", ''),  # 政策条件
#                     "beginDate": sp.get("begin_date", ''),  # 政策开始日期
#                     "policySupport": sp.get("policy_support", ''),  # 政策内容
#                     "policyHint": sp.get("policy_hint", ''),  # 政策关键字
#                     "title": sp.get("title", '')  # 政策标题
#                 } for sp in data.get("data", {}).get("specialization_policy", [])
#             ],
#             "supportPolicyAmount": data.get("data", {}).get("support_policy_amount", 0),  # 扶持补贴匹配数
#             "highTechPolicy": [  # 高新技术企业认定
#                 {
#                     "endDate": hp.get("end_date", ''),  # 政策结束日期
#                     "result": [  # 政策结果
#                         {
#                             "hint": res.get("hint", ''),  # 结果提示
#                             "status": res.get("status", 0)  # 结果状态
#                         } for res in hp.get("result", [])
#                     ],
#                     "policyType": hp.get("policy_type", ''),  # 政策类型
#                     "projectId": hp.get("project_id", ''),  # 政策ID
#                     "documents": [  # 政策依据
#                         {
#                             "name": doc.get("name", ''),  # 政策依据名称
#                             "link": doc.get("link", '')  # 政策依据链接
#                         } for doc in hp.get("documents", [])
#                     ],
#                     "policyObject": hp.get("policy_object", ''),  # 政策对象
#                     "policyCondition": hp.get("policy_condition", ''),  # 政策条件
#                     "beginDate": hp.get("begin_date", ''),  # 政策开始日期
#                     "policySupport": hp.get("policy_support", ''),  # 政策内容
#                     "policyHint": hp.get("policy_hint", ''),  # 政策关键字
#                     "title": hp.get("title", ''),  # 政策标题
#                     "intellectualProperty": {  # 知识产权
#                         "trademarkNum": hp.get("intellectual_property", {}).get("trademark_num", 0),  # 有效商标
#                         "copyrightNum": hp.get("intellectual_property", {}).get("copyright_num", 0),  # 软件著作权
#                         "patentNum": hp.get("intellectual_property", {}).get("patent_num", 0)  # 有效专利
#                     }
#                 } for hp in data.get("data", {}).get("high_tech_policy", [])
#             ],
#             "companyName": data.get("data", {}).get("company_name", ''),  # 公司名称
#             "taxpayerId": data.get("data", {}).get("taxpayer_id", ''),  # 公司税务号
#             "taxPolicyAmount": data.get("data", {}).get("tax_policy_amount", 0),  # 税收优惠匹配数
#             "subsidyAmount": data.get("data", {}).get("subsidy_amount", 0),  # 补贴金额（万元）
#             "highTechPolicyAmount": data.get("data", {}).get("high_tech_policy_amount", 0),  # 高新技术企业认定匹配数
#             "taxPolicy": [  # 税收优惠
#                 {
#                     "endDate": tp.get("end_date", ''),  # 政策结束日期
#                     "policyType": tp.get("policy_type", ''),  # 政策类型
#                     "projectId": tp.get("project_id", ''),  # 政策id
#                     "documents": [  # 政策依据
#                         {
#                             "name": doc.get("name", ''),  # 政策依据名称
#                             "link": doc.get("link", '')  # 政策依据链接
#                         } for doc in tp.get("documents", [])
#                     ],
#                     "policyObject": tp.get("policy_object", ''),  # 政策对象
#                     "policyCondition": tp.get("policy_condition", ''),  # 政策条件
#                     "beginDate": tp.get("begin_date", ''),  # 政策开始日期
#                     "policySupport": tp.get("policy_support", ''),  # 政策内容
#                     "policyHint": tp.get("policy_hint", ''),  # 政策关键字
#                     "title": tp.get("title", '')  # 政策标题
#                 } for tp in data.get("data", {}).get("tax_policy", [])
#             ],
#             "specialization_policy_amount": data.get("data", {}).get("specialization_policy_amount", 0)  # 专精特新匹配数
#         }
#     }
#
#     return extracted_data


# 企业基本信息加表格 无需授权 变更信息企业历史沿革
def get_business_analysis_WEIFENGQI(companyName, companyCode, userId):
    urls = "https://api.wfq2020.com/wuneng-web-api/v2/api/qxb/forward"

    param1 = {
        "keyword": companyName,
    }
    response1 = write_fetch_post(urls, param1, "api-1140", companyCode, userId)
    items1 = response1.get('data', {}) or {}

    param2 = {
        "name": companyName,  # 实际控制人
    }

    response2 = write_fetch_post(urls, param2, "api-1026", companyCode, userId)
    items2 = response2.get('data', {}) or {}

    param3 = {
        "keyword": companyName,  # 实际管理者
    }

    response3 = write_fetch_post(urls, param3, "api-1020", companyCode, userId)
    items3 = response3.get('data', {}) or {}

    param4 = {
        "keyword": companyName,  # 经营相关，核准日期
    }
    response4 = write_fetch_post(urls, param4, "api-1038", companyCode, userId)
    items4 = response4.get('data', {}) or {}
    current_year = datetime.now().year

    # 计算主营业务经营期限
    start_date = items4.get('startDate', '') or ''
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
    items = get_or_default(get_or_default(data, 'data', {}), 'data', {})

    mainBusiness = ''
    address = ''
    if items1 and 'items' in items1 and items1['items']:
        mainBusiness = get_or_default(items1['items'][0], 'fareScope', '')
        address = get_or_default(items1['items'][0], 'address', '')

    basicInfo = {
        "basicInfo": {
            'companyName': get_or_default(get_or_default(items, "company_info", {}), 'name', ''),
            'establishmentDate': get_or_default(get_or_default(items, "company_info", {}), 'start_date', ''),
            'registeredCapital': get_or_default(get_or_default(items, "company_info", {}), 'regist_capi', ''),
            'paidInCapital': get_or_default(get_or_default(items, "company_info", {}), 'rec_cap', ''),
            'legalRepresentative': get_or_default(get_or_default(items, "company_info", {}), 'oper_name', ''),
            'shareHolders': [
                {
                    "shareHolder": get_or_default(shareholder, 'stock_name', ''),
                    "percentage": get_or_default(shareholder, 'stock_percent', 0),
                }
                for shareholder in get_or_default(items, 'shareholder_info', [])
            ],
            'registeredAddress': get_or_default(get_or_default(items, "company_info", {}), 'address', ''),
            "mainBusiness": mainBusiness
            if get_or_default(items1, 'items', []) and len(get_or_default(items1, 'items', [])) > 0
            else '',  # 增加列表判空,  # 主营业务
            "businessLicenseExpiry": get_or_default(items, 'team_end', ''),  # 营业执照过期时间
            "registrationAddress": address
            if get_or_default(items1, 'items', []) and len(get_or_default(items1, 'items', [])) > 0
            else '',  # 增加列表判空,  # 企业通信地址
            "annualInspectionDate": get_or_default(items4, 'checkDate', ''),  # 年审时间
            "businessScope": get_or_default(get_or_default(items, "company_info", {}), 'scope', ''),  # 经营范围
            "actualMainBusiness": get_or_default(get_or_default(items, "company_info", {}), 'industry_name', ''),
            # 实际主营业务
            "mainBusinessPeriod": main_business_period,  # 主营业务经营期限
            "mainBusinessChanges": len(get_or_default(items, 'eci_change_info', [])),  # 主营业务变更次数
            "mainBusinessChangeItems": [
                {
                    "changeItem": get_or_default(change, 'project_name_std', ''),
                    "createTime": get_or_default(change, 'project_name', ''),
                    "contentBefore": get_or_default(change, 'before_info', []),
                    "contentAfter": get_or_default(change, 'after_info', []),
                    "changeTime": get_or_default(change, 'change_date', '')
                }
                for change in get_or_default(items, "eci_change_info", [])  # 主营业务变更项目
            ],
            "actualControllerPerson": get_or_default(items2, "entityName", ''),  # 实际控制人
            "actualManager": [
                {
                    "name": get_or_default(item, 'beneficiary', '')
                }
                for item in get_or_default(items3, "items", [])
            ]
        }
    }
    return basicInfo


# 资质证书
def get_accreditation(token, companyCode, userId):
    request_interface_name = "http://open.api.tianyancha.com/services/open/m/certificate/2.0"
    url = f"{request_interface_name}?name={companyCode}"
    data = fetch_data(url, token, companyCode, userId)
    result = data.get('result', {}) or {}
    items = result.get('items', []) or []

    certificate_info = {
        "certificateList": [
            {
                "certificateNumber": get_or_default(item, 'certNo', ''),
                "UUID": get_or_default(item, 'id', ''),
                "certificateType": get_or_default(item, 'certificateName', ''),
                "issueDate": get_or_default(item, 'startDate', ''),
                "expiryDate": get_or_default(item, 'endDate', ''),
                "details": [
                    {
                        "content": get_or_default(detail, 'content', ''),
                        "title": get_or_default(detail, 'title', '')
                    }
                    for detail in get_or_default(item, 'detail', [])
                ]
            }
            for item in (items or [])  # 遍历 items 列表
        ]
    }

    return certificate_info


# 上市公司
def get_isListes(token, companyCode, userId):
    request_interface_name = "http://open.api.tianyancha.com/services/open/stock/list"
    url = f"{request_interface_name}?keyword={companyCode}"
    data = fetch_data(url, token, companyCode, userId)
    listingStatusRecord = {
        "isListed": [
            {
                "listingStatus": get_or_default(item, 'listingStatus', '')
            }
            for item in get_or_default(get_or_default(data, 'result', {}), 'items', [])  # 遍历 items 列表
        ]
    }

    return listingStatusRecord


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

    top_suppliers = get_or_default(get_or_default(get_or_default(datas, 'data', {}), 'supplier_info', {}),
                                   'supplier_info', [])
    product_info = get_or_default(get_or_default(get_or_default(datas, 'data', {}), 'product_info', {}), 'sales_info',
                                  [])
    sss = get_or_default(get_or_default(datas, 'data', {}), 'customer_info', {})

    # 创建一个字典来快速查找产品信息
    product_map = {product['name']: product for product in product_info}

    top_ten_suppliers_info = [
        {
            'supplierName': get_or_default(get_or_default(items, 'supplier', {}), 'company_name', ''),
            'cooperationYears': "大于3年",  # 合作年限
            'settlementPeriod': "",  # 结算周期
            'proportion': get_or_default(items, 'amt_proportion', 0),  # 占比
            'futureCooperationDirections': get_or_default(items, 'stability_of_major_supplier', 0),  # 未来合作方向
            "isRelation": get_or_default(items, 'is_related_party', False),  # 是否关联企业
            'totalAmount': get_or_default(items, 'amt_purchase', 0)
        }
        for items in (top_suppliers[:10] or [])
    ]

    # 将产品信息插入到每个供应商信息中
    for supplier_info in top_ten_suppliers_info:
        supplier_name = supplier_info['supplierName']
        if supplier_name in product_map:
            product_details = product_map[supplier_name]
            supplier_info['supplyProducts'] = get_or_default(product_details, 'name', '')
            supplier_info['lastYearSupplyNums'] = get_or_default(product_details, 'trade_num', '')

    customer_all_data = {
        "customerAllData": {
            "topTenSuppliersInfo": top_ten_suppliers_info,
            "bottomTenCustomersInfo": [
                {
                    'customerName': get_or_default(get_or_default(items, 'name', {}), 'company_name', ''),
                    'cooperationYears': "大于3年",
                    'settlementPeriod': "",  # 结算周期
                    'salesProducts': '',
                    # 销售产品
                    'lastYearSaleNums': '',  # 上年销售数量
                    'proportion': get_or_default(items, 'amt_proportion', ''),  # 占比
                    'futureCooperationDirections': get_or_default(sss, 'customer_stability', 0),
                    "isRelation": get_or_default(items, 'is_related_party', False),  # 是否关联企业
                    'totalAmount': get_or_default(items, 'amount', {})  # 累计销售金额，单位：人民币
                }
                for items in (sss.get('main_customer_info', [])[:10] or [])
            ],
        }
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


# 新闻舆情
def get_news_opinion(token, companyCode, userId):
    request_interface_name = "http://open.api.tianyancha.com/services/open/ps/news/2.0"
    url = f"{request_interface_name}?name={companyCode}"
    data = fetch_data(url, token, companyCode, userId)
    items = get_or_default(get_or_default(data, 'result', {}), 'items', [])
    news_opinion = {
        "newsSentiment": [
            {
                "dataSource": get_or_default(item, 'website', ''),
                "abstracts": get_or_default(item, 'abstracts', ''),
                "newsIdentifier": get_or_default(item, 'docid', ''),
                "publicationTime": timestamp_to_chinese_date(get_or_default(item, 'rtm', '')),
                "title": get_or_default(item, 'title', ''),
                "newsLink": get_or_default(item, 'url', ''),
                "tags": get_or_default(item, 'tags', []),
                "sentimentClassification": '正面' if get_or_default(item, 'emotion', '') == 1 else
                '中性' if get_or_default(item, 'emotion', '') == 0 else '负面'

            }
            for item in (items or [])
        ]
    }

    return news_opinion


# 企业工商信息 0.15
def get_business_data(token, companyCode, userId):
    request_interface_name = "http://open.api.tianyancha.com/services/open/ic/baseinfo/normal"
    url = f"{request_interface_name}?keyword={companyCode}"
    data = fetch_data(url, token, companyCode, userId)
    result = data.get('result', {}) or {}
    businessInformation = {
        "businessRegistrationInfo": {
            "staffSizeRange": get_or_default(result, 'staffNumRange', ''),
            "businessStartDate": timestamp_to_chinese_date(get_or_default(result, 'fromTime', '')),
            "legalPersonType": '人' if get_or_default(result, 'type', '') == 1 else '公司',
            "stockName": get_or_default(result, 'bondName', ''),
            "companyId": get_or_default(result, 'id', ''),
            "isMicroEnterprise": '不是' if get_or_default(result, 'isMicroEnt', '') == 0 else '是',
            "previousStockName": get_or_default(result, 'usedBondName', ''),
            "registrationNumber": get_or_default(result, 'regNumber', ''),
            "enterpriseScorePermyriad": get_or_default(result, 'percentileScore', ''),
            "registeredCapital": get_or_default(result, 'regCapital', ''),
            "companyName": get_or_default(result, 'name', ''),
            "registrationAuthority": get_or_default(result, 'regInstitute', ''),
            "registeredAddress": get_or_default(result, 'regLocation', ''),
            "industry": get_or_default(result, 'industry', ''),
            "approvalDate": timestamp_to_chinese_date(get_or_default(result, 'approvedTime', '')),
            "socialSecurityEmployees": get_or_default(result, 'socialStaffNum', ''),
            "enterpriseTags": get_or_default(result, 'tags', ''),
            "taxpayerIdentificationNumber": get_or_default(result, 'taxNumber', ''),
            "businessScope": get_or_default(result, 'businessScope', ''),
            "englishName": get_or_default(result, 'property3', ''),
            "shortName": get_or_default(result, 'alias', ''),
            "organizationCode": get_or_default(result, 'orgNumber', ''),
            "enterpriseStatus": get_or_default(result, 'regStatus', ''),
            "establishmentDate": timestamp_to_chinese_date(get_or_default(result, 'estiblishTime', '')),
            "updateDate": timestamp_to_chinese_date(get_or_default(result, 'updateTimes', '')),
            "stockType": get_or_default(result, 'bondType', ''),
            "legalRepresentative": get_or_default(result, 'legalPersonName', ''),
            "businessEndDate": timestamp_to_chinese_date(get_or_default(result, 'toTime', '')),
            "paidInRegisteredCapital": get_or_default(result, 'actualCapital', ''),
            "companyType": get_or_default(result, 'companyOrgType', ''),
            "formationType": '个人经营' if get_or_default(result, 'compForm', '') == 1 else '家庭经营',
            "provinceAbbreviation": get_or_default(result, 'base', ''),
            "unifiedSocialCreditCode": get_or_default(result, 'creditCode', ''),
            "formerNames": get_or_default(result, 'historyNames', ''),
            "formerNameList": get_or_default(result, 'historyNameList', []),
            "cancellationDate": timestamp_to_chinese_date(get_or_default(result, 'cancelDate', '')),
            "cancellationReason": get_or_default(result, 'cancelReason', ''),
            "revocationDate": timestamp_to_chinese_date(get_or_default(result, 'revokeDate', '')),
            "revocationReason": get_or_default(result, 'revokeReason', ''),
            "nationalEconomicIndustryClassificationCategory": get_or_default(get_or_default(result, 'industryAll', {}),
                                                                             'category', ''),
            "nationalEconomicIndustryClassificationMajorCategory": get_or_default(
                get_or_default(result, 'industryAll', {}), 'categoryBig', ''),
            "nationalEconomicIndustryClassificationIntermediateCategory": get_or_default(
                get_or_default(result, 'industryAll', {}), 'categoryMiddle', ''),
            "nationalEconomicIndustryClassificationMinorCategory": get_or_default(
                get_or_default(result, 'industryAll', {}), 'categorySmall', '')
        }
    }
    return businessInformation


# 企业科创分
def get_code(token, companyCode, userId):
    tokens = TianYanChaConfig.TIANYAN_JUHE_TOKEN
    request_interface_name = "http://open.api.tianyancha.com/services/open/ipr/score"
    url = f"{request_interface_name}?keyword={companyCode}"
    data = fetch_data(url, tokens, companyCode, userId)
    code = get_or_default(get_or_default(data, 'result', {}), 'scienceAndTechnologyScore', 0)
    profileTagJson = get_or_default(get_or_default(data, 'result', {}), 'profileTagJson', '')

    code = {
        "enterpriseInnovationScore": code,
        "profileTagJson": profileTagJson

    }
    return code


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
    items = data.get('data', {}) or {}

    # 提取银税互动数据并计算总贷款金额
    silverTaxInteractionVOPageResult = [
        {
            "bankName": get_or_default(item, 'bankName', ''),  # 银行名称
            "bankProductName": get_or_default(item, 'bankProductName', ''),  # 产品名称
            "declarationDate": get_or_default(item, 'declarationDate', ''),  # 申请（授信）日期
            "loanAmount": format_value(get_or_default(item, 'loanAmount', 0)),  # 贷款金额
            "loanBalance": format_value(get_or_default(item, 'loanBalance', 0)),  # 贷款余额
            "dateRange": "48个月"  # 日期范围
        }
        for item in get_or_default(items, 'silverTaxInteractionVOPageResult', [])
    ]

    # 计算总贷款金额
    totalLoanAmount = sum(
        format_value(get_or_default(item, 'loanAmount', 0))
        for item in get_or_default(items, 'silverTaxInteractionVOPageResult', [])
    )

    parsedTaxData = {
        "parsedTaxInfo":
            {
                "taxCompanyBasicInfo": [
                    {
                        "startOperationDate": get_or_default(item, 'startOperationDate', ''),
                        "mainBusinessPeriod": get_or_default(item, 'endOperationDate', ''),  # 生产经营日期止
                        "financeManagerName": get_or_default(item, 'financeManagerName', ''),  # 财务负责人姓名
                        "taxpayerType": get_or_default(item, 'taxpayerType', ''),  # 纳税人种类
                    }
                    for item in get_or_default(items, 'taxCompanyBasicInfoDtoPageResult', [])
                ],
                "taxCompanyShareholder": [
                    {
                        "shareHolder": get_or_default(item, 'shareholderName', ''),
                        "percentage": get_or_default(item, 'sharesRate', ''),
                    }
                    for item in get_or_default(items, 'taxCompanyShareholderDtoPageResult', [])
                ],
                "taxCompanyCreditLevel": [
                    {
                        "taxRating": get_or_default(item, 'creditLevel', '')  # 纳税信用等级
                    }
                    for item in get_or_default(items, 'taxCompanyCreditLevelDtoPageResult', [])
                ],
                "silverTaxInteractionVOPageResult": silverTaxInteractionVOPageResult,  # 银税互动数据
                "totalLoanAmount": totalLoanAmount  # 授信总额度
            }
    }

    return parsedTaxData


# 税票据分析接口-v2.24 主营产品及主导业务分析
def get_invoice_data(companyCode, orderNo, userId):
    request_interface_name = "https://api.wfq2020.com/wuneng-web-api/v2/api/huacheng/analysis"

    params = {
        "interfaceCode": WeiFengQiConfig.WEIFENGQI_REPORT_INTERFACE_CODE,
        "secretKey": WeiFengQiConfig.WEIFENGQI_REPORT_SECRET_KEY,
        "taxpayerId": companyCode,
        "orderNo": orderNo
    }
    url = f"{request_interface_name}?{urlencode(params)}"
    data = wf_fetch_data(url, companyCode, userId)
    items = data.get('data', {}) or {}
    result = items.get('dzLas2yGoodsNameManaYearsValInvAmtInclTaxPropEyList', []) or []

    business_analysis_data = {
        "businessAnalysis":
            [
                {
                    'year': get_or_default(item, 'year', ''),  # 年份
                    'productName': get_or_default(item, 'name', ''),  # 产品名称
                    'taxAmt': get_or_default(item, 'taxAmt', 0),  # 有效开票含税金额
                    'taxRate': get_or_default(item, 'taxRate', 0),  # 占比
                    'operatingYears': get_or_default(item, 'taxAmtInclTax', 0),  # 经营年限

                }
                for item in (result or [])
            ]
    }

    return business_analysis_data  # 返回包含业务分析数据的字典


# 融资服务报告 产品银行推荐
# def get_finance_product_report(companyCode, orderNo, userId):
#     request_interface_name = "https://api.enterpriseservice.cn/mini-program-index-api/indexes/product_match_info"
#     params = {
#         "interfaceCode": WeiFengQiConfig.WEIFENGQI_REPORT_INTERFACE_CODE,
#         "secretKey": WeiFengQiConfig.WEIFENGQI_REPORT_SECRET_KEY,
#         "taxpayer_id": companyCode,
#         "order_no": orderNo,
#         "pageSize": 500
#     }
#
#     url = f"{request_interface_name}?{urlencode(params)}"
#     data = wf_fetch_data(url, companyCode, userId)
#     items = data.get('data', {})
#
#     FinanceProductReport = {
#         "financeProductReport":  # 产品推荐
#             [
#                 {
#                     "code": item.get('code', ''),  # 产品编码
#                     "productLogo": item.get('product_logo', ''),  # 产品logo
#                     "maxLoan": item.get('max_loan', ''),  # 最大额度（单位：万元）
#                     "hintWords": item.get('hint_words', []),  # 匹配提示
#                     "judgeState": '通过' if item.get('judge_state', 0) == 1
#                     else '不通过' if item.get('judge_state', 0) == -1
#                     else '未判断' if item.get('judge_state', 0) == -2
#                     else '未知',
#                     "productName": item.get('product_name', ''),  # 产品名称
#                     "linkUrl": item.get('link_url', ''),  # 产品进件地址
#                     "evaluate": item.get('evaluate', []),  # 预估额度（单位：万元）（数组形式代表范围）（也可能是一个具体的值）
#                     "interestRate": item.get('interest_rate', ''),  # 产品利率范围
#                     "interestRateTypeName": item.get('interest_rate_type_name', ''),  # 产品利率计算方式,(年利率、月利率、日利率)
#                     "repayPeriod": item.get('repay_period', ''),  # 还款周期（单位：月）
#                     "repayMethod": item.get('repay_method', []),  # 还款方式
#                 }
#                 for item in items.get('result', [])
#             ]
#     }
#
#     return FinanceProductReport


#   企业基本信息天眼查
def get_business_analysis_TY(token, companyCode, userId):
    request_interface_name = "http://open.api.tianyancha.com/services/open/ic/baseinfoV2/2.0"  # 企业基本信息
    url = f"{request_interface_name}?keyword={companyCode}"
    data = fetch_data(url, token, companyCode, userId)
    result = data.get('result', {}) or {}

    # request_interface_name1 = "http://open.api.tianyancha.com/services/open/ic/contact"  # 联系人信息
    #
    # url1 = f"{request_interface_name1}?keyword={companyCode}"
    # data1 = fetch_data(url1, token, companyCode, userId)
    # result1 = data1.get('result', {}) or {}

    request_interface_name2 = "http://open.api.tianyancha.com/services/open/ic/holder/2.0"  # 股东信息

    url2 = f"{request_interface_name2}?keyword={companyCode}"
    data2 = fetch_data(url2, token, companyCode, userId)
    result2 = data2.get('result', {}) or {}

    request_interface_name3 = "http://open.api.tianyancha.com/services/open/ic/actualControl/3.0"  # 疑似实际控制人

    url3 = f"{request_interface_name3}?keyword={companyCode}"
    data3 = fetch_data(url3, token, companyCode, userId)
    result3 = data3.get('result', {}) or {}

    request_interface_name4 = "http://open.api.tianyancha.com/services/v4/open/logo"  # 公司logo
    url4 = f"{request_interface_name4}?keyword={companyCode}"
    data4 = fetch_data(url4, token, companyCode, userId)
    logo_url = data4.get('result', '') or ''

    # 获取经营开始时间
    business_start_time = get_or_default(result, 'fromTime', '')
    if business_start_time and business_start_time != 'null':
        business_start_time = int(business_start_time)
        start_date = datetime.fromtimestamp(business_start_time / 1000)
        current_year = datetime.now().year
        start_year = start_date.year
        business_period = current_year - start_year
    else:
        business_period = '未知'

    businessInformation = {
        "businessRegistrationInfo": {
            "companyName": get_or_default(result, 'name', ''),  # 企业名称
            "logoUrl": logo_url,  # 公司logo地址
            "taxpayerIdentificationNumber": get_or_default(result, 'taxNumber', ''),  # 税号
            "unifiedSocialCreditCode": get_or_default(result, 'creditCode', ''),  # 统一社会信用代码
            "formerNames": get_or_default(result, 'historyNames', ''),  # 曾用名
            "legalRepresentative": get_or_default(result, 'legalPersonName', ''),  # 法人名称
            "registeredCapital": get_or_default(result, 'regCapital', ''),  # 注册资金
            "establishmentDate": timestamp_to_chinese_date(get_or_default(result, 'estiblishTime', '')),  # 成立日期
            "businessStartDate": timestamp_to_chinese_date(get_or_default(result, 'fromTime', '')),  # 经营开始时间
            "enterpriseStatus": get_or_default(result, 'regStatus', ''),  # 企业状态
            "phoneNumber": get_or_default(result, 'phoneNumber', ''),  # 企业联系方式
            "email": get_or_default(result, 'email', ''),  # 邮箱
            "websiteList": get_or_default(result, 'websiteList', ''),  # 网址
            "registrationAuthority": get_or_default(result, 'regInstitute', ''),  # 登记机关
            "registeredAddress": get_or_default(result, 'regLocation', ''),  # 注册地址
            "paidInRegisteredCapital": get_or_default(result, 'actualCapital', ''),  # 实收注册资本
            "shareHolders": [
                {
                    "shareHolder": get_or_default(shareholder, 'name', ''),  # 股东名称
                    "capitalActl": [
                        {
                            "capitalActlMoney": get_or_default(capitalActl, 'amomon', ''),  # 出资金额
                            "time": get_or_default(capitalActl, 'time', ''),  # 出资时间
                            "percent": get_or_default(capitalActl, 'percent', ''),  # 占比
                            "paymet": get_or_default(capitalActl, 'paymet', ''),  # 实缴方式
                        }
                        for capitalActl in get_or_default(shareholder, 'capitalActl', [])
                    ],  # 实缴信息
                    "capital": [
                        {
                            "capitalMoney": get_or_default(capital, 'amomon', ''),  # 出资金额
                            "time": get_or_default(capital, 'time', ''),  # 出资时间
                            "percent": get_or_default(capital, 'percent', ''),  # 占比
                            "paymet": get_or_default(capital, 'paymet', ''),  # 认缴方式
                        }
                        for capital in get_or_default(shareholder, 'capital', [])
                    ]  # 认缴信息
                }
                for shareholder in get_or_default(result2, 'items', [])
            ],
            "industry": get_or_default(result, 'industry', ''),  # 主营业务
            "mainBusinessPeriod": business_period,  # 经营期限
            "approvalDate": timestamp_to_chinese_date(get_or_default(result, 'approvedTime', '')),  # 工商年检日期
            "businessScope": get_or_default(result, 'businessScope', ''),  # 经营范围
            "actualControllerPerson": [  # 实际控制人
                {
                    "actualControllerPersonName": get_or_default(item, 'name', ''),  # 实际控制人姓名
                    "ratio": get_or_default(item, 'ratio', 0.0)  # 实际控制人占比
                }
                for item in get_or_default(result3, "actualControllerList", [])
            ],  # 实际控制人
            "staffSizeRange": get_or_default(result, 'staffNumRange', ''),  # 人员规模
            "enterpriseScorePermyriad": get_or_default(result, 'percentileScore', 0),  # 企业评分

        }
    }

    return businessInformation


# 知识产权
def get_intellectual_property(token, companyCode, userId):
    request_interface_name = "http://open.api.tianyancha.com/services/open/cb/ipr/3.0"  # 知识产权
    url = f"{request_interface_name}?keyword={companyCode}"
    tokens = TianYanChaConfig.TIANYAN_JUHE_TOKEN
    data = fetch_data(url, tokens, companyCode, userId)
    results = data.get('result', {}) or {}

    request_interface_name1 = "http://open.api.tianyancha.com/services/open/ipr/publicWeChat/2.0"  # 微信公众号信息
    url1 = f"{request_interface_name1}?keyword={companyCode}"
    data1 = fetch_data(url1, token, companyCode, userId)
    results1 = data1.get('result', {}) or {}

    request_interface_name2 = "http://open.api.tianyancha.com/services/v4/open/getPledgeReg"  # 知识产权出质
    url2 = f"{request_interface_name2}?keyword={companyCode}"
    data2 = fetch_data(url2, token, companyCode, userId)
    results2 = data2.get('result', {}) or {}
    intellectualProperty = {
        "intellectualProperty": {  # 知识产权
            "trademarkInfoList": [  # 商标信息
                {
                    "status": get_or_default(item, 'status', ''),  # 状态
                    "tmName": get_or_default(item, 'tmName', ''),  # 商标名称
                    "intCls": get_or_default(item, 'status', ''),  # 国际分类
                    "category": get_or_default(item, 'category', ''),  # 商标流程
                    "tmPic": get_or_default(item, 'tmPic', ''),  # 商标图片
                    "appDate": timestamp_to_chinese_date(get_or_default(item, 'appDate', '')),  # 申请日期
                }
                for item in get_or_default(results, 'tmList', [])
            ],
            "trademarkInfoCount": len(get_or_default(results, 'tmList', [])) if get_or_default(results,
                                                                                               'tmList', []) else 0,
            # 商标数量
            "patentInfoList": [  # 专利/国籍专利信息
                {
                    "mainCatNum": get_or_default(item, 'mainCatNum', ''),  # 主分类号
                    "pubNumber": get_or_default(item, 'pubNumber', ''),  # 申请公布号
                    "appNumber": get_or_default(item, 'appNumber', ''),  # 申请号
                    "title": get_or_default(item, 'title', ''),  # 名称
                    "patentName": get_or_default(item, 'patentName', ''),  # 专利
                    "patentType": get_or_default(item, 'patentType', ''),  # 专利类型
                    "inventor": get_or_default(item, 'inventor', ''),  # 发明人
                    "agency": get_or_default(item, 'agency', ''),  # 代理机构
                    "imgUrl": get_or_default(item, 'imgUrl', ''),  # 图片URL
                    "applicationPublishTime": timestamp_to_chinese_date(
                        get_or_default(item, 'applicationPublishTime', '')),
                    "address": get_or_default(item, 'address', ''),  # 地址
                    # 申请公布日
                }
                for item in get_or_default(results, 'patentList', [])
            ],
            'patentInfoCount': len(get_or_default(results, 'patentList', [])) if get_or_default(results,
                                                                                                'patentList',
                                                                                                []) else 0,
            # 专利数量
            "websiteRegistrationList": [  # 网站备案
                {
                    "webSite": [
                        {
                            "examineDate": timestamp_to_chinese_date(get_or_default(items, 'examineDate', '')),  # 检查时间
                            "companyType": get_or_default(items, 'companyType', ''),  # 公司类型
                            "webName": get_or_default(items, 'webName', ''),  # 网站名称
                            "ym": get_or_default(items, 'ym', ''),  # 域名
                            "license": get_or_default(items, 'license', ''),  # 许可证号
                            "companyName": get_or_default(items, 'companyName', ''),  # 公司名
                        }
                        if isinstance(items, dict) else {}  # 如果不是字典则返回空字典
                        for items in (get_or_default(item, 'webSite', []) or [])
                    ]
                }
                for item in get_or_default(results, 'icpList', [])
            ],
            "websiteRegistrationCount": len(get_or_default(results, 'icpList', [])) if get_or_default(results,
                                                                                                      'icpList',
                                                                                                      []) else 0,
            "WeChatAccountList": [  # 微信公众号信息
                {
                    "codeImg": get_or_default(item, 'codeImg', ''),  # 公众号二维码
                    "publicNum": get_or_default(item, 'publicNum', ''),  # 微信公众号
                    "title": get_or_default(item, 'title', ''),  # 公众号名称
                    "titleImgURL": get_or_default(item, 'titleImgURL', ''),  # 公众号logo
                    "recommend": get_or_default(item, 'recommend', ''),  # 功能介绍
                }
                for item in get_or_default(results1, 'items', [])
            ],
            "WeChatAccountCount": get_or_default(results1, 'total', 0) if get_or_default(results1, 'total', 0) else 0,
            "intellectualPropertyPledgeInfoList": [  # 知识产权出质
                {
                    "pledgorName": get_or_default(item, 'pledgorName', ''),  # 出质人
                    "iprName": get_or_default(item, 'iprName', ''),  # 名称
                    "pledgorType": '公司' if get_or_default(item, 'pledgorType', '') == 1 else '个人',  # 出质类型
                    "pledgeRegPeriod": get_or_default(item, 'pledgeRegPeriod', ''),  # 质权登记期限
                    "iprCertificateNum": get_or_default(item, 'iprCertificateNum', ''),  # 知识产权登记证号
                    "pledgeeType": '公司' if get_or_default(item, 'pledgeeType', '') == 1 else '个人',  # 质权人类型
                }
                for item in get_or_default(results2, 'items', [])
            ],
            "intellectualPropertyPledgeCount": get_or_default(results2, 'total', 0) if get_or_default(results2,
                                                                                                      'total',
                                                                                                      0) else 0,
            "copyrightWorksList": [  # 作品著作权
                {
                    "regTime": timestamp_to_chinese_date(get_or_default(item, 'regTime', '')),  # 登记日期
                    "authorNationality": get_or_default(item, 'authorNationality', ''),  # 著作权人姓名/名称
                    "publishTime": timestamp_to_chinese_date(get_or_default(item, 'publishTime', '')),  # 发布日期
                    "regNum": get_or_default(item, 'regNum', ''),  # 登记号
                    "finishTime": timestamp_to_chinese_date(get_or_default(item, 'finishTime', '')),  # 创作完成日期
                    "type": get_or_default(item, 'type', ''),  # 作品类别
                    "fullName": get_or_default(item, 'fullName', ''),  # 作品名称
                }
                for item in get_or_default(results, 'copyRegWorksList', [])
            ],
            "copyrightWorksCount": len(get_or_default(results, 'copyRegWorksList', [])) if get_or_default(results,
                                                                                                          'copyRegWorksList',
                                                                                                          []) else 0,
            "softwareCopyrightList": [  # 软件著作权
                {
                    "regTime": timestamp_to_chinese_date(get_or_default(item, 'regTime', '')),  # 登记日期
                    "publishTime": timestamp_to_chinese_date(get_or_default(item, 'publishTime', '')),
                    # 首次发表日期
                    "authorNationality": get_or_default(item, 'authorNationality', ''),  # 著作权人
                    "simpleName": get_or_default(item, 'simpleName', ''),  # 简称
                    "regNum": get_or_default(item, 'regNum', ''),  # 登记号
                    "catNum": get_or_default(item, 'catNum', ''),  # 分类号
                    "fullName": get_or_default(item, 'fullName', ''),  # 全称
                    "version": get_or_default(item, 'version', ''),  # 版本号
                }
                for item in get_or_default(results, 'copyRegList', [])
            ],
            "softwareCopyrightCount": len(get_or_default(results, 'copyRegList', [])) if get_or_default(results,
                                                                                                        'copyRegList',
                                                                                                        []) else 0,
        }
    }

    return intellectualProperty


# 经营风险
def get_manage_risk_info(token, companyCode, userId):
    request_interface_name = "http://open.api.tianyancha.com/services/open/cb/ic/2.0"  # 工商信息
    url = f"{request_interface_name}?keyword={companyCode}"
    tokens = TianYanChaConfig.TIANYAN_JUHE_TOKEN
    data = fetch_data(url, tokens, companyCode, userId)
    results = data.get('result', {}) or {}

    request_interface_name1 = "http://open.api.tianyancha.com/services/open/mr/landMortgage/2.0"  # 土地抵押
    url1 = f"{request_interface_name1}?keyword={companyCode}"
    data1 = fetch_data(url1, token, companyCode, userId)
    results1 = data1.get('result', {}) or {}

    request_interface_name2 = "http://open.api.tianyancha.com/services/open/mr/ownTax/2.0"  # 欠税公告
    url2 = f"{request_interface_name2}?keyword={companyCode}"
    data2 = fetch_data(url2, token, companyCode, userId)
    results2 = data2.get('result', {}) or {}

    request_interface_name3 = "http://open.api.tianyancha.com/services/open/mr/taxContravention/2.0"  # 税收违法
    url3 = f"{request_interface_name3}?keyword={companyCode}"
    data3 = fetch_data(url3, token, companyCode, userId)
    results3 = data3.get('result', {}) or {}

    request_interface_name4 = "http://open.api.tianyancha.com/services/v4/open/publicNotice"  # 公示催告
    url4 = f"{request_interface_name4}?keyword={companyCode}"
    data4 = fetch_data(url4, token, companyCode, userId)
    results4 = data4.get('result', {}) or {}

    request_interface_name5 = "https://open.api.tianyancha.com/services/open/risk/riskInfo/2.0"  # 天眼风险
    url5 = f"{request_interface_name5}?keyword={companyCode}"
    data5 = fetch_data(url5, token, companyCode, userId)
    results5 = data5.get('result', {}) or {}

    riskList = get_or_default(results5, 'riskList', [])
    # 自身风险
    selfRisk = {}
    # 周边风险
    aroundRisk = {}
    # 历史风险
    historyRisk = {}
    # 预警提醒
    alertRisk = {}
    for item in riskList:
        if item["name"] == "自身风险":
            selfRisk = item
        if item["name"] == "周边风险":
            aroundRisk = item
        if item["name"] == "历史风险":
            historyRisk = item
        if item["name"] == "预警提醒":
            alertRisk = item

    manage_risk_info = {
        "manageRisk": {  # 经营风险
            "chattelMortgageInfoList": [  # 动产抵押
                {
                    "base": get_or_default(item, 'base', ''),  # 省份简称
                    "regNum": get_or_default(item, 'regNum', ''),  # 登记编号
                    "regDate": timestamp_to_chinese_date(get_or_default(item, 'regDate', '')),  # 登记日期
                    "publishDate": timestamp_to_chinese_date(get_or_default(item, 'publishDate', '')),  # 公示日期
                    "status": get_or_default(item, 'status', ''),  # 状态
                    "regDepartment": get_or_default(item, 'regDepartment', ''),  # 登记机关
                    "type": get_or_default(item, 'type', ''),  # 被担保债权种类
                    "amount": get_or_default(item, 'amount', ''),  # 被担保债权数额
                    "term": get_or_default(item, 'term', ''),  # 债务人履行债务的期限
                    "scope": get_or_default(item, 'scope', ''),  # 担保范围
                    "cancelDate": timestamp_to_chinese_date(get_or_default(item, 'cancelDate', '')),  # 注销日期
                    "cancelReason": get_or_default(item, 'cancelReason', ''),  # 注销原因
                    "changeList": [  # 变更
                        {
                            "changeDate": timestamp_to_chinese_date(get_or_default(items, 'changeDate', '')),  # 变更日期
                            "changeContent": get_or_default(items, 'changeContent', ''),  # 变更内容
                        }
                        for items in get_or_default(item, 'changeList', [])
                    ],
                    "pawnList": [  # 抵押物品
                        {
                            "pawnName": get_or_default(items, 'pawnName', ''),  # 名称
                            "ownership": get_or_default(items, 'ownership', ''),  # 所有权
                            "detail": get_or_default(items, 'detail', ''),  # 详细
                        }
                        for items in get_or_default(item, 'pawnList', [])
                    ],
                    "peopleList": [  # 抵押人
                        {
                            "peopleName": get_or_default(items, 'peopleName', ''),  # 抵押权人名称
                            "licenseType": get_or_default(items, 'licenseType', ''),  # 抵押权人证照/证件类型
                            "licenseNum": get_or_default(items, 'licenseNum', ''),  # 证照/证件号码
                        }
                        for items in get_or_default(item, 'peopleList', [])
                    ],
                }
                for item in get_or_default(results, 'mortList', [])
            ],
            "chattelMortgageInfoCount": len(get_or_default(results, 'mortList', [])) if get_or_default(results,
                                                                                                       'mortList',
                                                                                                       []) else 0,
            # 动产抵押数量
            "liquidatingInfo": {  # 清算信息
                "manager": get_or_default(get_or_default(results, 'liquidatingInfo', {}), 'manager', ''),  # 清算组负责人
                "member": get_or_default(get_or_default(results, 'liquidatingInfo', {}), 'member', ''),  # 清算成员名称
            },
            "liquidatingCount": 1 if get_or_default(results, 'liquidatingInfo', {}) else 0,  # 清算数量
            "simpleCancellationInfoList": {  # 简易注销
                "companyName": get_or_default(get_or_default(results, 'briefCancel', {}), 'company_name', ''),  # 公司名称
                "regNum": get_or_default(get_or_default(results, 'briefCancel', {}), 'reg_num', ''),  # 登记号码
                "creditCode": get_or_default(get_or_default(results, 'briefCancel', {}), 'credit_code', ''),  # 统一社会信用代码
                "announcementTerm": get_or_default(get_or_default(results, 'briefCancel', {}), 'announcement_term', ''),
                # 公告期
                "regAuthority": get_or_default(get_or_default(results, 'briefCancel', {}), 'reg_authority', ''),  # 登记机关
                "briefCancelResult": get_or_default(get_or_default(results, 'briefCancel', {}), 'brief_cancel_result',
                                                    ''),  # 简易注销结果
            },
            "simpleCancellationInfoCount": 1 if get_or_default(results, 'briefCancel', {}) else 0,  # 简易注销数量
            "landMortgageInfoList": [  # 土地抵押
                {
                    "landLoc": get_or_default(item, 'land_loc', ''),  # 地点
                    "mortgageArea": get_or_default(item, 'mortgageArea', ''),  # 抵押面积（公顷）
                    "endDate": timestamp_to_chinese_date(get_or_default(item, 'endDate', '')),  # 结束时间
                    "landAministrativeArea": get_or_default(item, 'landAministrativeArea', ''),  # 行政区
                    "mortgageToUser": get_or_default(item, 'mortgageToUser', ''),  # 抵押土地用途
                    "startDate": timestamp_to_chinese_date(get_or_default(item, 'startDate', '')),  # 开始时间
                }
                for item in get_or_default(results1, 'items', [])
            ],
            "landMortgageInfoCount": get_or_default(results1, 'total', 0) if get_or_default(results1, 'total',
                                                                                            0) else 0,
            # 土地抵押数量
            "taxArrearsNoticeList": [  # 欠税公告
                {
                    "taxIdNumber": get_or_default(item, 'taxIdNumber', ''),  # 纳税人识别号
                    "newOwnTaxBalance": get_or_default(item, 'newOwnTaxBalance', ''),  # 当前新发生欠税余额
                    "ownTaxAmount": get_or_default(item, 'ownTaxAmount', ''),  # 欠税金额
                    "publishDate": get_or_default(item, 'publishDate', ''),  # 发布时间
                    "ownTaxBalance": get_or_default(item, 'ownTaxBalance', ''),  # 欠税余额
                    "type": get_or_default(item, 'type', ''),  # 税务类型
                    "personIdNumber": get_or_default(item, 'personIdNumber', ''),  # 证件号码
                    "taxCategory": get_or_default(item, 'taxCategory', ''),  # 欠税税种
                    "taxpayerType": get_or_default(item, 'taxpayerType', ''),  # 纳税人类型
                    "personIdName": get_or_default(item, 'personIdName', ''),  # 法人证件名称
                    "name": get_or_default(item, 'name', ''),  # 纳税人名称
                    "location": get_or_default(item, 'location', ''),  # 经营地点
                    "department": get_or_default(item, 'department', ''),  # 税务机关
                    "regType": get_or_default(item, 'regType', ''),  # 注册类型
                    "legalpersonName": get_or_default(item, 'legalpersonName', ''),  # 法人或负责人名称
                }
                for item in get_or_default(results2, 'items', [])
            ],
            "taxArrearsNoticeCount": get_or_default(results2, 'total', 0) if get_or_default(results2, 'total',
                                                                                            0) else 0,
            # 欠税公告数量
            "seriousViolationsInfoList": [  # 严重违法
                {
                    "putReason": get_or_default(item, 'putReason', ''),  # 列入原因
                    "putDate": get_or_default(item, 'putDate', ''),  # 列入时间
                    "putDepartment": get_or_default(item, 'putDepartment', ''),  # 决定列入机关
                    "removeReason": get_or_default(item, 'removeReason', ''),  # 移出原因
                    "removeDate": get_or_default(item, 'removeDate', ''),  # 移出时间
                    "removeDepartment": get_or_default(item, 'removeDepartment', ''),  # 决定移出机关
                    "type": get_or_default(item, 'type', ''),  # 类别
                    "fact": get_or_default(item, 'fact', ''),  # 违法事实
                }
                for item in get_or_default(results, 'illegalList', [])
            ],
            "seriousViolationsInfoCount": len(get_or_default(results, 'illegalList', [])) if get_or_default(results,
                                                                                                            'illegalList',
                                                                                                            []) else 0,
            "businessAbnormalitiesInfoList": [  # 经营异常
                {
                    "putReason": get_or_default(item, 'putReason', ''),  # 列入原因
                    "putDate": get_or_default(item, 'putDate', ''),  # 列入时间
                    "putDepartment": get_or_default(item, 'putDepartment', ''),  # 决定列入机关
                    "removeReason": get_or_default(item, 'removeReason', ''),  # 移出原因
                    "removeDate": get_or_default(item, 'removeDate', ''),  # 移出时间
                    "removeDepartment": get_or_default(item, 'removeDepartment', '')  # 移出机关
                }
                for item in get_or_default(results, 'abnormalList', [])
            ],
            "businessAbnormalitiesInfoCount": len(get_or_default(results, 'abnormalList', [])) if get_or_default(
                results, 'abnormalList', []) else 0,
            "taxLawViolationsInfoList": [  # 税收违法
                {
                    "publishTime": get_or_default(item, 'publish_time', ''),  # 发布时间
                    "caseType": get_or_default(item, 'case_type', ''),  # 案件性质
                    "department": get_or_default(item, 'department', ''),  # 所属税务机关
                    "taxpayer_name": get_or_default(item, 'taxpayer_name', ''),  # 纳税人名称
                }
                for item in get_or_default(results3, 'items', [])
            ],
            "taxLawViolationsInfoCount": get_or_default(results3, 'total', 0) if get_or_default(results3,
                                                                                                'total', 0) else 0,
            # 税收违法数量
            "administrativePenaltyInfoList": [  # 行政处罚
                {
                    "punishNumber": get_or_default(item, 'punishNumber', ''),  # 行政处罚决定书文号
                    "name": get_or_default(item, 'name', ''),  # 公司名称
                    "regNumber": get_or_default(item, 'regNumber', ''),  # 注册号
                    "legalPersonName": get_or_default(item, 'legalPersonName', ''),  # 法定代表人（负责人）姓名
                    "type": get_or_default(item, 'type', ''),  # 违法行为类型
                    "content": get_or_default(item, 'content', ''),  # 行政处罚内容
                    "departmentName": get_or_default(item, 'departmentName', ''),  # 作出行政处罚决定机关名称
                    "decisionDate": get_or_default(item, 'decisionDate', ''),  # 作出行政处罚决定日期
                    "sourceName": get_or_default(item, 'sourceName', ''),  # 来源名称
                }
                for item in get_or_default(results, 'punishList', [])
            ],
            "administrativePenaltyInfoCount": len(get_or_default(results, 'punishList', [])) if get_or_default(results,
                                                                                                               'punishList',
                                                                                                               []) else 0,
            "equityPledgeInfoList": [  # 股权出质
                {
                    "regNumber": get_or_default(item, 'regNumber', ''),  # 登记编号
                    "targetCompany": get_or_default(item, 'targetCompany', ''),  # 出质股权标的企业
                    "pledgor": get_or_default(item, 'pledgor', ''),  # 出质人
                    "certifNumber": get_or_default(item, 'certifNumber', ''),  # 出质人证照/证件号码
                    "equityAmount": get_or_default(item, 'equityAmount', ''),  # 出质股权数额
                    "pledgee": get_or_default(item, 'pledgee', ''),  # 质权人
                    "certifNumberR": get_or_default(item, 'certifNumberR', ''),  # 质权人证照/证件号码
                    "regDate": timestamp_to_chinese_date(get_or_default(item, 'regDate', '')),  # 股权出质设立登记日期
                    "putDate": timestamp_to_chinese_date(get_or_default(item, 'putDate', '')),  # 股权出质设立发布日期
                    "cancelDate": timestamp_to_chinese_date(get_or_default(item, 'cancelDate', '')),  # 注销日期
                    "cancelReason": get_or_default(item, 'cancelReason', ''),  # 注销原因
                }
                for item in get_or_default(results, 'equityList', [])
            ],
            "equityPledgeInfoCount": len(get_or_default(results, 'equityList', [])) if get_or_default(results,
                                                                                                      'equityList',
                                                                                                      []) else 0,
            # 股权出质数量
            "mainSubsidiaryInfo": [  # 主要子公司信息
                {
                    "alias": get_or_default(item, 'alias', ''),  # 简称
                    "estiblishTime": timestamp_to_chinese_date(get_or_default(item, 'estiblishTime', '')),  # 成立日期
                    "regStatus": get_or_default(item, 'regStatus', ''),  # 经营状态
                    "legalPersonName": get_or_default(item, "legalPersonName", ''),  # 法定代表人
                    "category": get_or_default(item, "category", ''),  # 行业
                    "regCapital": get_or_default(item, "regCapital", ''),  # 注册资本
                    "name": get_or_default(item, "name", ''),  # 名称
                }
                for item in get_or_default(results, 'branchList', [])
            ],
            "publicNoticeInfoList": [  # 公示催告
                {
                    "publishOrgName": get_or_default(item, 'publishOrgName', ''),  # 发布机构
                    "ownerCompanyName": get_or_default(item, 'ownerCompanyName', ''),  # 持票人
                    "billType": get_or_default(item, 'billType', ''),  # 票据类型
                    "billNum": get_or_default(item, 'billNum', ''),  # 票号
                    "drawCompanyName": get_or_default(item, 'drawCompanyName', ''),  # 出票人
                    "billAmt": get_or_default(item, 'billAmt', ''),  # 票面金额
                    "exigentType": get_or_default(item, 'exigentType', ''),  # 处理类型
                    "applyCompanyName": get_or_default(item, 'applyCompanyName', ''),  # 申请人
                    "publishDt": timestamp_to_chinese_date(get_or_default(item, 'publishDt', '')),  # 公告日期
                    "infoDetail": get_or_default(item, 'infoDetail', ''),  # 公告内容
                    "payCompanyName": get_or_default(item, 'payCompanyName', ''),  # 付款银行
                }
                for item in get_or_default(results4, 'publicNotice', [])
            ],
            "publicNoticeInfoCount": get_or_default(results4, 'total', 0) if get_or_default(results4, 'total', 0) else 0,

            # 自身风险
            "selfRiskInfo": [
                {
                    "tag": get_or_default(item, 'tag', ''),  # 风险标签（高风险，警示，提示信息）
                    "title": get_or_default(item, 'title', ''),  # 标题
                    "total": get_or_default(item, 'total', 0),  # 数量
                    # # 暂时注释
                    # "items": [
                    #     {
                    #         "title": get_or_default(item2, 'title', ""),  # 标题
                    #         "desc": get_or_default(item2, 'desc', ""),  # 描述
                    #     }
                    #     for item2 in get_or_default(item, 'list', [])
                    # ]
                }
                for item in get_or_default(selfRisk, 'list', [])
            ],
            "selfRiskInfoCount": get_or_default(selfRisk, 'count', 0) or 0,

            # 周边风险
            "aroundRiskInfo": [
                {
                    "tag": get_or_default(item, 'tag', ''),  # 风险标签（高风险，警示，提示信息）
                    "title": get_or_default(item, 'title', ''),  # 标题
                    "total": get_or_default(item, 'total', 0),  # 数量
                    # # 暂时注释
                    # "items": [
                    #     {
                    #         "title": get_or_default(item2, 'title', ""),  # 标题
                    #         "desc": get_or_default(item2, 'desc', ""),  # 描述
                    #     }
                    #     for item2 in get_or_default(item, 'list', [])
                    # ]
                }
                for item in get_or_default(aroundRisk, 'list', [])
            ],
            "aroundRiskInfoCount": get_or_default(aroundRisk, 'count', 0) or 0,

            # 历史风险
            "historyRiskInfo": [
                {
                    "tag": get_or_default(item, 'tag', ''),  # 风险标签（高风险，警示，提示信息）
                    "title": get_or_default(item, 'title', ''),  # 标题
                    "total": get_or_default(item, 'total', 0),  # 数量
                    # # 暂时注释
                    # "items": [
                    #     {
                    #         "title": get_or_default(item2, 'title', ""),  # 标题
                    #         "desc": get_or_default(item2, 'desc', ""),  # 描述
                    #     }
                    #     for item2 in get_or_default(item, 'list', [])
                    # ]
                }
                for item in get_or_default(historyRisk, 'list', [])
            ],
            "historyRiskInfoCount": get_or_default(historyRisk, 'count', 0) or 0,

            # 预警提醒
            "alerRiskInfo": [
                {
                    "tag": get_or_default(item, 'tag', ''),  # 风险标签（高风险，警示，提示信息）
                    "title": get_or_default(item, 'title', ''),  # 标题
                    "total": get_or_default(item, 'total', 0),  # 数量
                    # # 暂时注释
                    # "items": [
                    #     {
                    #         "title": get_or_default(item2, 'title', ""),  # 标题
                    #         "desc": get_or_default(item2, 'desc', ""),  # 描述
                    #     }
                    #     for item2 in get_or_default(item, 'list', [])
                    # ]
                }
                for item in get_or_default(alertRisk, 'list', [])
            ],
            "alerRiskInfoCount": get_or_default(alertRisk, 'count', 0) or 0,
        }
    }

    return manage_risk_info


# 法律诉讼
def get_legal_case(token, companyCode, userId):
    request_interface_name = "http://open.api.tianyancha.com/services/open/cb/judicial/2.0"  # 司法风险
    url = f"{request_interface_name}?keyword={companyCode}"
    tokens = TianYanChaConfig.TIANYAN_JUHE_TOKEN
    data = fetch_data(url, tokens, companyCode, userId)
    results = data.get('result', {}) or {}

    request_interface_name1 = "http://open.api.tianyancha.com/services/open/jr/judicialCase/2.0"  # 司法案件
    url1 = f"{request_interface_name1}?keyword={companyCode}"
    data1 = fetch_data(url1, token, companyCode, userId)
    results1 = data1.get('result', {}) or {}

    request_interface_name2 = "http://open.api.tianyancha.com/services/v4/open/human/consumptionRestriction"  # 限制消费令
    url2 = f"{request_interface_name2}?cid={companyCode}"
    data2 = fetch_data(url2, token, companyCode, userId)
    results2 = data2.get('result', {}) or {}

    request_interface_name3 = "http://open.api.tianyancha.com/services/open/jr/bankruptcy/2.0"  # 破产重整
    url3 = f"{request_interface_name3}?keyword={companyCode}"
    data3 = fetch_data(url3, token, companyCode, userId)
    results3 = data3.get('result', {}) or {}

    request_interface_name4 = "http://open.api.tianyancha.com/services/open/jr/endCase/2.0"  # 终本案件
    url4 = f"{request_interface_name4}?keyword={companyCode}"
    data4 = fetch_data(url4, token, companyCode, userId)
    results4 = data4.get('result', {}) or {}

    request_interface_name5 = "http://open.api.tianyancha.com/services/open/mr/inquiryEvaluation/2.0"  # 询价评估
    url5 = f"{request_interface_name5}?keyword={companyCode}"
    data5 = fetch_data(url5, token, companyCode, userId)
    results5 = data5.get('result', {}) or {}

    request_interface_name6 = "http://open.api.tianyancha.com/services/open/mr/judicialSale/3.0"  # 司法拍卖
    url6 = f"{request_interface_name6}?keyword={companyCode}"
    data6 = fetch_data(url6, token, companyCode, userId)
    results6 = data6.get('result', {}) or {}

    legalCaseInfo = {
        "legalCaseInfo": {  # 法律诉讼
            "judicialAnalysis": [  # 司法案件
                {
                    "caseCode": get_or_default(item, 'caseCode', ''),
                    "trialTime": get_or_default(item, 'trialTime', ''),
                    "caseIdentity": get_or_default(item, 'caseIdentity', []),
                    "caseTitle": get_or_default(item, 'caseTitle', ''),
                    "uuid": get_or_default(item, 'uuid', ''),
                    "trialProcedure": get_or_default(item, 'trialProcedure', ''),
                    "caseReason": get_or_default(item, 'caseReason', ''),
                    "caseType": get_or_default(item, 'caseType', '')
                }
                for item in get_or_default(results1, 'items', [])
            ],
            "judicialAnalysisCount": get_or_default(results1, 'total', 0) if get_or_default(results1, 'total',
                                                                                            0) else 0,  # 司法案件数量
            "zhixingList": [  # 被执行人
                {
                    "executorName": get_or_default(item, 'pname', ''),  # 被执行人名称
                    "idOrOrgCode": get_or_default(item, 'partyCardNum', ''),  # 身份证号／组织机构代码
                    "executingCourt": get_or_default(item, 'execCourtName', ''),  # 执行法院
                    "caseNumber": get_or_default(item, 'caseCode', ''),  # 案号
                    "executionTargetAmount": get_or_default(item, 'execMoney', ''),  # 执行标的金额
                    "filingDate": timestamp_to_chinese_date(get_or_default(item, 'caseCreateTime', ''))  # 创建时间
                }
                for item in get_or_default(results, 'zhixingList', [])
            ],
            "zhixingCount": len(get_or_default(results, 'zhixingList', [])) if get_or_default(results, 'zhixingList',
                                                                                              []) else 0,  # 股权出质数量
            "dishonestList": [  # 失信被执行人
                {
                    "iName": get_or_default(item, 'iname', ''),  # 失信人名称
                    "businessEntity": get_or_default(item, 'businessentity', ''),  # 法人、负责人姓名
                    "gistId": get_or_default(item, 'gistid', ''),  # 执行依据文号
                    "areaName": get_or_default(item, 'areaname', ''),  # 省份地区
                    "cardNum": get_or_default(item, 'cardnum', ''),  # 身份证号
                    "courtName": get_or_default(item, 'courtname', ''),  # 法院
                    "type": "公司" if get_or_default(item, 'type', '') == 1 else "自然人",  # 身份证号
                    "publishDate": get_or_default(item, 'publishdate', ''),  # 发布时间
                    "performedPart": get_or_default(item, 'performedPart', ''),  # 以履行部分
                    "staff": get_or_default(item, 'staff', ''),  # 法定负责人/主要负责人信息
                    "gistUnit": get_or_default(item, 'gistunit', ''),  # 做出执行的依据单位
                    "unpPerformPart": get_or_default(item, 'unperformPart', ''),  # 未履行部分
                    "duty": get_or_default(item, 'duty', ''),  # 生效法律文书确定的义务
                    "performance": get_or_default(item, 'performance', ''),  # 履行情况
                    "regdate": get_or_default(item, 'regdate', ''),  # 立案时间
                    "casecode": get_or_default(item, 'casecode', ''),  # 案号
                    "disrupttypename": get_or_default(item, 'disrupttypename', ''),  # 失信被执行人行为具体情形
                }
                for item in get_or_default(results, 'dishonestList', [])
            ],
            "dishonestCount": len(get_or_default(results, 'dishonestList', [])) if get_or_default(results,
                                                                                                  'dishonestList',
                                                                                                  []) else 0,
            # 失信被执行人信息数量
            "consumptionRestrictionList": [  # 限制消费令
                {
                    "caseCode": get_or_default(item, 'caseCode', ''),  # 案件编号
                    "qyInfo": get_or_default(item, 'qyinfo', ''),  # 企业信息
                    "cid": get_or_default(item, 'cid', ''),  # 企业id
                    "qyInfoAlias": get_or_default(item, 'qyinfoAlias', ''),  # 企业信息简称
                    "xName": get_or_default(item, 'xname', ''),  # 限制消费者名称
                    "applicant": get_or_default(item, 'applicant', ''),  # 申请人信息
                    "caseCreateTime": timestamp_to_chinese_date(get_or_default(item, 'caseCreateTime', '')),  # 立案日期
                    "publishDate": timestamp_to_chinese_date(get_or_default(item, 'publishDate', '')),  # 发布日期
                }
                for item in get_or_default(results2, 'items', [])
            ],
            "consumptionRestrictionCount": get_or_default(results2, 'total', 0) if get_or_default(results2, 'total',
                                                                                                  0) else 0,  # 限制消费令数量
            "bankruptcyList": [  # 破产重整
                {
                    "submitTime": get_or_default(item, 'submitTime', ''),  # 公开时间
                    "respondent": get_or_default(item, 'respondent', ''),  # 被申请人
                    "caseNo": get_or_default(item, 'caseNo', ''),  # 案号
                    "caseType": get_or_default(item, 'caseType', ''),  # 案件类型
                    "status": "历史" if get_or_default(item, 'status', 0) == 0 else "当前",  # 案件类型
                    "applicant": [  # 申请人信息
                        {
                            "name": get_or_default(items, 'name', ''),  # 申请人名称
                        }
                        for items in get_or_default(item, 'applicant', [])
                    ]
                }
                for item in get_or_default(results3, 'items', [])
            ],
            "bankruptcyCount": get_or_default(results3, 'total', 0) if get_or_default(results3, 'total', 0) else 0,
            # 破产重整数量
            "terminatedCaseInfoList": [  # 终本案件
                {
                    "caseCode": get_or_default(item, 'caseCode', ''),  # 案件编号
                    "caseFinalTime": timestamp_to_chinese_date(get_or_default(item, 'caseFinalTime', '')),  # 终本日期
                    "caseCreateTime": timestamp_to_chinese_date(get_or_default(item, 'caseCreateTime', '')),  # 立案时间
                    "execCourtName": get_or_default(item, 'execCourtName', ''),  # 执行法院
                    "execMoney": get_or_default(item, 'execMoney', ''),  # 执行标的
                    "noExecMoney": get_or_default(item, 'noExecMoney', ''),  # 未履行金额
                    "zName": get_or_default(item, 'zname', ''),  # 被执行人名称
                    "cid": get_or_default(item, 'cid', ''),  # 企业id
                }
                for item in get_or_default(results4, 'items', [])
            ],
            "terminatedCaseInfoCount": get_or_default(results4, 'total', 0) if get_or_default(results4, 'total',
                                                                                              0) else 0,  # 终本案件数量
            "courtHearingNoticeList": [  # 开庭公告
                {
                    "startDate": get_or_default(item, 'startDate', ''),  # 开庭日期
                    "plaintiff": [
                        {
                            "name": get_or_default(items, 'name', ''),  # 原告/公司名
                        }
                        for items in get_or_default(item, 'plaintiff', [])
                    ],  # 立案时间
                    "courtroom": get_or_default(item, 'courtroom', ''),  # 法庭
                    "caseReason": get_or_default(item, 'caseReason', ''),  # 案由
                    "court": get_or_default(item, 'court', ''),  # 法院
                    "litigant": get_or_default(item, 'litigant', ''),  # 当事人
                    "judge": get_or_default(item, 'judge', ''),  # 审判长/主审人
                    "contractors": get_or_default(item, 'contractors', ''),  # 承办部门
                    "caseNo": get_or_default(item, 'caseNo', ''),  # 案号
                    "defendant": [  # 被告/被上诉人
                        {
                            "name": get_or_default(items, 'name', ''),  # 被执行人名称/公司名
                        }
                        for items in get_or_default(item, 'defendant', [])
                    ]
                }
                for item in get_or_default(results, 'ktAnnouncementList', [])
            ],
            "courtHearingNoticeCount": len(get_or_default(results, 'ktAnnouncementList', [])) if get_or_default(results,
                                                                                                                'ktAnnouncementList',
                                                                                                                []) else 0,
            # 开庭公告数量
            "courtAnnouncementList": [  # 法院公告
                {
                    "bltnNo": get_or_default(item, 'bltnno', ''),  # 公告编号
                    "bltnType": get_or_default(item, 'bltntype', ''),  # 公告类型
                    "bltnTypeName": get_or_default(item, 'bltntypename', ''),  # 公告类型名称
                    "caseNo": get_or_default(item, 'caseno', ''),  # 案件号
                    "content": get_or_default(item, 'content', ''),  # 案件内容
                    "courtCode": get_or_default(item, 'courtcode', ''),  # 法院名
                    "dealGrade": get_or_default(item, 'dealgrade', ''),  # 处理等级
                    "dealGradeName": get_or_default(item, 'dealgradename', ''),  # 处理等级名称
                    "judge": get_or_default(item, 'judge', ''),  # 法官
                    "judgePhone": get_or_default(item, 'judgephone', ''),  # 法官电话
                    "mobilePhone": get_or_default(item, 'mobilephone', ''),  # 手机号
                    "party1": get_or_default(item, 'party1', ''),  # 原告
                    "party2": get_or_default(item, 'party2', ''),  # 当事人
                    "province": get_or_default(item, 'province', ''),  # 省份
                    "publishDate": timestamp_to_chinese_date(get_or_default(item, 'publishdate', '')),  # 刊登日期
                    "reason": get_or_default(item, 'reason', ''),  # 原因
                }
                for item in get_or_default(results, 'courtAnnouncementList', [])
            ],
            "courtAnnouncementCount": len(get_or_default(results, 'courtAnnouncementList', [])) if get_or_default(
                results,
                'courtAnnouncementList', []) else 0,
            # 法院公告数量
            "inquiryEvaluationList": [  # 询价评估
                {
                    "insertTime": timestamp_to_chinese_date(get_or_default(item, 'insertTime', 0)),  # 摇号日期
                    "subjectName": get_or_default(item, 'subjectname', ''),  # 标的物名称
                    "eName": get_or_default(item, 'ename', ''),  # 当事人姓名
                    "caseNumber": get_or_default(item, 'caseNumber', ''),  # 案号
                    "evaluationAgency": [
                        {
                            "orgName": get_or_default(items, 'orgName', ''),  # 评估机构名称
                        }
                        for items in get_or_default(item, 'evaluationAgency', [])
                    ],  # 评价类型名称
                    "execCourtName": get_or_default(item, 'execCourtName', ''),  # 执行法院
                    "subjectType": get_or_default(item, 'subjectType', ''),  # 财产类型
                    "eNameType": '人' if get_or_default(item, 'enameType', '') == 2 else '公司',  # 类型
                }
                for item in get_or_default(results5, 'items', [])
            ],
            "inquiryEvaluationCount": get_or_default(results5, 'total', 0) if get_or_default(results5, 'total',
                                                                                             0) else 0,  # 询价评估数量
            "judicialSaleList": [  # 司法拍卖
                {
                    "scopeDate": get_or_default(item, 'scopeDate', ''),  # 拍卖起止时间
                    "targetObject": get_or_default(item, 'targetObject', ''),  # 拍卖标的
                    "auctionType": get_or_default(item, 'auctionType', ''),  # 拍卖阶段
                    "court": get_or_default(item, 'court', ''),  # 法院
                    "title": get_or_default(item, 'title', ''),  # 公告标题
                    "subTime": timestamp_to_chinese_date(get_or_default(item, 'subtime', 0)),  # 公告日期
                    "content": get_or_default(item, 'content', ''),  # 竞买公告
                    "startingPrice": get_or_default(item, 'startingPrice', ''),  # 起拍价（元）
                    "evaluationPrice": get_or_default(item, 'evaluationPrice', ''),  # 评估价（元）
                    "biddingInstructionsUrl": get_or_default(item, 'biddingInstructionsUrl', ''),  # 竞买须知链接
                    "itemFormUrl": get_or_default(item, 'itemFormUrl', ''),  # 标的物介绍链接
                    "itemAddressDetail": get_or_default(item, 'itemAddressDetail', ''),  # 标的物位置
                }
                for item in get_or_default(results6, 'items', [])
            ],
            "judicialSaleCount": get_or_default(results6, 'total', 0) if get_or_default(results6, 'total', 0) else 0,
            # 司法拍卖数量
            "filingInformationList": [  # 立案信息
                {
                    "caseNo": get_or_default(item, 'caseNo', ''),  # 案号
                    "caseReason": get_or_default(item, 'caseReason', ''),  # 案由
                    "startTime": get_or_default(item, 'startTime', ''),  # 开始时间
                    "court": get_or_default(item, 'court', ''),  # 法院
                    "department": get_or_default(item, 'department', ''),  # 承办部门
                    "area": get_or_default(item, 'area', ''),  # 地区
                    "assistant": get_or_default(item, 'assistant', ''),  # 法官
                    "juge": get_or_default(item, 'juge', ''),  # 法官助理
                    "plaintiff": get_or_default(item, 'plaintiff', ''),  # 公诉人/原告/上诉人/申请人
                    "defendant": get_or_default(item, 'defendant', ''),  # 被告人/被告/被上诉人/被申请人
                    "litigant": get_or_default(item, 'litigant', ''),  # 当事人
                    "third": get_or_default(item, 'third', ''),  # 第三人
                    "filingDate": get_or_default(item, 'filingDate', ''),  # 立案时间
                    "closeDate": get_or_default(item, 'closeDate', ''),  # 结案时间
                    "caseStatus": get_or_default(item, 'caseStatus', ''),  # 案件状态
                    "caseType": get_or_default(item, 'caseType', ''),  # 案件类型
                    "createTime": get_or_default(item, 'createTime', ''),  # 创建时间
                    "source": get_or_default(item, 'source', ''),  # 来源
                    "content": get_or_default(item, 'content', ''),  # 案件详情
                }
                for item in get_or_default(results, 'courtRegisterList', [])
            ],
            "filingInformationCount": len(get_or_default(results, 'courtRegisterList', [])) if get_or_default
            (results, 'courtRegisterList', []) else 0,  # 立案信息数量
            "sendAnnouncementList": [  # 送达公告
                {
                    "title": get_or_default(item, 'title', ''),  # 标题
                    "court": get_or_default(item, 'court', ''),  # 法院
                    "content": get_or_default(item, 'content', ''),  # 内容
                    "startDate": get_or_default(item, 'startDate', ''),  # 发布日期
                }
                for item in get_or_default(results, 'sendAnnouncementList', [])
            ],
            "sendAnnouncementCount": len(get_or_default(results, 'sendAnnouncementList', []))
            if get_or_default(results, 'sendAnnouncementList', []) else 0,  # 送达公告数量


            "lawSuitList": [  # 法律诉讼
                {
                    "submitTime": get_or_default(item, 'submittime', ''),  # 发布日期
                    "docType": get_or_default(item, 'doctype', ''),  # 文书类型
                    "title": get_or_default(item, 'title', ''),  # 案件名称
                    "court": get_or_default(item, 'court', ''),  # 审理法院
                    "judgeTime": get_or_default(item, 'judgetime', ''),  # 裁判日期
                    "caseNo": get_or_default(item, 'caseno', ''),  # 案号
                    "caseType": get_or_default(item, 'casetype', ''),  # 类别
                    "caseReason": get_or_default(item, 'casereason', ''),  # 案由
                }
                for item in get_or_default(results, 'lawSuitList', [])
            ],
            # 法律诉讼数量
            "lawSuitCount": len(get_or_default(results, 'lawSuitList', [])) or 0,
        }
    }

    return legalCaseInfo


# 变更信息（变更动态，企业历史沿革）
def get_change(token, companyCode, userId):
    request_interface_name = "http://open.api.tianyancha.com/services/open/ic/changeinfo/2.0"
    url = f"{request_interface_name}?keyword={companyCode}"
    data = fetch_data(url, token, companyCode, userId)

    changRecord = {
        "changeTotal": get_or_default(get_or_default(data, 'result', {}), 'total', '0'),
        "changeInfoList": [
            {
                "changeItem": get_or_default(changeInfo, 'changeItem', '').split('（')[0].strip(),
                "createTime": get_or_default(changeInfo, 'createTime', ''),
                "contentBefore": get_or_default(changeInfo, 'contentBefore', ''),
                "contentAfter": get_or_default(changeInfo, 'contentAfter', ''),
                "changeTime": get_or_default(changeInfo, 'changeTime', '')
            }
            for changeInfo in get_or_default(get_or_default(data, 'result', {}), 'items', [])  # 遍历 items 列表
        ]
    }

    return {"historicalChangesMarketPosition": changRecord}


# 招投标信息
def get_bid_info(token, companyCode, userId):
    request_interface_name = "http://open.api.tianyancha.com/services/open/m/bids/2.0"
    url = f"{request_interface_name}?keyword={companyCode}"
    data = fetch_data(url, token, companyCode, userId)
    bidInfo = {
        "bidInformation": {
            "bidTotal": get_or_default(get_or_default(data, 'result', {}), 'total', 0),
            "bidInfoList": [
                {
                    "title": get_or_default(bidInfo, 'title', ''),  # 公共标题
                    "purchaser": get_or_default(bidInfo, 'purchaser', ''),  # 采购人
                    "type": get_or_default(bidInfo, 'type', ''),  # 公告类型
                    "province": get_or_default(bidInfo, 'province', ''),  # 省份地区
                    "publishTime": timestamp_to_chinese_date(get_or_default(bidInfo, 'publishTime', 0)),  # 发布时间
                }
                for bidInfo in get_or_default(get_or_default(data, 'result', {}), 'items', [])
            ]
        }
    }

    return bidInfo


# 股权融资情况天眼查(不需要授权)
def get_equity_financing_tianyancha(token, companyCode, userId):
    request_interface_name = "http://open.api.tianyancha.com/services/open/cd/findHistoryRongzi/2.0"
    url = f"{request_interface_name}?keyword={companyCode}"
    data = fetch_data(url, token, companyCode, userId)

    equityFinancingInfo = {
        "equityFinancingInfo": [
            {
                "round": get_or_default(items, 'round', ''),  # 融资轮次
                "financingAmount": get_or_default(items, 'money', ''),  # 融资金额，单位：人民币
                "valuation": get_or_default(items, 'value', ''),  # 估值，单位：人民币
                "financingDate": timestamp_to_chinese_date(get_or_default(items, 'date', 0)),  # 融资时间
                "title": get_or_default(items, 'newsTitle', ''),  # 融资新闻标题
                "url": get_or_default(items, 'newsUrl', ''),  # 融资链接
                "companyShortName": get_or_default(items, 'investorName', ''),  # 投资方名称
            }
            for items in get_or_default(get_or_default(data, 'result', {}), 'items', [])
        ]
    }

    return equityFinancingInfo
