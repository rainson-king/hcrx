import enum
import json
from collections import OrderedDict
from datetime import datetime
from typing import Optional

from jsonpath_ng import parse
from sqlalchemy.ext.asyncio import AsyncSession

from config.env import TianYanChaConfig
from module_app.entity.vo.app_company_vo import ApiUrlQueryModel, ApiUrlCountQueryModel
from module_tool.util.all_interface_name import INTERFACE_FULL_UN_AUTHORIZATION_INFO, INTERFACE_FULL_AUTHORIZATION_INFO
from module_tool.util.constans import *
from module_tool.util.method_map_util import INTERFACE_ANAUTH_MAP, INTERFACE_AUTH_MAP
from exceptions.exception import ServiceException
from module_app.dao.app_company_dao import AppCompanyDao
from module_tool.util.report_contains import *
from module_tool.util.report_map_util import REPORT_MAP

from utils.log_util import logger

# 天眼查接口
TOKEN_COMPANY_NAME_INTERFACES = [
    INTERFACE_CHANGE_INFORMATION,
    INTERFACE_ACCREDITATION,
    INTERFACE_IS_LISTED,
    INTERFACE_FILING_CHECK,
    INTERFACE_JUDICIAL_CASE,
    INTERFACE_NEWS_OPINION,
    INTERFACE_EXECUTORS_PERSON,
    INTERFACE_BUSINESS_DATA,
    INTERFACE_KE_CHUANG_CODE
]
# 无需授权微风企接口
TOKEN_COMPANY_NAME_INTERFACES_WEIFENGQI = [
    INTERFACE_COMPONENT,
    # INTERFACE_ACCREDITATION_WF,
    # INTERFACE_FILING_CHECK_WEIFENGQI,
    INTERFACE_EQUALITY_FINANCING,
    # INTERFACE_EXECUTORS_PERSON_WEIFENGQI,
    # INTERFACE_NEWS_OPINION_WEIFENGQI,
    INTERFACE_ZHENGXIN_INFO,
    INTERFACE_SUBSIDIARY_INFO
]

# 授权接口
TOKEN_COMPANY_NAME_AUTHORIZATION_INTERFACES = [
    INTERFACE_PINGJI_INFO,
    INTERFACE_VALUE_ASSESSMENT,
    INTERFACE_TAX_RISK_REPORT,
    INTERFACE_CANMO_INFO,
    INTERFACE_YOUHUI_INFO,
    INTERFACE_TOP_BOTTOM_SUPPLIERS,
    INTERFACE_CREDIT_RECORD,  # 公司信贷记录
    INTERFACE_FINANCE_PRODUCT_REPORT,  # 融资服务报告 产品推荐
    INTERFACE_FINANCE_MATCH_RECORD,  # 以往融资匹配记录
    INTERFACE_RISK_PROFESSION,  # 税收风险

    INTERFACE_RATING_OTHER_INFORMATION,
    INTERFACE_TAXMONEY_DATA,
    INTERFACE_BUSINESS_ANALYSIS,
]

# 报告接口
REPORT_INTERFACE_INTERFACES = {
    # INTERFACE_Panoramic_Report,  # 企业全景报告
    # INTERFACE_Tax_Risk_Professional_Report,  # 税务风险报告-税优版
    # INTERFACE_Tax_Risk2_Report,  # 税务风险报告-通用版
    INTERFACE_Tinvest_Analysis_Report,  # 投资尽调pdf-doc
    INTERFACE_Jindiao_Company_Analysis_Report,  # 企业尽调pdf-doc
    # INTERFACE_Jindiao_Supplier_Analysis_Report,  # 供应商尽调pdf-do
    # INTERFACE_Finance_Report_Analysis_Report,  # 获取融资服务报告
    # INTERFACE_Fiscal_Subsidies_Analysis_Report,  # 财政补贴文档报告
    # INTERFACE_Business_Strategy_Analysis_Report  # 经营参谋报告
}


class AppCompanyDetailsService:
    @classmethod
    async def get_or_fetch_data_auth_anAuth(cls, query_db: AsyncSession, companyCode: str,
                                            userId: str,
                                            token: Optional[str] = None,
                                            companyName: Optional[str] = None,
                                            orderNo: Optional[str] = None,
                                            fetch_function=None,
                                            combine_functions: dict = None):
        if not token:
            token = TianYanChaConfig.TIANYAN_TOKEN
        """
             获取或从API获取数据并保存到数据库
             """
        try:
            interface_detail = None
            # 检查数据库中是否已经存在该公司的最新数据
            if orderNo is None:
                interface_detail = INTERFACE_FULL_UN_AUTHORIZATION_INFO  # 未授权接口
                combine_functions = INTERFACE_ANAUTH_MAP
            else:
                interface_detail = INTERFACE_FULL_AUTHORIZATION_INFO  # 授权接口
                combine_functions = INTERFACE_AUTH_MAP
            # 检查数据库中是否已经存在该公司的15天内的数据
            existing_data = await AppCompanyDao.get_company_data_information(
                query_db,
                companyCode,
                userId,
                interface_detail
            )

            auth_id = 0  # 初始化 auth_id 为 0
            info_dict = {}  # 初始化 info_dict 为空字典

            if existing_data is not None:
                try:
                    info_dict = json.loads(existing_data.info)
                    auth_id = info_dict.get('authId')

                    # 检查 authId
                    if auth_id is None:
                        logger.warning(f"authId not found in existing_data.info")
                        return None, None

                    if auth_id == 0:
                        try:
                            # 使用 JSONPath 提取数据
                            jsonpath_expr = parse(f'$.{interface_detail}')
                            match = jsonpath_expr.find(info_dict.get('data'))

                            if match:
                                extracted_value = match[0].value
                                return extracted_value, auth_id
                            else:
                                logger.warning(f"interface_detail {interface_detail} not found in existing_data.info")
                                return None, None
                        except (json.JSONDecodeError, ValueError) as e:
                            logger.error(f"解析 existing_data.info 失败: {e}")
                            return None, None

                    elif auth_id == 1:
                        data = info_dict.get('data')
                        if data.get(INTERFACE_FULL_AUTHORIZATION_INFO) is None and orderNo is not None:
                            logger.warning(f"data is empty or None in existing_data.info, fetching authorized data")
                            # 调用获取授权数据的方法
                            all_api_data = OrderedDict()

                            if combine_functions:
                                for interface, func in combine_functions.items():
                                    try:
                                        api_data = await cls._call_api_function(
                                            interface, func, token, companyCode, companyName, orderNo, interface_detail,
                                            userId)
                                        if isinstance(api_data, dict):
                                            all_api_data[interface] = api_data  # 存储带接口名称的数据，保证顺序
                                        else:
                                            logger.warning(f"API {interface} returned non-dict data, skipping")
                                            raise ServiceException(
                                                message=f"API {interface_detail} 返回的数据格式不正确")
                                    except Exception as e:
                                        logger.error(f"调用接口 {interface} 失败: {str(e)}")
                                        raise ServiceException(message=f"调用接口 {interface_detail} 失败: {str(e)}")
                            else:
                                try:
                                    api_data = await cls._call_fetch_function(fetch_function, token, companyCode,
                                                                              companyName,
                                                                              interface_detail, orderNo,
                                                                              userId)
                                    if isinstance(api_data, dict):
                                        all_api_data[interface_detail] = api_data  # 存储带接口名称的数据
                                    else:
                                        logger.warning(f"API {interface_detail} returned non-dict data, skipping")
                                        raise ServiceException(message=f"API {interface_detail} 返回的数据格式不正确")
                                except Exception as e:
                                    logger.error(f"调用接口 {interface_detail} 失败: {str(e)}")
                                    raise ServiceException(message=f"调用接口 {interface_detail} 失败: {str(e)}")

                            combined_data = cls.combine_Auth_data(all_api_data)
                            Auth_unAuth_info = {
                                interface_detail: combined_data
                            }
                            details = {
                                "authorized": interface_detail,
                                "authorized_time": datetime.now().isoformat()
                            }
                            logger.info("保存授权数据到数据库")
                            await AppCompanyDao.save_or_update_company_data_information(
                                query_db,
                                companyCode,
                                Auth_unAuth_info,  # 保存聚合后的数据
                                details  # 统一保存的接口名称
                            )
                            await query_db.commit()
                        else:
                            # 使用 JSONPath 提取数据
                            jsonpath_expr_auth = parse(f'$.{INTERFACE_FULL_AUTHORIZATION_INFO}')  # 找到授权数据
                            jsonpath_expr_unAuth = parse(f'$.{INTERFACE_FULL_UN_AUTHORIZATION_INFO}')  # 找到非授权数据
                            jsonpath_expr_report = parse(f'$.reports')  # 找到报告数据

                            matchAuth = jsonpath_expr_auth.find(info_dict.get('data'))
                            matchUnAuth = jsonpath_expr_unAuth.find(info_dict.get('data'))
                            # 检查 info_dict.get('report') 是否为 None
                            report_data = info_dict.get('report')
                            matchReport = jsonpath_expr_report.find(report_data) if report_data is not None else []

                            if matchAuth and matchUnAuth:  # 存在授权和非授权数据
                                if matchReport is not None:
                                    mix_data = cls.combine_unAuth_auth_data(info_dict.get("data"), report_data)
                                else:
                                    mix_data = cls.combine_unAuth_auth_data(info_dict.get("data"))
                                return mix_data, auth_id
                            elif matchAuth:  # 仅存在授权数据
                                all_api_data = OrderedDict()

                                if combine_functions:
                                    for interface, func in combine_functions.items():
                                        try:
                                            api_data = await cls._call_api_function(
                                                interface, func, token, companyCode, companyName, orderNo,
                                                interface_detail, userId)
                                            if isinstance(api_data, dict):
                                                all_api_data[interface] = api_data  # 存储带接口名称的数据，保证顺序
                                            else:
                                                logger.warning(f"API {interface} returned non-dict data, skipping")
                                                raise ServiceException(
                                                    message=f"API {interface_detail} 返回的数据格式不正确")
                                        except Exception as e:
                                            logger.error(f"调用接口 {interface} 失败: {str(e)}")
                                            raise ServiceException(
                                                message=f"调用接口 {interface_detail} 失败: {str(e)}")
                                else:
                                    try:
                                        api_data = await cls._call_fetch_function(fetch_function, token, companyCode,
                                                                                  companyName,
                                                                                  interface_detail, orderNo, userId)
                                        if isinstance(api_data, dict):
                                            all_api_data[interface_detail] = api_data  # 存储带接口名称的数据
                                        else:
                                            logger.warning(f"API {interface_detail} returned non-dict data, skipping")
                                            raise ServiceException(
                                                message=f"API {interface_detail} 返回的数据格式不正确")
                                    except Exception as e:
                                        logger.error(f"调用接口 {interface_detail} 失败: {str(e)}")
                                        raise ServiceException(message=f"调用接口 {interface_detail} 失败: {str(e)}")

                                combined_data = cls.combine_unAuth_data(all_api_data)
                                Auth_unAuth_info = {
                                    interface_detail: combined_data
                                }
                                details = {
                                    "unauthorized": interface_detail,
                                    "unauthorized_time": datetime.now().isoformat()
                                }
                                authData = info_dict.get('data')
                                await AppCompanyDao.update_company_data_information(
                                    query_db,
                                    companyCode,
                                    Auth_unAuth_info,  # 保存聚合后的数据
                                    details,  # 统一保存的接口名称
                                    authData
                                )
                                await query_db.commit()
                                existing_data = await AppCompanyDao.get_detail_by_code(
                                    query_db,
                                    companyCode
                                )
                                if existing_data is not None:
                                    info_dict = json.loads(existing_data.info)
                                    if matchReport is not None:
                                        mix_data = cls.combine_unAuth_auth_data(info_dict, report_data)
                                    else:
                                        mix_data = cls.combine_unAuth_auth_data(info_dict)
                                    return mix_data, 1
                                else:
                                    logger.warning(f"existing_data is None for companyCode {companyCode}")
                                    return None, None
                            elif matchUnAuth:  # 仅存在非授权数据
                                mix_data = cls.match_unAuth_data(matchUnAuth[0].value)
                                return mix_data, 0
                            else:
                                logger.warning(f"interface_detail {interface_detail} not found in existing_data.info")
                                return None, None

                except Exception as e:
                    logger.error(f"处理 existing_data 时发生错误: {e}")
                    raise e

            # 使用OrderedDict保持顺序, 存储每个接口的返回数据
            all_api_data = OrderedDict()

            if combine_functions:
                for interface, func in combine_functions.items():
                    try:
                        api_data = await cls._call_api_function(
                            interface, func, token, companyCode, companyName, orderNo, interface_detail, userId)

                        # 检查返回的数据是否为字典
                        if isinstance(api_data, dict):
                            all_api_data[interface] = api_data  # 存储带接口名称的数据，保证顺序
                        else:
                            logger.warning(f"API {interface} returned non-dict data, skipping")
                            raise ServiceException(message=f"API {interface_detail} 返回的数据格式不正确")
                    except Exception as e:
                        logger.error(f"调用接口 {interface} 失败: {str(e)}")
                        raise ServiceException(message=f"调用接口 {interface_detail} 失败: {str(e)}")
            else:
                try:
                    api_data = await cls._call_fetch_function(fetch_function, token, companyCode, companyName,
                                                              interface_detail, orderNo, userId)
                    if isinstance(api_data, dict):
                        all_api_data[interface_detail] = api_data  # 存储带接口名称的数据
                    else:
                        logger.warning(f"API {interface_detail} returned non-dict data, skipping")
                        raise ServiceException(message=f"API {interface_detail} 返回的数据格式不正确")
                except Exception as e:
                    logger.error(f"调用接口 {interface_detail} 失败: {str(e)}")
                    raise ServiceException(message=f"调用接口 {interface_detail} 失败: {str(e)}")

            Auth_unAuth_info = None  # 初始化参数
            details = {}
            # 传递 all_api_data 给 combine_full_data
            if interface_detail == INTERFACE_FULL_UN_AUTHORIZATION_INFO:
                combined_data = cls.combine_unAuth_data(all_api_data)
                Auth_unAuth_info = {
                    interface_detail: combined_data
                }
                details = {
                    "unauthorized": interface_detail,
                    "unauthorized_time": datetime.now().isoformat()
                }
            else:
                combined_data = cls.combine_Auth_data(all_api_data)
                details = {
                    "authorized": interface_detail,
                    "authorized_time": datetime.now().isoformat()
                }

                Auth_unAuth_info = {
                    interface_detail: combined_data
                }

            logger.info("保存非授权数据到数据库")
            await AppCompanyDao.save_or_update_company_data_information(
                query_db,
                companyCode,
                Auth_unAuth_info,  # 保存聚合后的数据
                details  # 统一保存的接口名称
            )
            await query_db.commit()
            existing_data = await AppCompanyDao.get_detail_by_code(
                query_db,
                companyCode
            )
            if existing_data is not None:
                logger.info("执行了这一步")
                info_dict = json.loads(existing_data.info)
                if interface_detail == INTERFACE_FULL_UN_AUTHORIZATION_INFO:
                    jsonpath_expr = parse(f'$.{interface_detail}')
                    match = jsonpath_expr.find(info_dict)
                    if match:
                        extracted_value = match[0].value

                        return extracted_value, 0  # 返回匹配到的值
                    else:
                        logger.warning(f"interface_detail {interface_detail} not found in existing_data.info")
                        return None, None
                else:
                    combine_datas = json.loads(existing_data.info)
                    mix_data = cls.combine_unAuth_auth_data(combine_datas)
                    return mix_data, 1
        except Exception as e:
            logger.exception(f"获取或保存数据失败: {companyCode} - {str(e)}")
            raise ServiceException(message=f"获取或保存数据失败: {companyCode}", data=str(e))

    @classmethod
    async def _call_api_function(cls, interface, func, token, companyCode, companyName, orderNo, interface_detail,
                                 userId):
        """辅助函数，用于使用正确的参数调用 API 函数。"""
        if interface_detail == INTERFACE_FULL_UN_AUTHORIZATION_INFO:
            if interface in TOKEN_COMPANY_NAME_INTERFACES:
                return func(token, companyCode, userId)
            elif interface in TOKEN_COMPANY_NAME_INTERFACES_WEIFENGQI:
                return func(companyName, companyCode, userId)
            else:
                logger.warning(f"接口 {interface} 未找到")
                raise ValueError(f"Unknown interface: {interface}")
        else:
            if interface in TOKEN_COMPANY_NAME_AUTHORIZATION_INTERFACES:
                return func(companyCode, orderNo, userId)
            else:
                logger.warning(f"接口 {interface} 未找到")
                raise ValueError(f"Unknown interface: {interface}")

    @classmethod
    async def _call_fetch_function(cls, fetch_function, token, companyCode, companyName, interface_detail, orderNo,
                                   userId):
        """辅助函数，用于使用正确的参数调用 fetch_function 。"""
        # 调用 fetch_function 时传入所有必要的信息
        if interface_detail in TOKEN_COMPANY_NAME_INTERFACES:
            return fetch_function(token, companyCode, userId)
        elif interface_detail in TOKEN_COMPANY_NAME_INTERFACES_WEIFENGQI:
            return fetch_function(companyName, companyCode, userId)
        else:
            if interface_detail in TOKEN_COMPANY_NAME_AUTHORIZATION_INTERFACES:
                return fetch_function(companyCode, orderNo, userId)
            else:
                logger.warning(f"接口 {interface_detail} 未找到")
                raise ValueError(f"Unknown interface: {interface_detail}")

    @classmethod
    def combine_unAuth_data(cls, accreditation_data: dict) -> dict:
        """
        非授权数据
        """

        business_basic_info = accreditation_data.get(INTERFACE_COMPONENT, {}).get('basicInfo', {})  # 基本信息
        is_listed_data = accreditation_data.get(INTERFACE_IS_LISTED, {})
        business_data = accreditation_data.get(INTERFACE_BUSINESS_DATA, {}).get('businessRegistrationInfo', {})
        certificate_list = accreditation_data.get(INTERFACE_ACCREDITATION, {}).get("certificateList", [])  # 天眼查证
        # certificate_list_wf = accreditation_data.get(INTERFACE_ACCREDITATION_WF, {}).get("certificateList", [])  # 微风证书
        # 企业基本信息
        certificate_types = [cert.get('certificateType', '') for cert in certificate_list]
        # certificate_type_weifeng = [cert.get('certificateType', '') for cert in certificate_list_wf]
        # 合并两个证书类型列表
        # combined_certificate_types = certificate_types + certificate_type_weifeng
        combined_certificate_types = certificate_types
        business_basic_info['industryQualifications'] = combined_certificate_types  # 证书类型
        is_listed = is_listed_data.get("isListed", [])
        is_listed_value = ""
        if is_listed and len(is_listed) > 0:
            is_listed_value = is_listed[0].get("listingStatus", "")
        enterprise_tags = business_data.get('enterpriseTags', '')
        combined_status = f"{is_listed_value}, {enterprise_tags}"
        business_basic_info['listingStatus'] = combined_status  # 上市状态行业资质

        # 11.企业征信以及个人征信情况以及法院等查询
        zx_info = accreditation_data.get(INTERFACE_ZHENGXIN_INFO, {}).get("zhegnxing", {})

        # 12. 征信查询情况
        # 立案信息
        # weifengqi = accreditation_data.get(INTERFACE_FILING_CHECK_WEIFENGQI, {}).get("filingInformation", [])
        tianyancha = accreditation_data.get(INTERFACE_FILING_CHECK, {}).get("filingInformation", [])
        newsTY = accreditation_data.get(INTERFACE_NEWS_OPINION, {}).get("newsSentiment", [])
        # newsWF = accreditation_data.get(INTERFACE_NEWS_OPINION_WEIFENGQI, {}).get("newsSentiment", [])

        # 法院查询情况聚合
        court_inquiry = {
            # "filingInformation": weifengqi + tianyancha,
            "filingInformation": tianyancha,
            "judicialAnalysis": accreditation_data.get(INTERFACE_JUDICIAL_CASE, {}).get("judicialAnalysis", []),  # 司法相关
            # "newsSentiment": newsWF + newsTY,
            "newsSentiment": newsTY,
        }

        # 被执行人
        zhixing_TY = accreditation_data.get(INTERFACE_EXECUTORS_PERSON, {}).get(
            "executionEnforcementInfo", [])
        # zhixing_WF = accreditation_data.get(INTERFACE_EXECUTORS_PERSON_WEIFENGQI, {}).get(
        #     "executionEnforcementInfos", [])
        # zx_infor = zhixing_TY + zhixing_WF
        zx_infor = zhixing_TY

        # 法律信息
        combined_information = {
            "courtSearchInfo": court_inquiry,
            "executionEnforcementInfo": zx_infor,
            "businessRegistrationInfo": business_data,
        }
        # 证书资质
        # zszz = certificate_list + certificate_list_wf
        zszz = certificate_list

        # 历史沿革
        history_wf_cs = business_basic_info.get("mainBusinessChanges", {})
        history_wf = business_basic_info.get("mainBusinessChangeItems", [])
        history_ty = (accreditation_data.get(INTERFACE_CHANGE_INFORMATION, {}).
                      get("historicalChangesMarketPosition", {}).get("changeInfoList", []))

        history_wfs = [
            {
                "changeTotal": history_wf_cs,
                "changeInfoList": history_ty
            }
        ]
        historys = history_wfs

        unAuthFinancing = {
            'basicInfo': business_basic_info,  # 申请人基本情况 表格加概述
            'historicalChangesMarketPosition': historys,  # 企业历史沿革
            'mainSubsidiaryInfo': accreditation_data.get(INTERFACE_SUBSIDIARY_INFO, {}).get(
                'mainSubsidiaryInfo', []),  # 主要子公司信息(表格)
            'equityFinancingInfo': accreditation_data.get(INTERFACE_EQUALITY_FINANCING, {}).get(
                'equityFinancingInfo', []),  # 股权融资信息
            'creditReporting': zx_info,  # 征信
            'creditCheckInfo': combined_information,  # 法律信息
            'enterpriseInnovationScore': accreditation_data.get(INTERFACE_KE_CHUANG_CODE, {}).get(
                'enterpriseInnovationScore', 0),  # 企业创新能力评分
            'highTechCertifications': zszz  # 资质证书
        }

        return unAuthFinancing

    @classmethod
    def match_unAuth_data(cls, accreditation_data: dict) -> dict:
        """
        jsonpath组合 非授权数据
        """

        business_basic_info = accreditation_data.get('basicInfo', {})  # 基本信息
        historicalChangesMarketPosition = (
            accreditation_data.get('historicalChangesMarketPosition', []))
        mainSubsidiaryInfo = accreditation_data.get('mainSubsidiaryInfo', [])
        equityFinancingInfo = accreditation_data.get('equityFinancingInfo', [])
        creditReporting = accreditation_data.get('creditReporting', {})
        creditCheckInfo = accreditation_data.get('creditCheckInfo', {})
        enterpriseInnovationScore = accreditation_data.get('enterpriseInnovationScore', 0)
        highTechCertifications = accreditation_data.get('highTechCertifications', [])

        unAuthFinancing = {
            'basicInfo': business_basic_info,  # 申请人基本情况 表格加概述
            'historicalChangesMarketPosition': historicalChangesMarketPosition,  # 企业历史沿革
            'mainSubsidiaryInfo': mainSubsidiaryInfo,  # 主要子公司信息(表格)
            'equityFinancingInfo': equityFinancingInfo,  # 股权融资信息
            'creditReporting': creditReporting,  # 征信
            'creditCheckInfo': creditCheckInfo,  # 法律信息
            'enterpriseInnovationScore': enterpriseInnovationScore,  # 企业创新能力评分
            'highTechCertifications': highTechCertifications  # 资质证书
        }

        return unAuthFinancing

    @classmethod
    def combine_Auth_data(cls, accreditation_data: dict) -> dict:
        """
        组合所有授权数据
        """
        zong_he_pingji = accreditation_data.get(INTERFACE_PINGJI_INFO, {}).get("enterpriseQualityAnalysis", {})  # 综合评分
        business_risk_Analisys = accreditation_data.get(INTERFACE_PINGJI_INFO, {}).get("businessRisk", {})  # 经营风险分析
        finance_P_R = accreditation_data.get(INTERFACE_FINANCE_PRODUCT_REPORT, {}).get("financeProductReport", [])
        # 产品银行推荐
        finance_M_R = accreditation_data.get(INTERFACE_FINANCE_MATCH_RECORD, {}).get("financeMatchRecord", [])
        # 以往融资匹配记录
        credit_R = accreditation_data.get(INTERFACE_CREDIT_RECORD, {}).get("creditRecord", [])  # 公司信贷记录
        risk_R = accreditation_data.get(INTERFACE_RISK_PROFESSION, {}).get("taxRiskSummary", [])  # 税收风险
        jiazhi_pingu = accreditation_data.get(INTERFACE_VALUE_ASSESSMENT, {}).get("valueAssessment", {})  # 价值评估
        shuiwu_risk = accreditation_data.get(INTERFACE_TAX_RISK_REPORT, {}).get("taxRiskAnalysis", {})  # 税控风险
        jingying_canmo = accreditation_data.get(INTERFACE_CANMO_INFO, {}).get("businessConsultancy", {})  # 经营参谋报告
        youhui_zc = accreditation_data.get(INTERFACE_YOUHUI_INFO, {}).get("fiscalSubsidy", {})  # 可匹配优惠政策（财政补贴报告）
        # 企业尽调报告  # 上游前十大供应商及客户信息(表格授权) 下游前十大销售商及客户信息(表格授权) / 征信查询情况 / 财务报表
        three_report = accreditation_data.get(INTERFACE_TOP_BOTTOM_SUPPLIERS, {}).get("customerAllData", {})  # 企业尽调
        # 8. 上游前十大供应商及客户信息  9. 下游前十大销售商及客户信息
        topTenSuppliersInfo = three_report.get("topTenSuppliersInfo", [])
        bottomTenCustomersInfo = three_report.get("bottomTenCustomersInfo", [])

        # 税据、票据 3.主营业务分析（非表格）/10.1.去年以及近期公司纳税收入纳税情况（非表格）/ 公司银行近半年{{进项收入总和}}
        financialManager = accreditation_data.get(INTERFACE_TAXMONEY_DATA, {}).get("parsedTaxInfo", {})
        ratting_other_information = (accreditation_data.get(INTERFACE_RATING_OTHER_INFORMATION, {})
                                     .get("rattingOtherInformation", {}))
        # 10.经营现金流（非表格）
        cashFlow = ratting_other_information.get("modelBeCurrentProcessingFieldTableTaxDTO", {}).get("las6mBusInc", 0)
        financialIndicatorsAnalysis = ratting_other_information.get("financialIndicatorsAnalysis", [])
        cashFlow_6_info = {
            "cashTotalMoney": cashFlow,
            "cashFinancialIndicatorsAnalysis": financialIndicatorsAnalysis
        }  # 近半年分析
        # 10.1.去年以及近期公司纳税收入纳税情况（非表格） 税务评级 开票
        credit = financialManager.get("taxCompanyCreditLevel", [])
        if credit:
            taxRating = credit[0].get("taxRating", "")
        else:
            taxRating = ""

        # 提取 税务收入和支付历史
        taxRevenueInvoice = ratting_other_information.get("invoiceHistoryLast12Months", [])  # 开票
        taxRevenuePayment = ratting_other_information.get("taxPaymentHistoryLast12Months", [])  # 纳税

        # 组合成 taxRevenueInfo 字典
        taxRevenueInfo = {
            "taxRating": taxRating,
            "invoiceHistoryLast12Months": taxRevenueInvoice,
            "taxPaymentHistoryLast12Months": taxRevenuePayment
        }

        # 三年、当期、近期财务报表
        threeFinancial_reports = {
            'assetLiability': accreditation_data.get(INTERFACE_TOP_BOTTOM_SUPPLIERS, {}).get('assetLiability', []),
            'incomeStatement': accreditation_data.get(INTERFACE_TOP_BOTTOM_SUPPLIERS, {}).get('incomeStatement', []),
            'cashFlowStatement': accreditation_data.get(INTERFACE_TOP_BOTTOM_SUPPLIERS, {})
            .get('cashFlowStatement', [])
        }
        # 获取开始时间
        start = financialManager.get('taxCompanyBasicInfo', [{}])[0].get('startOperationDate', '')

        # 将开始时间转换为日期对象
        if start:
            start_date = datetime.strptime(start, "%Y-%m-%d")
        else:
            start_date = None

        # 获取当前时间
        current_date = datetime.now()

        # 计算经营年限
        operating_years = 0
        if start_date:
            operating_years = current_date.year - start_date.year
            if (current_date.month, current_date.day) < (start_date.month, start_date.day):
                operating_years -= 1
        qijingying_analysis = accreditation_data.get(INTERFACE_BUSINESS_ANALYSIS, {}).get("businessAnalysis", [])

        # 将 operating_years 添加到 qijingying_analysis 的每个元素中
        for analysis in qijingying_analysis:
            analysis['operating_years'] = operating_years

        enterpriseValueAssessments = jiazhi_pingu.get("enterpriseValueAssessments", 0.0)  # 企业价值评估
        enterpriseRiskDisclosure = jiazhi_pingu.get("enterpriseRiskDisclosure", {})  # 风险揭示-评估
        fundsOccupancyRisk = jiazhi_pingu.get("fundsOccupancyRisk", {})  # 资金占用风险
        customerChurnInfo = jingying_canmo.get("customerChurnInfo", {})  # 大客户流失风险)
        supplierConcentrationInfo = jingying_canmo.get("supplier_concentration_info", {})  # 供应商集中风险
        productQualityInfo = jingying_canmo.get("product_quality_info", {})  # 产品/服务质量风险
        # 财务指标分析
        financialAnalysis = jiazhi_pingu.get("financialAnalysis", {})  # 财务指标分析

        JuTiProductYewu = ratting_other_information.get("JuTiProductYewu", [])  # 具体产品业务
        fsds = financialManager.get("taxCompanyBasicInfo", [])  # 财务负责人
        fs = [fincal.get("financeManagerName", "") for fincal in fsds]

        authFinancing = {
            "enterpriseComprehensiveRating": zong_he_pingji,  # 企业综合评级信息
            "businessRisk": business_risk_Analisys,  # 经营风险分析
            "financeProductReport": finance_P_R,  # 产品银行推荐
            "financeMatchRecord": finance_M_R,  # 以往融资匹配记录
            "creditRecord": credit_R,  # 公司信贷记录
            "taxRiskSummary": risk_R,  # 税收风险
            "enterpriseValueAssessments": enterpriseValueAssessments,  # 企业价值评估
            "enterpriseRiskDisclosure": enterpriseRiskDisclosure,  # 企业风险评估
            "taxRiskAnalysis": shuiwu_risk,  # 税务风险及建议
            "fundsOccupancyRisk": fundsOccupancyRisk,  # 资金占用风险
            "customerChurnInfo": customerChurnInfo,  # 大客户流失风险
            "supplierConcentrationInfo": supplierConcentrationInfo,  # 供应商集中风险
            "productQualityInfo": productQualityInfo,  # 产品/服务质量风险
            "matchingPreferentialPolicies": youhui_zc,  # 可匹配优惠政策（财政补贴报告）

            'businessAnalysis': qijingying_analysis,  # 经营情况分析
            'JuTiProductYewu': JuTiProductYewu,  # 具体产品业务
            'topTenSuppliersInfo': topTenSuppliersInfo,  # 上游前十大供应商及客户信息
            'bottomTenCustomersInfo': bottomTenCustomersInfo,  # 下游前十大销售商及客户信息
            'operatingCashFlow': cashFlow_6_info,  # 经营现金流公司银行近半年
            'taxRevenueInfo': taxRevenueInfo,  # 去年以及近期公司纳税收入纳税情况
            'financialStatementData': accreditation_data.get(INTERFACE_TOP_BOTTOM_SUPPLIERS, {})
            .get('financialStatementData', []),  # 财务报表数据(当期/或者上一个会计期间的)
            'recentFinancialStatements': threeFinancial_reports,  # 三年、当期、近期财务报表
            'financialAnalysis': financialAnalysis,  # 财务指数分析

            'rattingOtherInformation': ratting_other_information,  # 其他信息
            'financeManager': fs,  # 财务负责人
        }

        return authFinancing

    @classmethod
    def combine_unAuth_auth_data(cls, combine_datas, reportData=None):
        """
        授权非授权数据数据库返回聚合融资报告
        """
        # 解析 JSONPath 表达式
        # 获取授权数据
        jsonpath_expr_zong_he_pingji = parse('$.FullAuthorizationInfo.enterpriseComprehensiveRating')  # 企业综合评级信息
        jsonpath_expr_businessRisk = parse('$.FullAuthorizationInfo.businessRisk')  # 经营风险
        jsonpath_expr_financeProductReport = parse('$.FullAuthorizationInfo.financeProductReport')  # 产品银行推荐
        jsonpath_expr_financeMatchRecord = parse('$.FullAuthorizationInfo.financeMatchRecord')  # 以往融资匹配记录
        jsonpath_expr_creditRecord = parse('$.FullAuthorizationInfo.creditRecord')  # 公司信贷记录
        jsonpath_expr_taxRiskSummary = parse('$.FullAuthorizationInfo.taxRiskSummary')  # 税收风险
        jsonpath_expr_enterpriseValueAssessments = parse(
            '$.FullAuthorizationInfo.enterpriseValueAssessments')  # 企业价值评估
        jsonpath_expr_enterpriseRiskDisclosure = parse(
            '$.FullAuthorizationInfo.enterpriseRiskDisclosure')  # 企业风险披露
        jsonpath_expr_shuiwu_risk = parse('$.FullAuthorizationInfo.taxRiskAnalysis')  # 税务风险及建议
        jsonpath_expr_fundsOccupancyRisk = parse('$.FullAuthorizationInfo.fundsOccupancyRisk')  # 资金占用风险
        jsonpath_expr_big_customer = parse('$.FullAuthorizationInfo.customerChurnInfo')  # 大客户流失风险
        jsonpath_expr_big_supplier = parse(
            '$.FullAuthorizationInfo.supplierConcentrationInfo')  # 供应商集中风险
        jsonpath_expr_big_product = parse(
            '$.FullAuthorizationInfo.productQualityInfo')  # 产品/服务质量风险
        jsonpath_expr_youhui_zc = parse('$.FullAuthorizationInfo.matchingPreferentialPolicies')  # 可匹配优惠政策（财政补贴报告）

        jsonpath_expr_value_businessAnalysis = parse('$.FullAuthorizationInfo.businessAnalysis')  # 主营业务与主导产品总结分析
        jsonpath_expr_JuTiProductYewu = parse('$.FullAuthorizationInfo.JuTiProductYewu')  # 具体产品业务
        jsonpath_expr_value_topTenSuppliersInfo = parse('$.FullAuthorizationInfo.topTenSuppliersInfo')  # 上游前十大供应商及客户信息
        jsonpath_expr_value_bottomTenCustomersInfo = parse(
            '$.FullAuthorizationInfo.bottomTenCustomersInfo')  # 下游前十大销售商及客户信息

        jsonpath_expr_operatingCashFlow = parse('$.FullAuthorizationInfo.operatingCashFlow')  # 经营现金流公司银行近半年
        jsonpath_expr_value_taxRevenueInfo = parse('$.FullAuthorizationInfo.taxRevenueInfo')  # 去年以及近期公司纳税收入纳税情况
        jsonpath_expr_value_financialStatementData = parse(
            '$.FullAuthorizationInfo.financialStatementData')  # 财务报表数据(当期/或者上一个会计期间的)
        jsonpath_expr_value_recentFinancialStatements = parse(
            '$.FullAuthorizationInfo.recentFinancialStatements')  # 三年、当期、近期财务报表
        jsonpath_expr_value_financialAnalysis = parse('$.FullAuthorizationInfo.financialAnalysis')  # 财务指数分析

        jsonpath_expr_value_ratting_other_information = parse(
            '$.FullAuthorizationInfo.rattingOtherInformation')  # 获取基本信息中授权信息
        jsonpath_expr_value_financeManager = parse(
            '$.FullAuthorizationInfo.financeManager')  # 财务负责人

        # 获取非授权数据
        jsonpath_expr_basic_info = parse('$.FullUnAuthorizationInfo.basicInfo')  # 申请人基本情况
        jsonpath_expr_mainSub = parse('$.FullUnAuthorizationInfo.mainSubsidiaryInfo')  # 主要子公司信息
        jsonpath_expr_equity = parse('$.FullUnAuthorizationInfo.equityFinancingInfo')  # 企业融资信息
        jsonpath_expr_historical = parse('$.FullUnAuthorizationInfo.historicalChangesMarketPosition')  # 企业历史沿革
        jsonpath_expr_creditReport = parse('$.FullUnAuthorizationInfo.creditReporting')  # 银行征信
        jsonpath_expr_creditCheck = parse('$.FullUnAuthorizationInfo.creditCheckInfo')  # 企业信用检查
        jsonpath_expr_enterprise = parse('$.FullUnAuthorizationInfo.enterpriseInnovationScore')  # 企业技术分数
        jsonpath_expr_highTech = parse('$.FullUnAuthorizationInfo.highTechCertifications')  # 高端技术认证

        # 提取数据并检查是否存在
        def extract_and_check(expr, key):
            match = expr.find(combine_datas)
            if match:
                return match[0].value
            else:
                logger.warning(f"字段 {key} 未找到")
                return None

        def extract_and_check_reportData(expr, key):
            match = expr.find(reportData)
            if match:
                return match[0].value
            else:
                logger.warning(f"字段 {key} 未找到")
                return None

        # 提取授权数据
        zongHe = extract_and_check(jsonpath_expr_zong_he_pingji, 'enterpriseComprehensiveRating')  # 企业综合评级信息
        business_r_a = extract_and_check(jsonpath_expr_businessRisk, 'businessRisk')  # 经营风险
        finance_p_r = extract_and_check(jsonpath_expr_financeProductReport, 'financeProductReport')  # 产品银行推荐
        finance_m_r = extract_and_check(jsonpath_expr_financeMatchRecord, 'financeMatchRecord')  # 以往融资匹配记录
        credit_r = extract_and_check(jsonpath_expr_creditRecord, 'creditRecord')  # 公司信贷记录
        riskP_r = extract_and_check(jsonpath_expr_taxRiskSummary, 'taxRiskSummary')  # 税收风险
        enterpriseValueAssessments = extract_and_check(jsonpath_expr_enterpriseValueAssessments,
                                                       'enterpriseValueAssessments')  # 企业价值评估
        enterpriseRiskDisclosure = extract_and_check(jsonpath_expr_enterpriseRiskDisclosure,
                                                     'enterpriseRiskDisclosure')  # 企业风险揭示
        shuiwu_risk = extract_and_check(jsonpath_expr_shuiwu_risk, 'taxRiskAnalysis')  # 税务风险及建议（税务风险报告）
        fundsOccupancyRisk = extract_and_check(jsonpath_expr_fundsOccupancyRisk, 'fundsOccupancyRisk')  # 资金占用风险
        customer_churn_info = extract_and_check(jsonpath_expr_big_customer, 'customerChurnInfo')  # 大客户流失风险
        supplier_concentration_info = extract_and_check(jsonpath_expr_big_supplier,
                                                        'supplierConcentrationInfo')  # 供应商集中风险
        product_quality_info = extract_and_check(jsonpath_expr_big_product,
                                                 'productQualityInfo')  # 产品/服务质量风险
        fiscalSubsidy = extract_and_check(jsonpath_expr_youhui_zc, 'matchingPreferentialPolicies')  # 可匹配优惠政策（财政补贴报告）

        businessAnalysis = extract_and_check(jsonpath_expr_value_businessAnalysis,
                                             'businessAnalysis')  # 主营业务与主导产品总结分析
        JuTiProductYewu = extract_and_check(jsonpath_expr_JuTiProductYewu, 'JuTiProductYewu')  # 具体产品业务
        topTenSuppliersInfo = extract_and_check(jsonpath_expr_value_topTenSuppliersInfo,
                                                'topTenSuppliersInfo')  # 十大供应商
        bottomTenCustomersInfo = extract_and_check(jsonpath_expr_value_bottomTenCustomersInfo,
                                                   'bottomTenCustomersInfo')  # 十大客户
        operatingCashFlow = extract_and_check(jsonpath_expr_operatingCashFlow,
                                              'operatingCashFlow')  # 经营现金流公司银行近半年
        taxRevenueInfo = extract_and_check(jsonpath_expr_value_taxRevenueInfo,
                                           'taxRevenueInfo')  # 纳税收入基本信息
        financialStatementData = extract_and_check(jsonpath_expr_value_financialStatementData,
                                                   'financialStatementData')  # 财务报表数据(当期/或者上一个会计期间的)
        recentFinancialStatements = extract_and_check(jsonpath_expr_value_recentFinancialStatements,
                                                      'recentFinancialStatements')  # 三年、当期、近期财务报表
        financialAnalysis = extract_and_check(jsonpath_expr_value_financialAnalysis,
                                              'financialAnalysis')  # 财务指标分析

        ratting_other_information = extract_and_check(jsonpath_expr_value_ratting_other_information,
                                                      'rattingOtherInformation')  # 组成企业基本信息关键参数
        financeManager = extract_and_check(
            jsonpath_expr_value_financeManager, 'financeManager')  # 财务负责人

        # 提取非授权数据
        basic_info = extract_and_check(jsonpath_expr_basic_info, 'basicInfo')
        historical = extract_and_check(jsonpath_expr_historical, 'historicalChangesMarketPosition')
        mainSub = extract_and_check(jsonpath_expr_mainSub, 'mainSubsidiaryInfo')
        equity = extract_and_check(jsonpath_expr_equity, 'equityFinancingInfo')
        creditReport = extract_and_check(jsonpath_expr_creditReport, 'creditReporting')
        creditCheck = extract_and_check(jsonpath_expr_creditCheck, 'creditCheckInfo')
        enterprise = extract_and_check(jsonpath_expr_enterprise, 'enterpriseInnovationScore')
        highTech = extract_and_check(jsonpath_expr_highTech, 'highTechCertifications')

        basic_info['financialManager'] = financeManager
        basic_info['yearsOfTaxation'] = (ratting_other_information
                                         .get("vatMaxContNrp", ''))  # 纳税年限
        one = ratting_other_information.get("revenueLastOneYears", 0)  # 近一年纳税收入
        tow = ratting_other_information.get("revenueLastTwoYears", 0)  # 近两年纳税收入
        basic_info["revenueLastTwoYears"] = {
            one: one,
            tow: tow
        }
        basic_info["TaxPayable"] = (ratting_other_information
                                    .get("taxPrevyrTaxPayable", 0))  # 纳税收入

        reportFinaning = {
            "enterpriseComprehensiveRating": zongHe,  # 企业综合评级信息
            "businessRisk": business_r_a,  # 经营风险
            "financeProductReport": finance_p_r,  # 产品银行推荐
            "financeMatchRecord": finance_m_r,  # 以往融资匹配记录
            "creditRecord": credit_r,  # 公司信贷记录
            "taxRiskSummary": riskP_r,  # 税收风险
            "enterpriseValueAssessment": enterpriseValueAssessments,  # 企业价值评估
            "enterpriseRiskDisclosure": enterpriseRiskDisclosure,  # 企业风险揭示
            "taxRisk": shuiwu_risk,  # 税务风险及建议
            "fundsOccupancyRisk": fundsOccupancyRisk,  # 资金占用风险
            "customerChurninfo": customer_churn_info,  # 经营参谋报告(大客户流失风险)
            "supplierConcentrationInfo": supplier_concentration_info,  # 经营参谋报告(供应商集中风险)
            "productQualityInfo": product_quality_info,  # 经营参谋报告(产品/服务质量风险)
            "matchingPreferentialPolicies": fiscalSubsidy,  # 可匹配优惠政策（财政补贴报告）
            'basicInfo': basic_info,  # 企业基本信息
            'businessAnalysis': businessAnalysis,  # 企业经营分析
            'JuTiProductYewu': JuTiProductYewu,  # 具体产品业务
            'historicalChangesMarketPosition': historical,  # 企业历史沿革
            'mainSubsidiaryInfo': mainSub,  # 主要子公司信息
            'equityFinancingInfo': equity,  # 股权融资情况
            'topTenSuppliersInfo': topTenSuppliersInfo,  # 十大供应商信息
            'bottomTenCustomersInfo': bottomTenCustomersInfo,  # 十大客户信息
            'operatingCashFlow': operatingCashFlow,  # 财务情况
            'taxRevenueInfo': taxRevenueInfo,  # 税务收入和支付历史
            "companyPersonCredictInfo": creditReport,  # 征信
            'creditCheckInfo': creditCheck,  # 法律信息
            'financialStatementData': financialStatementData,  # 财务报表数据(当期/或者上一个会计期间的)
            'recentFinancialStatements': recentFinancialStatements,  # 三年财务报表
            'enterpriseInnovationScore': enterprise,  # 科创代码分
            'highTechCertifications': highTech,
            'financialAnalysis': financialAnalysis,  # 财务指标分析
            # 获取科技代码
        }

        if reportData is not None:
            # 报告数据
            # 报告
            # jsonpath_expr_panoramicReport = parse('$.reports.panoramicReport')  # 企业全景报告
            # jsonpath_expr_taxRiskProfessionalReport = parse('$.reports.taxRiskProfessionalReport')  # 税务风险报告-税优版
            # jsonpath_expr_taxRisk2Report = parse('$.reports.taxRisk2Report')  # 税务风险报告-通用版
            jsonpath_expr_tinvestAnalysisReport = parse('$.reports.tinvestAnalysisReport')  # 投资尽调pdf-doc
            jsonpath_expr_jindiaoCompanyAnalysisReport = parse('$.reports.jindiaoCompanyAnalysisReport')  # 企业尽调pdf-doc
            # jsonpath_expr_jindiaoSupplierAnalysisReport = parse(
            #     '$.reports.jindiaoSupplierAnalysisReport')  # 供应商尽调pdf-doc
            # jsonpath_expr_financeReportAnalysisReport = parse('$.reports.financeReportAnalysisReport')  # 获取融资服务报告
            # jsonpath_expr_fiscalSubsidiesAnalysisReport = parse('$.reports.fiscalSubsidiesAnalysisReport')  # 财政补贴文档报告
            # jsonpath_expr_businessStrategyAnalysisReport = parse('$.reports.businessStrategyAnalysisReport')  # 经营参谋报告
            #
            # panoramicReport = extract_and_check_reportData(jsonpath_expr_panoramicReport, 'panoramicReport')  # 企业全景报告
            # taxRiskProfessionalReport = extract_and_check_reportData(jsonpath_expr_taxRiskProfessionalReport,
            #                                                          'taxRiskProfessionalReport')  # 税务风险报告-税优版
            # taxRisk2Report = extract_and_check_reportData(jsonpath_expr_taxRisk2Report, 'taxRisk2Report')  # 税务风险报告-通用版
            tinvestAnalysisReport = extract_and_check_reportData(jsonpath_expr_tinvestAnalysisReport,
                                                                 'tinvestAnalysisReport')  # 投资尽调pdf-doc
            jindiaoCompanyAnalysisReport = extract_and_check_reportData(jsonpath_expr_jindiaoCompanyAnalysisReport,
                                                                        'jindiaoCompanyAnalysisReport')  # 企业尽调pdf-doc
            # jindiaoSupplierAnalysisReport = extract_and_check_reportData(jsonpath_expr_jindiaoSupplierAnalysisReport,
            #                                                              'jindiaoSupplierAnalysisReport')  # 供应商尽调pdf
            # financeReportAnalysisReport = extract_and_check_reportData(jsonpath_expr_financeReportAnalysisReport,
            #                                                            'financeReportAnalysisReport')  # 获取融资服务报告
            # fiscalSubsidiesAnalysisReport = extract_and_check_reportData(jsonpath_expr_fiscalSubsidiesAnalysisReport,
            #                                                              'fiscalSubsidiesAnalysisReport')  # 财政补贴文档报告
            # businessStrategyAnalysisReport = extract_and_check_reportData(jsonpath_expr_businessStrategyAnalysisReport,
            #                                                               'businessStrategyAnalysisReport')  # 经营参谋报告

            reportFinaning["reports"] = {
                # 'panoramicReport': panoramicReport,
                # 'taxRiskProfessionalReport': taxRiskProfessionalReport,
                # 'taxRisk2Report': taxRisk2Report,
                'tinvestAnalysisReport': tinvestAnalysisReport,
                'jindiaoCompanyAnalysisReport': jindiaoCompanyAnalysisReport,
                # 'jindiaoSupplierAnalysisReport': jindiaoSupplierAnalysisReport,
                # 'financeReportAnalysisReport': financeReportAnalysisReport,
                # 'fiscalSubsidiesAnalysisReport': fiscalSubsidiesAnalysisReport,
                # 'businessStrategyAnalysisReport': businessStrategyAnalysisReport
            }
        return reportFinaning

    @classmethod
    async def get_report_by_orderCompany(cls, query_db: AsyncSession, companyId: str,
                                         companyCode: str,
                                         userId: str,
                                         orderNo: Optional[str] = None):

        combine_functions = REPORT_MAP

        existing_data = await AppCompanyDao.get_detail_by_code(
            query_db,
            companyCode,
        )
        if existing_data is None:
            raise ServiceException(message="未找到对应的公司信息")

        report = existing_data.report
        if isinstance(report, str):
            return
        elif report is not None:
            return
        else:
            # 根据公司编码去company_datail表获取最新记录执行方法获取报告连接，并将多个链接构成json串，
            # 更新到company_detail表report字段中
            # 初始化 all_api_data 为 OrderedDict 以保持顺序
            all_api_data = OrderedDict()
            for interface, func in combine_functions.items():
                try:
                    api_data = await cls._call_apiReport_function(
                        interface, func, companyCode, orderNo, userId)

                    # 检查返回的数据是否为字典
                    if isinstance(api_data, dict):
                        all_api_data[interface] = api_data  # 存储带接口名称的数据，保证顺序
                    else:
                        logger.warning(f"API {interface} returned non-dict data, skipping")
                        raise ServiceException(message=f"API {interface} 返回的数据格式不正确")
                except Exception as e:
                    logger.error(f"调用接口 {interface} 失败: {str(e)}")
                    raise ServiceException(message=f"调用接口 {interface} 失败: {str(e)}")

            combined_data = cls.combine_Report_data(all_api_data)
            try:
                await AppCompanyDao.update_company_detail_report(query_db, companyId, companyCode, combined_data)
                await query_db.commit()
                logger.info(f"Transaction committed successfully for companyCode: {companyCode}")
            except Exception as e:
                await query_db.rollback()
                logger.error(f"Transaction rolled back for companyCode {companyCode}: {str(e)}")
                raise ServiceException(message=f"Transaction failed for companyCode {companyCode}", data=str(e))

    @classmethod
    async def _call_apiReport_function(cls, interface, func, companyCode, orderNo, userId):
        """辅助函数，用于使用正确的参数调用 API 函数。"""

        if interface in REPORT_INTERFACE_INTERFACES:
            return func(companyCode, orderNo, userId)
        else:
            logger.warning(f"接口 {interface} 未找到")
            raise ValueError(f"Unknown interface: {interface}")

    @classmethod
    def combine_Report_data(cls, accreditation_data: dict) -> dict:
        # 报告
        # panoramicReport = (accreditation_data.get(INTERFACE_Panoramic_Report, {})
        #                    .get("panoramicReport", ''))  # 企业全景报告
        # taxRiskProfessionalReport = (accreditation_data.get(INTERFACE_Tax_Risk_Professional_Report, {})
        #                              .get("taxRiskProfessionalReport", ''))  # 税务风险报告-税优版
        # taxRisk2Report = (accreditation_data.get(INTERFACE_Tax_Risk2_Report, {})
        #                   .get("taxRisk2Report", ''))  # 税务风险报告-通用版
        tinvestAnalysisReport = (accreditation_data.get(INTERFACE_Tinvest_Analysis_Report, {})
                                 .get("tinvestAnalysisReport", ''))  # 投资尽调pdf-doc
        jindiaoCompanyAnalysisReport = (accreditation_data.get(INTERFACE_Jindiao_Company_Analysis_Report, {})
                                        .get("jindiaoCompanyAnalysisReport", ''))  # 企业尽调pdf-doc
        # jindiaoSupplierAnalysisReport = (accreditation_data.get(INTERFACE_Jindiao_Supplier_Analysis_Report, {})
        #                                  .get("jindiaoSupplierAnalysisReport", ''))  # 供应商尽调pdf-doc
        # financeReportAnalysisReport = (accreditation_data.get(INTERFACE_Finance_Report_Analysis_Report, {})
        #                                .get("financeReportAnalysisReport", ''))  # 获取融资服务报告
        # fiscalSubsidiesAnalysisReport = (accreditation_data.get(INTERFACE_Fiscal_Subsidies_Analysis_Report, {})
        #                                  .get("fiscalSubsidiesAnalysisReport", ''))  # 财政补贴文档报告
        # businessStrategyAnalysisReport = (accreditation_data.get(INTERFACE_Business_Strategy_Analysis_Report, {})
        #                                   .get("businessStrategyAnalysisReport", ''))  # 经营参谋报告

        reportData = {
            "reports": {
                # 'panoramicReport': panoramicReport,  # 企业全景报告
                # 'taxRiskProfessionalReport': taxRiskProfessionalReport,  # 税务风险报告-税优版
                # 'taxRisk2Report': taxRisk2Report,  # 税务风险报告-通用版
                'tinvestAnalysisReport': tinvestAnalysisReport,  # 投资尽调pdf-doc
                'jindiaoCompanyAnalysisReport': jindiaoCompanyAnalysisReport,  # 企业尽调pdf-doc
                # 'jindiaoSupplierAnalysisReport': jindiaoSupplierAnalysisReport,  # 供应商尽调pdf-doc
                # 'financeReportAnalysisReport': financeReportAnalysisReport,  # 获取融资服务报告
                # 'fiscalSubsidiesAnalysisReport': fiscalSubsidiesAnalysisReport,  # 财政补贴文档报告
                # 'businessStrategyAnalysisReport': businessStrategyAnalysisReport  # 经营参谋报告
            }
        }

        return reportData

    @classmethod
    async def getApiCallInfo(cls, query_db: AsyncSession, model: ApiUrlQueryModel, is_page: bool = True):
        """
         分页查询获取调用url接口信息
        """
        result_list = await AppCompanyDao.get_api_call_info(query_db, model=model, is_page=is_page)
        return result_list

    @classmethod
    async def getApiCallCost(cls, query_db: AsyncSession, model: ApiUrlCountQueryModel, is_page: bool = True):
        """
         分组查询获取调用url接口调用次数和价格
        """
        result_list = await AppCompanyDao.get_api_call_counts(query_db, model=model, is_page=is_page)
        return result_list

    @classmethod
    async def getApiCallCostSum(cls, query_db: AsyncSession):
        results = await AppCompanyDao.get_api_call_cost_sum(query_db)
        return results

    @classmethod
    async def updateUserAuthId(cls, query_db, companyCode, userId, auth_id):
        result = await AppCompanyDao.update_user_auth_id(query_db, companyCode, userId, auth_id)
        return result

