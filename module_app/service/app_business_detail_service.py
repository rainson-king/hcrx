import enum
import json
from collections import OrderedDict, defaultdict
from datetime import datetime, timedelta
from typing import Optional, Dict, Any, Tuple

import httpx
from jsonpath_ng import parse
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession

from config.env import TianYanChaConfig, get_config
from module_admin.service.common_service import CommonService
from module_app.entity.vo.app_company_vo import ApiUrlQueryModel, ApiUrlCountQueryModel
from module_tool.util.all_interface_name import INTERFACE_FULL_UN_AUTHORIZATION_INFO, INTERFACE_FULL_AUTHORIZATION_INFO
from module_tool.util.business_contans import *
from module_tool.util.function_business_data_util import get_or_default
from module_tool.util.method_map_business_util import INTERFACE_ANAUTH_MAP, INTERFACE_AUTH_MAP
from exceptions.exception import ServiceException
from module_app.dao.app_company_dao import AppCompanyDao
from module_tool.util.report_contains import *
from module_tool.util.report_map_util import REPORT_MAP, REPORT_TYPE_MAP, REPORT_TYPE_PANORAMIC, REPORT_TYPE_TAX_RISK, \
    REPORT_TYPE_TINVEST, REPORT_TYPE_JINDIAO_COMPANY, REPORT_TYPE_JINDIAO_SUPPLIER, REPORT_TYPE_FINANCE, \
    REPORT_TYPE_FISCAL, REPORT_TYPE_BUSINESS
from utils.common_util import get_uuid, AssertUtil

from utils.log_util import logger

# 天眼查接口
TOKEN_COMPANY_NAME_INTERFACES = [
    INTERFACE_NEWS_OPINION,
    INTERFACE_BUSINESS_DATA,
    INTERFACE_KE_CHUANG_CODE,
    # 新版工商报告信息相关
    NEW_INTERFACE_COMPANY,
    # 上市状态
    NEW_INTERFACE_IS_LISTED,
    # 资质证书
    NEW_INTERFACE_ACCREDITATION,
    # 知识产权
    NEW_INTERFACE_INTELLECTUAL_PROPERTY,
    # 经营风险
    NEW_INTERFACE_MANAGE_RISK,
    # 法律诉讼
    NEW_INTERFACE_LEGAL_CASE,
    # 变更信息 企业历史沿革
    NEW_INTERFACE_CHANGE_INFORMATION,
    # 招投标题
    NEW_INTERFACE_BID_INFO,
    # 股权融资情况
    NEW_INTERFACE_EQUALITY_FINANCING,
]
# 无需授权微风企接口
TOKEN_COMPANY_NAME_INTERFACES_WEIFENGQI = [
    INTERFACE_COMPONENT,  # 公司信息
    INTERFACE_ZHENGXIN_INFO  # 征信
]

# 授权接口
TOKEN_COMPANY_NAME_AUTHORIZATION_INTERFACES = [
    INTERFACE_VALUE_ASSESSMENT,  # 价值评估
    INTERFACE_TOP_BOTTOM_SUPPLIERS,  # 10大供应商及客户信息
    INTERFACE_TAXMONEY_DATA,  # 财务名称 纳税等级  股东
    INTERFACE_BUSINESS_ANALYSIS,  # 企业经营情况分析(表格)-分析总结 -微风企 税票据分析接口-v2.24
]

TOKEN_COMPANY_TAXNO_INTERFACE = [
    INTERFACE_RATING_OTHER_INFORMATION,  # 组成企业的其他信息
]

# 报告接口
REPORT_INTERFACE_INTERFACES = {
    INTERFACE_Panoramic_Report,  # 企业全景报告
    INTERFACE_Tax_Risk_Professional_Report,  # 税务风险报告-税优版
    INTERFACE_Tinvest_Analysis_Report,  # 投资尽调pdf-doc
    INTERFACE_Jindiao_Company_Analysis_Report,  # 企业尽调pdf-doc
    INTERFACE_Jindiao_Supplier_Analysis_Report,  # 供应商尽调pdf-do
    INTERFACE_Finance_Report_Analysis_Report,  # 获取融资服务报告
    INTERFACE_Fiscal_Subsidies_Analysis_Report,  # 财政补贴文档报告
    INTERFACE_Business_Strategy_Analysis_Report  # 经营参谋报告
}

REPORT_REQUIRE_MAP = {
    REPORT_TYPE_PANORAMIC: 'panoramicReport',
    REPORT_TYPE_TAX_RISK: 'taxRiskProfessionalReport',
    REPORT_TYPE_TINVEST: 'tinvestAnalysisReport',
    REPORT_TYPE_JINDIAO_COMPANY: 'jindiaoCompanyAnalysisReport',
    REPORT_TYPE_JINDIAO_SUPPLIER: 'jindiaoSupplierAnalysisReport',
    REPORT_TYPE_FINANCE: 'financeReportAnalysisReport',
    REPORT_TYPE_FISCAL: 'fiscalSubsidiesAnalysisReport',
    REPORT_TYPE_BUSINESS: 'businessStrategyAnalysisReport'
}

# 报告显示名称映射
REPORT_TYPE_NAME_MAP = {
    REPORT_TYPE_PANORAMIC: "企业全景报告",
    REPORT_TYPE_TAX_RISK: "税务风险报告-税优版",
    REPORT_TYPE_TINVEST: "投资尽调报告",
    REPORT_TYPE_JINDIAO_COMPANY: "企业尽调报告",
    REPORT_TYPE_JINDIAO_SUPPLIER: "供应商尽调报告",
    REPORT_TYPE_FINANCE: "融资服务报告",
    REPORT_TYPE_FISCAL: "财政补贴报告",
    REPORT_TYPE_BUSINESS: "经营参谋报告"
}


#  报告类型,0 融资报告,1 工商报告,2 企业全局报告,3 税务风险报告-税优版,4 投资尽调报告,"
#                                                           "5 企业尽调报告,6 供应商尽调报告, 7 融资服务报告, 8 财政补贴报告, 9 经营参谋报告 ")

class AppBusinessDetailsService:
    @classmethod
    async def get_or_fetch_data_auth_anAuth(cls, query_db: AsyncSession, companyCode: str,
                                            userId: str,
                                            token: Optional[str] = None,
                                            companyName: Optional[str] = None,
                                            orderNo: Optional[str] = None,
                                            fetch_function=None,
                                            financing_report: Optional[int] = None,
                                            combine_functions: dict = None,

                                            taxNo: Optional[str] = None):

        now = datetime.now()
        if not token:
            token = TianYanChaConfig.TIANYAN_TOKEN

        try:
            # Step 1: 根据报告类型判断接口类型及组合映射
            interface_detail, combine_functions = cls._determine_interface_type(financing_report, orderNo)

            # Step 2: 查询是否存在根据新字段公司的授权和非授权时间判断是否存在15天内已有数据
            try:
                existing_data = await AppCompanyDao.get_company_data_information(
                    query_db, companyCode, userId, interface_detail, financing_report, orderNo
                )
            except SQLAlchemyError as e:
                logger.exception(f"查询公司数据失败: {companyCode}, 错误: {str(e)}")
                raise ServiceException(message="数据库查询失败", data=str(e))

            # Step 3: 获取企业信息并传递订单号获取成功授权的订单号
            #   Step 3.1 orderNo 部分
            #   Step 3.2 订单号的获取是根据公司取获取
            #   取最新的那条记录
            userCompany = None
            if interface_detail == INTERFACE_FULL_AUTHORIZATION_INFO:
                userCompany, orderNo, taxNo = await cls._prepare_user_company_info(query_db, companyCode, userId,
                                                                                   orderNo
                                                                                   , taxNo)
            # Step 4: 处理已有数据的情况
            if existing_data:
                # 加过滤处理，如果查询的是授权报告且授权信息已过期（无法获取orderNo和taxNo），跳过
                if interface_detail == INTERFACE_FULL_AUTHORIZATION_INFO and (not taxNo or not orderNo):
                    pass
                else:
                    return await cls._process_existing_data_case(
                        query_db, existing_data, companyCode, userId, interface_detail,
                        token, companyName, orderNo, fetch_function, combine_functions, taxNo
                    )

            # 如果没有数据，授权记录也没有/或者过期了，则获取非授权/授权报告中没有订单号（授权过期）
            if userCompany is None or userCompany.authorized_time is None or cls.is_time_expired_from_obj(
                    userCompany.authorized_time, now) or (not orderNo and interface_detail == INTERFACE_FULL_AUTHORIZATION_INFO):
                all_api_data = await cls._fetch_new_data_and_save(
                    token, companyCode, companyName, orderNo, INTERFACE_FULL_UN_AUTHORIZATION_INFO,
                    userId, taxNo, fetch_function, INTERFACE_ANAUTH_MAP
                )

                # Step 6: 保存数据到数据库
                return await cls._save_data_to_db_and_update_time(
                    query_db, companyCode, userId, INTERFACE_FULL_UN_AUTHORIZATION_INFO, all_api_data
                )
            else:
                # Step 5: 如果没有数据，则调用API获取并保存
                all_api_data = await cls._fetch_new_data_and_save(
                    token, companyCode, companyName, orderNo, interface_detail,
                    userId, taxNo, fetch_function, combine_functions
                )

                # Step 6: 保存数据到数据库
                return await cls._save_data_to_db_and_update_time(
                    query_db, companyCode, userId, interface_detail, all_api_data
                )

        except Exception as e:
            logger.exception(f"获取或保存数据失败: {companyCode} - {str(e)}")
            await query_db.rollback()
            raise ServiceException(message=f"获取或保存数据失败: {companyCode}", data=str(e))

    @classmethod
    def _determine_interface_type(cls, financing_report, orderNo):
        # 根据financing_report
        """判断接口类型（授权/非授权）"""
        # 如果根据financing_report为0，则返回授权接口，否则返回非授权接口
        if financing_report == 0 or orderNo:
            return INTERFACE_FULL_AUTHORIZATION_INFO, INTERFACE_AUTH_MAP
        else:
            return INTERFACE_FULL_UN_AUTHORIZATION_INFO, INTERFACE_ANAUTH_MAP

    @classmethod
    async def _prepare_user_company_info(cls, query_db, companyCode, userId, orderNo, taxNo):

        """获取企业信息与订单号"""
        try:
            appCompany = await AppCompanyDao.get_appCompany_by_code(query_db, companyCode)
            user_company = await AppCompanyDao.get_appUserCompany_by_userId(query_db, userId, appCompany.id)
        except SQLAlchemyError as e:
            logger.exception(f"获取企业信息失败: {companyCode}, 错误: {str(e)}")
            raise ServiceException(message="数据库操作失败", data=str(e))

        if user_company is None:
            raise ServiceException(message="公司不存在")

        authOrderNo, tax_No = await cls._fetch_order_no(query_db, appCompany.id)
        if authOrderNo and tax_No:
            orderNo = authOrderNo
            taxNo = tax_No

        return user_company, orderNo, taxNo

    @classmethod
    async def _process_existing_data_case(cls, query_db, existing_data, companyCode, userId,
                                          interface_detail, token, companyName, orderNo,
                                          fetch_function, combine_functions, taxNo):
        """处理已有数据的情况"""
        try:
            info_dict = json.loads(existing_data.info)
            auth_id = info_dict.get('authId')

            # 检查 authId
            if auth_id is None:
                raise ServiceException(message=f"authId not found in existing_data.info {existing_data.info}")

            # 未授权状态
            if auth_id == 0:
                return await cls._handle_auth_id_0_case(
                    query_db, existing_data, companyCode, userId, interface_detail,
                    info_dict, token, companyName, orderNo, fetch_function, combine_functions, taxNo
                )
            # 授权状态
            elif auth_id == 1:

                if orderNo is None:
                    _, orderNo, taxNo = await cls._prepare_user_company_info(query_db, companyCode, userId,
                                                                             orderNo
                                                                             , taxNo)
                return await cls._handle_auth_id_1_case(
                    query_db, existing_data, companyCode, userId, interface_detail,
                    info_dict, token, companyName, orderNo, fetch_function, combine_functions, taxNo
                )
        except Exception as e:
            logger.exception(f"处理 existing_data 时发生错误: {e}")
            await query_db.rollback()
            raise e

    @classmethod
    async def _handle_auth_id_0_case(cls, query_db, existing_data, companyCode, userId,
                                     interface_detail, info_dict, token, companyName, orderNo,
                                     fetch_function, combine_functions, taxNo):
        """处理 auth_id == 0 的情况"""
        try:
            data = info_dict.get('data')
            if data.get(INTERFACE_FULL_AUTHORIZATION_INFO) is None:
                jsonpath_expr = parse(f'$.{INTERFACE_FULL_UN_AUTHORIZATION_INFO}')
                match = jsonpath_expr.find(info_dict.get('data'))
                jsonpath_expr_report = parse(f'$.reports')
                match_report = jsonpath_expr_report.find(info_dict.get('report'))

                if match and match_report:
                    return match[0].value, 1
                elif match:
                    return match[0].value, 0
                else:
                    combine_functions = INTERFACE_ANAUTH_MAP
                    all_api_data = await cls._new_data_and_save(
                        token, companyCode, companyName, orderNo, INTERFACE_FULL_UN_AUTHORIZATION_INFO,
                        userId, taxNo, fetch_function, combine_functions
                    )

                    combined_data = cls.combine_unAuth_data(all_api_data)
                    Auth_unAuth_info = {INTERFACE_FULL_UN_AUTHORIZATION_INFO: combined_data}
                    details = {"unauthorized": INTERFACE_FULL_UN_AUTHORIZATION_INFO,
                               "unauthorized_time": datetime.now().isoformat()}
                    authData = info_dict.get('data')

                    try:
                        await AppCompanyDao.update_company_data_information(
                            query_db, companyCode, Auth_unAuth_info, details, authData
                        )
                    except SQLAlchemyError as e:
                        logger.exception(f"更新公司非授权数据失败: {companyCode}, 错误: {str(e)}")
                        raise ServiceException(message="数据库更新失败", data=str(e))

                    try:
                        await query_db.commit()
                    except SQLAlchemyError as e:
                        await query_db.rollback()
                        logger.exception("事务提交失败")
                        raise ServiceException(message="事务提交失败", data=str(e))

                    try:
                        existing_data = await AppCompanyDao.get_detail_by_code(query_db, companyCode)
                    except SQLAlchemyError as e:
                        logger.exception(f"查询公司详情失败: {companyCode}, 错误: {str(e)}")
                        raise ServiceException(message="数据库查询失败", data=str(e))

                    if existing_data:
                        try:
                            info_dicts = json.loads(existing_data.info)
                        except json.JSONDecodeError as e:
                            logger.exception("解析 existing_data.info 失败")
                            raise ServiceException(message="数据解析失败", data=str(e))

                        report_data = cls.safe_json_load(existing_data.report)

                        jsonpath_expr_unAuth = parse(f'$.{INTERFACE_FULL_UN_AUTHORIZATION_INFO}')
                        matchUnAuth = jsonpath_expr_unAuth.find(info_dicts)

                        jsonpath_expr_reports = parse(f'$.reports')
                        match_reports = jsonpath_expr_reports.find(report_data)

                        if matchUnAuth and match_reports:
                            return matchUnAuth[0].value, 1
                        elif matchUnAuth:
                            return matchUnAuth[0].value, 0
                        else:
                            raise ServiceException(
                                message=f"接口数据不存在, 解析 existing_data.info 失败 {existing_data.info}")
                    else:
                        raise ServiceException(
                            message=f"existing_data is None for companyCode {companyCode}")
            else:
                all_api_data = await cls._fetch_new_data_and_save(
                    token, companyCode, companyName, orderNo, INTERFACE_FULL_UN_AUTHORIZATION_INFO,
                    userId, taxNo, fetch_function, combine_functions
                )

                combined_data = cls.combine_unAuth_data(all_api_data)
                Auth_unAuth_info = {INTERFACE_FULL_UN_AUTHORIZATION_INFO: combined_data}
                details = {"unauthorized": INTERFACE_FULL_UN_AUTHORIZATION_INFO,
                           "unauthorized_time": datetime.now().isoformat()}
                authData = info_dict.get('data')

                try:
                    await AppCompanyDao.update_company_data_information(
                        query_db, companyCode, Auth_unAuth_info, details, authData
                    )
                except SQLAlchemyError as e:
                    logger.exception(f"更新公司非授权数据失败: {companyCode}, 错误: {str(e)}")
                    raise ServiceException(message="数据库更新失败", data=str(e))

                try:
                    await query_db.commit()
                except SQLAlchemyError as e:
                    await query_db.rollback()
                    logger.exception("事务提交失败")
                    raise ServiceException(message="事务提交失败", data=str(e))

                try:
                    existing_data = await AppCompanyDao.get_detail_by_code(query_db, companyCode)
                except SQLAlchemyError as e:
                    logger.exception(f"查询公司详情失败: {companyCode}, 错误: {str(e)}")
                    raise ServiceException(message="数据库查询失败", data=str(e))

                if existing_data:
                    try:
                        info_dicts = json.loads(existing_data.info)
                    except json.JSONDecodeError as e:
                        logger.exception("解析 existing_data.info 失败")
                        raise ServiceException(message="数据解析失败", data=str(e))

                    jsonpath_expr_unAuth = parse(f'$.{INTERFACE_FULL_UN_AUTHORIZATION_INFO}')
                    matchUnAuth = jsonpath_expr_unAuth.find(info_dicts)

                    if matchUnAuth:
                        return matchUnAuth[0].value, 0
                    else:
                        raise ServiceException(
                            message=f"接口数据不存在, 解析 existing_data.info 失败 {existing_data.info}")
                else:
                    raise ServiceException(
                        message=f"existing_data is None for companyCode {companyCode}")

        except Exception as e:
            logger.exception(f"处理 auth_id=0 情况时发生错误: {e}")
            await query_db.rollback()
            raise ServiceException(message="处理非授权数据失败", data=str(e))

    @classmethod
    async def _handle_auth_id_1_case(cls, query_db, existing_data, companyCode, userId,
                                     interface_detail, info_dict, token, companyName, orderNo,
                                     fetch_function, combine_functions, taxNo):
        """处理 auth_id == 1 的情况"""
        try:
            data = info_dict.get('data')
            if data.get(INTERFACE_FULL_AUTHORIZATION_INFO) is None:
                all_api_data = await cls._fetch_new_data_and_save(
                    token, companyCode, companyName, orderNo, INTERFACE_FULL_AUTHORIZATION_INFO,
                    userId, taxNo, fetch_function, INTERFACE_AUTH_MAP
                )

                combined_data = cls.combine_Auth_data(all_api_data)
                Auth_unAuth_info = {INTERFACE_FULL_AUTHORIZATION_INFO: combined_data}
                details = {"authorized": INTERFACE_FULL_AUTHORIZATION_INFO,
                           "authorized_time": datetime.now().isoformat()}

                try:
                    await AppCompanyDao.save_or_update_company_data_information(
                        query_db, companyCode, Auth_unAuth_info, details, userId
                    )
                except SQLAlchemyError as e:
                    logger.exception(f"保存授权数据失败: {companyCode}, 错误: {str(e)}")
                    raise ServiceException(message="数据库操作失败", data=str(e))

                logger.info("保存授权数据到数据库,更新用户授权时间")

                try:
                    await query_db.commit()
                except SQLAlchemyError as e:
                    await query_db.rollback()
                    logger.exception("事务提交失败")
                    raise ServiceException(message="事务提交失败", data=str(e))

                try:
                    existing_data = await AppCompanyDao.get_detail_by_code(query_db, companyCode)
                except SQLAlchemyError as e:
                    logger.exception(f"查询公司详情失败: {companyCode}, 错误: {str(e)}")
                    raise ServiceException(message="数据库查询失败", data=str(e))

                if existing_data:
                    try:
                        info_dict = cls.safe_json_load(existing_data.info)
                        report_data = cls.safe_json_load(existing_data.report)
                    except Exception as e:
                        logger.exception("解析 info 或 report 字段失败")
                        raise ServiceException(message="数据解析失败", data=str(e))

                    mix_data = cls.combine_unAuth_auth_data(info_dict, report_data) if report_data \
                        else cls.combine_unAuth_auth_data(info_dict)

                    return mix_data, 1
                else:
                    raise ServiceException(
                        message=f"existing_data is None for companyCode {companyCode}")
            else:
                jsonpath_expr_auth = parse(f'$.{INTERFACE_FULL_AUTHORIZATION_INFO}')
                jsonpath_expr_unAuth = parse(f'$.{INTERFACE_FULL_UN_AUTHORIZATION_INFO}')
                jsonpath_expr_report = parse(f'$.reports')

                matchAuth = jsonpath_expr_auth.find(info_dict.get('data'))
                matchUnAuth = jsonpath_expr_unAuth.find(info_dict.get('data'))
                report_data = info_dict.get('report')
                matchReport = jsonpath_expr_report.find(report_data) if report_data is not None else []

                if matchAuth and matchUnAuth:
                    mix_data = cls.combine_unAuth_auth_data(info_dict.get("data"),
                                                            report_data) if matchReport \
                        else cls.combine_unAuth_auth_data(info_dict.get("data"))
                    return mix_data, 1
                elif matchAuth:
                    interface_detail = INTERFACE_FULL_UN_AUTHORIZATION_INFO
                    combine_functions = INTERFACE_ANAUTH_MAP

                    all_api_data = await cls._fetch_new_data_and_save(
                        token, companyCode, companyName, orderNo, interface_detail,
                        userId, taxNo, fetch_function, combine_functions
                    )

                    combined_data = cls.combine_unAuth_data(all_api_data)
                    Auth_unAuth_info = {interface_detail: combined_data}
                    details = {"unauthorized": interface_detail, "unauthorized_time": datetime.now().isoformat()}
                    authData = info_dict.get('data')

                    try:
                        await AppCompanyDao.update_company_data_information(
                            query_db, companyCode, Auth_unAuth_info, details, authData
                        )
                    except SQLAlchemyError as e:
                        logger.exception(f"更新公司非授权数据失败: {companyCode}, 错误: {str(e)}")
                        raise ServiceException(message="数据库更新失败", data=str(e))

                    try:
                        await query_db.commit()
                    except SQLAlchemyError as e:
                        await query_db.rollback()
                        logger.exception("事务提交失败")
                        raise ServiceException(message="事务提交失败", data=str(e))

                    try:
                        existing_data = await AppCompanyDao.get_detail_by_code(query_db, companyCode)
                    except SQLAlchemyError as e:
                        logger.exception(f"查询公司详情失败: {companyCode}, 错误: {str(e)}")
                        raise ServiceException(message="数据库查询失败", data=str(e))

                    if existing_data:
                        try:
                            info_dict = cls.safe_json_load(existing_data.info)
                            report_data = cls.safe_json_load(existing_data.report)
                        except Exception as e:
                            logger.exception("解析 info 或 report 字段失败")
                            raise ServiceException(message="数据解析失败", data=str(e))

                        mix_data = cls.combine_unAuth_auth_data(info_dict, report_data) if report_data \
                            else cls.combine_unAuth_auth_data(info_dict)

                        return mix_data, 1
                    else:
                        raise ServiceException(
                            message=f"existing_data is None for companyCode {companyCode}")
                elif matchUnAuth:
                    mix_data = cls.match_unAuth_data(matchUnAuth[0].value)
                    return mix_data, 0
                else:
                    raise ServiceException(message=f"接口 {interface_detail} 不存在 existing_data.info")

        except Exception as e:
            logger.exception(f"处理 auth_id=1 情况时发生错误: {e}")
            await query_db.rollback()
            raise ServiceException(message="处理授权数据失败/没有授权记录或授权过期", data=str(e))

    @classmethod
    async def _fetch_new_data_and_save(cls, token, companyCode, companyName, orderNo, interface_detail,
                                       userId, taxNo, fetch_function, combine_functions):

        # 先去查orderNO是否存在

        """调用 API 获取新数据"""
        all_api_data = OrderedDict()

        if combine_functions:
            for interface, func in combine_functions.items():
                try:
                    api_data = await cls._call_api_function(
                        interface, func, token, companyCode, companyName, orderNo,
                        interface_detail, userId, taxNo
                    )
                    if isinstance(api_data, dict):
                        all_api_data[interface] = api_data
                    else:
                        logger.warning(f"API {interface} returned non-dict data, skipping")
                        raise ServiceException(message=f"API {interface} 返回的数据格式不正确")
                except Exception as e:
                    logger.error(f"调用接口 {interface} 失败: {str(e)}")
                    raise e
        else:
            try:
                api_data = await cls._call_fetch_function(fetch_function, token, companyCode, companyName,
                                                          interface_detail, orderNo, userId, taxNo)
                if isinstance(api_data, dict):
                    all_api_data[interface_detail] = api_data
                else:
                    logger.warning(f"API {interface_detail} returned non-dict data, skipping")
                    raise ServiceException(message=f"API {interface_detail} 返回的数据格式不正确")
            except Exception as e:
                logger.error(f"调用接口 {interface_detail} 失败: {str(e)}")
                raise e

        return all_api_data

    @classmethod
    async def _new_data_and_save(cls, token, companyCode, companyName, orderNo, interface_detail,
                                 userId, taxNo, fetch_function, combine_functions):

        """调用 API 获取新数据"""
        all_api_data = OrderedDict()

        if combine_functions:
            for interface, func in combine_functions.items():
                try:
                    api_data = await cls._call_au_function(
                        interface, func, token, companyCode, companyName, orderNo,
                        interface_detail, userId, taxNo
                    )
                    if isinstance(api_data, dict):
                        all_api_data[interface] = api_data
                    else:
                        logger.warning(f"API {interface} returned non-dict data, skipping")
                        raise ServiceException(message=f"API {interface} 返回的数据格式不正确")
                except Exception as e:
                    logger.error(f"调用接口 {interface} 失败: {str(e)}")
                    raise e
        else:
            try:
                api_data = await cls._call_fetch_function(fetch_function, token, companyCode, companyName,
                                                          interface_detail, orderNo, userId, taxNo)
                if isinstance(api_data, dict):
                    all_api_data[interface_detail] = api_data
                else:
                    logger.warning(f"API {interface_detail} returned non-dict data, skipping")
                    raise ServiceException(message=f"API {interface_detail} 返回的数据格式不正确")
            except Exception as e:
                logger.error(f"调用接口 {interface_detail} 失败: {str(e)}")
                raise e

        return all_api_data

    @classmethod
    async def _save_data_to_db_and_update_time(cls, query_db, companyCode, userId, interface_detail, all_api_data):
        """保存数据并更新用户时间"""
        try:
            user_id = userId
            if interface_detail == INTERFACE_FULL_UN_AUTHORIZATION_INFO:
                combined_data = cls.combine_unAuth_data(all_api_data)
                details = {"unauthorized": interface_detail, "unauthorized_time": datetime.now().isoformat()}
                logger.info("保存非授权数据到数据库")
            else:
                combined_data = cls.combine_Auth_data(all_api_data)
                details = {"authorized": interface_detail, "authorized_time": datetime.now().isoformat()}
                logger.info("保存授权数据到数据库")
            Auth_unAuth_info = {interface_detail: combined_data}

            await AppCompanyDao.save_or_update_company_data_information(query_db, companyCode, Auth_unAuth_info,
                                                                        details, userId)
            try:
                await query_db.commit()
            except SQLAlchemyError as e:
                await query_db.rollback()
                logger.exception("事务提交失败")
                raise ServiceException(message="事务提交失败", data=str(e))

            # 根据用户id获取他的authid
            try:
                now = datetime.now()
                appCompany = await AppCompanyDao.get_appCompany_by_code(query_db, companyCode)
                companyId = appCompany.id
                appUser = await AppCompanyDao.get_appUserCompany_by_userId(query_db, user_id, companyId)

                if appUser and not cls.is_time_expired_from_obj(appUser.authorized_time, now):
                    authid = 1
                else:
                    authid = 0
            except SQLAlchemyError as e:

                logger.exception(f"查询用户信息失败: {user_id}, 错误: {str(e)}")
                authid = 0

            return await cls._extract_final_result(query_db, companyCode, interface_detail, authid)

        except Exception as e:
            logger.exception(f"保存数据失败: {companyCode} - {str(e)}")
            await query_db.rollback()
            raise ServiceException(message=f"保存数据失败: {companyCode}", data=str(e))

    @classmethod
    async def _extract_final_result(cls, query_db, companyCode, interface_detail, authid):
        """提取最终结果返回"""
        try:
            existing_data = await AppCompanyDao.get_detail_by_code(query_db, companyCode)
        except SQLAlchemyError as e:
            logger.exception(f"查询公司详情失败: {companyCode}, 错误: {str(e)}")
            raise ServiceException(message="数据库查询失败", data=str(e))

        if existing_data is not None:

            try:
                info_dict = cls.safe_json_load(existing_data.info)
                report_data = cls.safe_json_load(existing_data.report)
            except Exception as e:
                logger.exception("解析 info 或 report 字段失败")
                raise ServiceException(message="数据解析失败", data=str(e))

            if interface_detail == INTERFACE_FULL_UN_AUTHORIZATION_INFO:
                jsonpath_expr = parse(f'$.{interface_detail}')
                jsonpath_expr_report = parse(f'$.reports')
                match = jsonpath_expr.find(info_dict)
                matchReport = jsonpath_expr_report.find(report_data)
                if match and matchReport:
                    mix_data = cls.match_unAuth_data(info_dict, report_data)
                    if authid == 0:
                        return match[0].value, 0
                    else:
                        return mix_data, 1
                elif match:
                    return match[0].value, 0
                else:
                    raise ServiceException(message=f"{interface_detail} 未在 info_dict 中找到")
            else:
                combine_datas = json.loads(existing_data.info)
                mix_data = cls.combine_unAuth_auth_data(combine_datas)
                return mix_data, 1
        else:
            raise ServiceException(message=f"companyCode {companyCode} 未找到数据")

    @classmethod
    async def _call_api_function(cls, interface, func, token, companyCode, companyName, orderNo, interface_detail,
                                 userId, taxNo):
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
            elif interface in TOKEN_COMPANY_TAXNO_INTERFACE:
                return func(companyCode, orderNo, userId, taxNo)
            else:
                logger.warning(f"接口 {interface} 未找到")
                raise ValueError(f"Unknown interface: {interface}")

    @classmethod
    async def _call_au_function(cls, interface, func, token, companyCode, companyName, orderNo, interface_detail,
                                userId, taxNo):
        """辅助函数，用于使用正确的参数调用 API 函数。"""

        if interface in TOKEN_COMPANY_NAME_INTERFACES:
            return func(token, companyCode, userId)
        elif interface in TOKEN_COMPANY_NAME_INTERFACES_WEIFENGQI:
            return func(companyName, companyCode, userId)
        else:
            logger.warning(f"接口 {interface} 未找到")
            raise ValueError(f"Unknown interface: {interface}")

    @classmethod
    async def _call_fetch_function(cls, fetch_function, token, companyCode, companyName, interface_detail, orderNo,
                                   userId, taxNo):
        """辅助函数，用于使用正确的参数调用 fetch_function 。"""
        # 调用 fetch_function 时传入所有必要的信息
        if interface_detail in TOKEN_COMPANY_NAME_INTERFACES:
            return fetch_function(token, companyCode, userId)
        elif interface_detail in TOKEN_COMPANY_NAME_INTERFACES_WEIFENGQI:
            return fetch_function(companyName, companyCode, userId)
        else:
            if interface_detail in TOKEN_COMPANY_NAME_AUTHORIZATION_INTERFACES:
                return fetch_function(companyCode, orderNo, userId)
            elif interface_detail in TOKEN_COMPANY_TAXNO_INTERFACE:
                return fetch_function(companyCode, orderNo, userId, taxNo)
            else:
                logger.warning(f"接口 {interface_detail} 未找到")
                raise ValueError(f"Unknown interface: {interface_detail}")

    @classmethod
    def combine_unAuth_data(cls, accreditation_data: dict) -> dict:
        """
        非授权数据
        """

        business_basic_info = accreditation_data.get(INTERFACE_COMPONENT, {}).get('basicInfo', {})  # 基本信息
        new_business_basic_info = accreditation_data.get(NEW_INTERFACE_COMPANY, {}).get('businessRegistrationInfo',
                                                                                        {})  # 基本信息
        is_listed_data = accreditation_data.get(NEW_INTERFACE_IS_LISTED, {})
        business_data = accreditation_data.get(INTERFACE_BUSINESS_DATA, {}).get('businessRegistrationInfo', {})
        # 天眼查工商信息
        certificate_list = accreditation_data.get(NEW_INTERFACE_ACCREDITATION, {}).get("certificateList", [])  # 天眼查证
        # 企业基本信息
        certificate_types = [cert.get('certificateType', '') for cert in certificate_list]
        # 合并两个证书类型列表
        combined_certificate_types = certificate_types
        business_basic_info['industryQualifications'] = combined_certificate_types  # 证书类型
        new_business_basic_info['industryQualifications'] = combined_certificate_types  # 新天眼查证书类型
        is_listed = is_listed_data.get("isListed", [])
        is_listed_value = ""
        if is_listed and len(is_listed) > 0:
            is_listed_value = is_listed[0].get("listingStatus", "")
        enterprise_tags = business_data.get('enterpriseTags', '')
        combined_status = f"{is_listed_value}, {enterprise_tags}"
        business_basic_info['listingStatus'] = combined_status  # 上市状态行业资质

        profileTagJson = accreditation_data.get(INTERFACE_KE_CHUANG_CODE, {}).get(
            'profileTagJson', '')

        UnuseData = ['存续', '曾用名', '并购', '重点实验室']

        enterprise_tags_set = cls._extract_tags(enterprise_tags, UnuseData)

        # 提取 profileTagJson
        profile_tags_set = set()
        if isinstance(profileTagJson, str):
            try:
                parsed_profileTagJson = json.loads(profileTagJson)
                if isinstance(parsed_profileTagJson, list):
                    for item in parsed_profileTagJson:
                        if isinstance(item, dict):
                            name = item.get('name', '').strip()
                            status = item.get('status', '').strip()
                            tag = f"{name}{status}" if name and status else name
                            if tag.strip() and tag.strip() not in UnuseData:
                                profile_tags_set.add(tag.strip())
            except json.JSONDecodeError:
                # 如果解析失败，将 profileTagJson 视为普通字符串处理
                profile_tags_set.update(
                    tag.strip() for tag in [profileTagJson]
                    if tag.strip() not in UnuseData and tag.strip()
                )
        else:
            profile_tags_set = set()

        # 合并所有标签
        combined_tags_set = enterprise_tags_set.union(profile_tags_set)

        # 更新 businessTags
        new_business_basic_info['businessTags'] = list(combined_tags_set) if combined_tags_set else []

        # 知识产权
        knowledge_info = accreditation_data.get(NEW_INTERFACE_INTELLECTUAL_PROPERTY, {}).get("intellectualProperty"
                                                                                             , {})
        # 经营风险
        manager_risk = accreditation_data.get(NEW_INTERFACE_MANAGE_RISK, {}).get("manageRisk"
                                                                                 , {})

        # 法律诉讼
        legal_case = accreditation_data.get(NEW_INTERFACE_LEGAL_CASE, {}).get("legalCaseInfo"
                                                                              , {})

        # 招投标
        bid_info = accreditation_data.get(NEW_INTERFACE_BID_INFO, {}).get("bidInformation"
                                                                          , {})

        # 11.企业征信以及个人征信情况以及法院等查询
        zx_info = accreditation_data.get(INTERFACE_ZHENGXIN_INFO, {}).get("zhegnxing", {})

        # 12. 征信查询情况
        # 立案信息
        tianyancha = legal_case.get("filingInformationList", [])
        newsTY = accreditation_data.get(INTERFACE_NEWS_OPINION, {}).get("newsSentiment", [])

        # 法院查询情况聚合
        court_inquiry = {
            "filingInformation": tianyancha,
            "judicialAnalysis": legal_case.get("judicialAnalysis", []),  # 司法相关
            "newsSentiment": newsTY,
        }

        # 被执行人
        zx_infor = legal_case.get("zhixingList", [])

        # 法律信息
        combined_information = {
            "courtSearchInfo": court_inquiry,
            "executionEnforcementInfo": zx_infor,
            "businessRegistrationInfo": business_data,
        }
        # 证书资质
        zszz = certificate_list

        # 历史沿革
        history_ty = (accreditation_data.get(NEW_INTERFACE_CHANGE_INFORMATION, {}).
                      get("historicalChangesMarketPosition", {}).get("changeInfoList", []))

        history_wfs = [
            {
                "changeTotal": accreditation_data.get(NEW_INTERFACE_CHANGE_INFORMATION, {}).
                get("historicalChangesMarketPosition", {}).get("changeTotal", {}),
                "changeInfoList": history_ty
            }
        ]
        historys = history_wfs

        # 股权融资
        equityFinancingInfo = accreditation_data.get(NEW_INTERFACE_EQUALITY_FINANCING, {}).get(
            'equityFinancingInfo', [])

        unAuthFinancing = {
            'businessBasicInfo': new_business_basic_info,  # 申请人基本情况 表格加概述
            'intellectualProperty': knowledge_info,  # 知识产权
            'manageRisk': manager_risk,  # 经营风险,
            'legalCase': legal_case,  # 法律诉讼
            'historicalChangesMarketPosition': historys,  # 企业历史沿革,变更信息
            'bidInfo': bid_info,  # 招投标信息
            'basicInfo': business_basic_info,  # 申请人基本情况 表格加概述
            'mainSubsidiaryInfo': manager_risk.get('mainSubsidiaryInfo', []),  # 主要子公司信息(表格)
            "equityFinancingInfo": equityFinancingInfo,  # 股权融资信息
            'creditReporting': zx_info,  # 征信
            'creditCheckInfo': combined_information,  # 法律信息
            'enterpriseInnovationScore': accreditation_data.get(INTERFACE_KE_CHUANG_CODE, {}).get(
                'enterpriseInnovationScore', 0),  # 企业创新能力评分
            'highTechCertifications': zszz  # 资质证书
        }

        return unAuthFinancing

    @classmethod
    def match_unAuth_data(cls, accreditation_data: dict, reportData: Optional[Dict] = None) -> dict:
        """
        jsonpath组合 非授权数据
        """
        ty_business_basic_info = accreditation_data.get('businessBasicInfo', {})  # 工商报告基本信息
        business_basic_info = accreditation_data.get('basicInfo', {})  # 基本信息
        historicalChangesMarketPosition = (
            accreditation_data.get('historicalChangesMarketPosition', []))
        mainSubsidiaryInfo = accreditation_data.get('mainSubsidiaryInfo', [])
        equityFinancingInfo = accreditation_data.get('equityFinancingInfo', [])
        creditReporting = accreditation_data.get('creditReporting', {})
        creditCheckInfo = accreditation_data.get('creditCheckInfo', {})
        enterpriseInnovationScore = accreditation_data.get('enterpriseInnovationScore', 0)
        highTechCertifications = accreditation_data.get('highTechCertifications', [])
        manager_risk = accreditation_data.get('manageRisk', {})
        legal_case = accreditation_data.get('legalCase', {})
        bid_info = accreditation_data.get('bidInfo', {})
        knowledge_info = accreditation_data.get('intellectualProperty', {})

        def extract_and_check_reportData(expr, key):
            match = expr.find(reportData)
            if match:
                return match[0].value
            else:
                logger.warning(f"字段 {key} 未找到")
                return None

        unAuthFinancing = {
            'businessBasicInfo': ty_business_basic_info,  # 工商报告基本信息
            'intellectualProperty': knowledge_info,  # 知识产权
            'manageRisk': manager_risk,  # 经营风险,
            'legalCase': legal_case,  # 法律诉讼
            'historicalChangesMarketPosition': historicalChangesMarketPosition,  # 企业历史沿革,变更信息
            'bidInfo': bid_info,  # 招投标信息
            'basicInfo': business_basic_info,  # 申请人基本情况 表格加概述
            'mainSubsidiaryInfo': mainSubsidiaryInfo,  # 主要子公司信息(表格)
            'equityFinancingInfo': equityFinancingInfo,  # 股权融资信息
            'creditReporting': creditReporting,  # 征信
            'creditCheckInfo': creditCheckInfo,  # 法律信息
            'enterpriseInnovationScore': enterpriseInnovationScore,  # 企业创新能力评分
            'highTechCertifications': highTechCertifications  # 资质证书
        }

        if reportData is not None:
            # 报告
            jsonpath_expr_panoramicReport = parse('$.reports.panoramicReport')  # 企业全景报告
            jsonpath_expr_taxRiskProfessionalReport = parse('$.reports.taxRiskProfessionalReport')  # 税务风险报告-税优版
            jsonpath_expr_tinvestAnalysisReport = parse('$.reports.tinvestAnalysisReport')  # 投资尽调pdf-doc
            jsonpath_expr_jindiaoCompanyAnalysisReport = parse('$.reports.jindiaoCompanyAnalysisReport')  # 企业尽调pdf-doc
            jsonpath_expr_jindiaoSupplierAnalysisReport = parse(
                '$.reports.jindiaoSupplierAnalysisReport')  # 供应商尽调pdf-doc
            jsonpath_expr_financeReportAnalysisReport = parse('$.reports.financeReportAnalysisReport')  # 获取融资服务报告
            jsonpath_expr_fiscalSubsidiesAnalysisReport = parse('$.reports.fiscalSubsidiesAnalysisReport')  # 财政补贴文档报告
            jsonpath_expr_businessStrategyAnalysisReport = parse('$.reports.businessStrategyAnalysisReport')  # 经营参谋报告
            #
            panoramicReport = extract_and_check_reportData(jsonpath_expr_panoramicReport, 'panoramicReport')  # 企业全景报告
            taxRiskProfessionalReport = extract_and_check_reportData(jsonpath_expr_taxRiskProfessionalReport,
                                                                     'taxRiskProfessionalReport')  # 税务风险报告-税优版
            tinvestAnalysisReport = extract_and_check_reportData(jsonpath_expr_tinvestAnalysisReport,
                                                                 'tinvestAnalysisReport')  # 投资尽调pdf-doc
            jindiaoCompanyAnalysisReport = extract_and_check_reportData(jsonpath_expr_jindiaoCompanyAnalysisReport,
                                                                        'jindiaoCompanyAnalysisReport')  # 企业尽调pdf-doc
            jindiaoSupplierAnalysisReport = extract_and_check_reportData(jsonpath_expr_jindiaoSupplierAnalysisReport,
                                                                         'jindiaoSupplierAnalysisReport')  # 供应商尽调pdf
            financeReportAnalysisReport = extract_and_check_reportData(jsonpath_expr_financeReportAnalysisReport,
                                                                       'financeReportAnalysisReport')  # 获取融资服务报告
            fiscalSubsidiesAnalysisReport = extract_and_check_reportData(jsonpath_expr_fiscalSubsidiesAnalysisReport,
                                                                         'fiscalSubsidiesAnalysisReport')  # 财政补贴文档报告
            businessStrategyAnalysisReport = extract_and_check_reportData(jsonpath_expr_businessStrategyAnalysisReport,
                                                                          'businessStrategyAnalysisReport')  # 经营参谋报告

            unAuthFinancing["reports"] = {
                'panoramicReport': panoramicReport,
                'taxRiskProfessionalReport': taxRiskProfessionalReport,
                'tinvestAnalysisReport': tinvestAnalysisReport,
                'jindiaoCompanyAnalysisReport': jindiaoCompanyAnalysisReport,
                'jindiaoSupplierAnalysisReport': jindiaoSupplierAnalysisReport,
                'financeReportAnalysisReport': financeReportAnalysisReport,
                'fiscalSubsidiesAnalysisReport': fiscalSubsidiesAnalysisReport,
                'businessStrategyAnalysisReport': businessStrategyAnalysisReport
            }
        return unAuthFinancing

    @classmethod
    def combine_Auth_data(cls, accreditation_data: dict) -> dict:
        """
        组合所有授权数据
        """
        jiazhi_pingu = accreditation_data.get(INTERFACE_VALUE_ASSESSMENT, {}).get("valueAssessment", {})  # 投资尽调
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
        taxRevenueInvoices = get_or_default(ratting_other_information, "invoiceHistoryLast12Months", [{}])
        taxRevenueInvoice = get_or_default(taxRevenueInvoices, 0, {})

        # 获取开始时间
        starts = get_or_default(financialManager, "taxCompanyBasicInfo", [{}])
        start1 = get_or_default(starts, 0, {})
        start = get_or_default(start1, "startOperationDate", "")

        # 将开始时间转换为日期对象
        if start:
            start_date = datetime.strptime(start, "%Y-%m-%d")
        else:
            start_date = None

        # 获取银税交互记录
        silverTaxInteractionVOPageResult = get_or_default(financialManager, "silverTaxInteractionVOPageResult", [])
        # 总授信额度
        totalLoanAmount = get_or_default(financialManager, "totalLoanAmount", 0)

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

        # # 财务指标分析
        financialAnalysis = get_or_default(jiazhi_pingu, "financialAnalysis", {})  # 财务指标分析
        fsds = get_or_default(financialManager, "taxCompanyBasicInfo", [])  # 财务负责人
        fs = [fincal.get("financeManagerName", "") for fincal in fsds]
        taxRevenuePaymentsr = get_or_default(ratting_other_information, "taxPaymentHistoryLast12Months", [{}])
        taxRevenuePayments = get_or_default(taxRevenuePaymentsr, 0, {})

        #  taxRevenueInvoice  票

        taxInformation = get_or_default(ratting_other_information, "taxInformation", [{}])
        taxInformations = get_or_default(taxInformation, 0, {})
        taxPaymentAnalyseDtos = get_or_default(ratting_other_information, "taxPaymentAnalyseDto", [{}])
        taxPaymentAnalyseDto = get_or_default(taxPaymentAnalyseDtos, 0, {})
        taxPunishments = get_or_default(ratting_other_information, "taxPunishment", [{}])
        taxPunishment = get_or_default(taxPunishments, 0, {})
        piaoLists = get_or_default(ratting_other_information, "piaoList", [{}])
        piaoList = get_or_default(piaoLists, 0, {})
        zengzhang = ratting_other_information.get("zengzhang", {})
        zhanbi = ratting_other_information.get("zhanbi", {})
        redBi = ratting_other_information.get("redBi", {})
        threeTable_str = ratting_other_information.get("lastThreeYearsTaxTable", {}).get("las3yPerTaxPaidEmList", '')

        if threeTable_str:
            try:
                threeTable = json.loads(threeTable_str)
            except json.JSONDecodeError:
                logger.error(f"解析 threeTable JSON 字符串失败: {threeTable_str}")
                threeTable = {}
        else:
            threeTable = {}

            # 处理 threeTable 数据
        processed_threeTable = defaultdict(lambda: defaultdict(float))
        yearly_totals = defaultdict(float)

        # 定义要处理的年份范围
        for key, value in threeTable.items():
            if value is None:
                value = 0  # 将 null 转换为 0 或其他默认值

            year = key[:4]
            month = key[4:]
            processed_threeTable[year][month] = value
            yearly_totals[year] += value

        # 将 yearly_totals 转换为字典
        yearly_totals_dict = {year: total for year, total in yearly_totals.items()}

        # 票据三年

        fp3ytdListOfMthInicedSales = piaoList.get('fp3ytdListOfMthInicedSales', '')

        if fp3ytdListOfMthInicedSales:
            try:
                piaoTable = json.loads(fp3ytdListOfMthInicedSales)
            except json.JSONDecodeError:
                logger.error(f"解析 threeTable JSON 字符串失败: {fp3ytdListOfMthInicedSales}")
                piaoTable = {}
        else:
            piaoTable = {}

        piao_threeTable = defaultdict(lambda: defaultdict(float))
        yearly_piao_totals = defaultdict(float)
        for key, value in piaoTable.items():
            if value is None:
                value = 0  # 将 null 转换为 0 或其他默认值

            year = key[:4]
            month = key[4:]
            piao_threeTable[year][month] = value
            yearly_piao_totals[year] += value

        piao_totals_dict = {year: total for year, total in yearly_piao_totals.items()}

        taxCompanyBasicInfo = financialManager.get('taxCompanyBasicInfo', [])
        if taxCompanyBasicInfo:
            taxpayerType = taxCompanyBasicInfo[0].get('taxpayerType', '')  # 纳税人类型
        else:
            taxpayerType = ''  # 提供默认值

        tax_Information = {
            "taxRating": taxRating,  # 税级
            "taxpayerType": taxpayerType,  # 纳税人类型
            "cntOfPrev12mthsTaxarrearcase": taxInformations.get('cntOfPrev12mthsTaxarrearcase', 0),  # 近12月欠税记录次数
            "curTaxTaAmtYdr": taxInformations.get('curTaxTaAmtYdr', 0),  # 当前欠税金额
            "las6mAllTaxLateFeeAmt": taxInformations.get('las6mAllTaxLateFeeAmt', 0),  # 近6个月滞纳金金额
            "las12mAllTaxLateFeeAmt": taxInformations.get('las12mAllTaxLateFeeAmt', 0),  # 近12月滞纳金金额
            "las12mLateFeeTimes": taxInformations.get('las12mLateFeeTimes', 0),  # 近12月滞纳金次数
            "las12mVatTaxSalInc": taxPaymentAnalyseDto.get('las12mVatTaxSalInc', 0),  # 近12月增值税销售额
            "las15mVatTaxSalInc": taxPaymentAnalyseDto.get('las15mVatTaxSalInc', 0),  # 近15月增值税销售额
            "last12mTaxCit": taxInformations.get('last12mTaxCit', 0),  # 近12月纳税总额(元)
            "las24mthsTaxPaid": taxInformations.get('las24mthsTaxPaid', 0),  # 近24月纳税总额(元)
            "las12mTaxInc": taxRevenuePayments.get('las12mTaxInc', 0),  # 近12月增税应纳额(元)
            "taxPrev12mthsMthsZerodec": taxPunishment.get('taxPrev12mthsMthsZerodec', 0),
            # 近12月0申报月数(月)
            "taxPre12mthsMaxMthsinseriesZerodec": taxInformations.get('taxPre12mthsMaxMthsinseriesZerodec', 0),
            # 近12月最长连续0纳税申报月数
        }

        # 滞纳金情况
        lateFeeInformation = {
            "las3mLateFeeTimes": taxInformations.get('las3mTaxLateFeeAmt', 0),  # 近3个月滞纳金次数
            "las6mLateFeeTimes": taxInformations.get('las6mTaxLateFeeAmt', 0),  # 近6个月滞纳金次数
            "las12mLateFeeTimes": taxInformations.get('las12mTaxLateFeeAmt', 0),  # 近12月滞纳金次数
            "las24mAllTaxLateFeeTimes": taxInformations.get('las24mAllTaxLateFeeTimes', 0),  # 近24月滞纳金次数
        }

        # 税务处罚
        chufa = {
            "las3mTaxVioLawReguTimes": taxPunishment.get('las3mTaxVioLawReguTimes', 0),
            "las6mTaxVioLawReguTimes": taxPunishment.get('las6mTaxVioLawReguTimes', 0),
            "las12mTaxVioLawReguTimes": taxPunishment.get('las12mTaxVioLawReguTimes', 0),
            "las24mTaxVioLawReguTimes": taxPunishment.get('las24mTaxVioLawReguTimes', 0),
        }

        fpMaxBilldtCu_str = taxRevenueInvoice.get('fpMaxBilldtCu', '')
        if fpMaxBilldtCu_str:
            try:
                fpMaxBilldtCu = datetime.strptime(fpMaxBilldtCu_str, "%Y-%m-%d %H:%M:%S")
                current_date = datetime.now()
                date_diff = (current_date - fpMaxBilldtCu).days
                recent_45_days_invoicing = date_diff <= 45
            except ValueError:
                logger.error(f"解析 fpMaxBilldtCu 日期失败: {fpMaxBilldtCu_str}")
                recent_45_days_invoicing = False
        else:
            recent_45_days_invoicing = False
        piaoInfo = {
            "fpMaxBilldtCu": recent_45_days_invoicing,  # 近45天是否开票
            "las3mTaxSalIncMomRate": zengzhang.get('las3mTaxSalIncMomRate', 0),  #  近3个月开票环比增长率
            "las6mTaxSalIncMomRate": zengzhang.get('las6mTaxSalIncMomRate', 0),  #  近6个月开票环比增长率
            "las12mTaxSalIncMomRate": zengzhang.get('las12mTaxSalIncMomRate', 0),  #  近12个月开票环比增长率
            "las3mthsCusQty": taxRevenueInvoice.get('las3mthsCusQty', 0),  # 近3个月下游客户统计
            "las12mCusQtyList": taxRevenueInvoice.get('las12mCusQtyList', 0),  # 近12月下游客户数量
            "las12mVoidInvFolioRate": zhanbi.get('las12mVoidInvFolioRate', 0),  # 近12月作废发票占比
            "fpPrev12mthsMaxMthsinseriesWoFp": taxRevenueInvoice.get('fpPrev12mthsMaxMthsinseriesWoFp', 0),
            # 近12月最长连续无发票纳税申报月数
            "fpPrev12mthsMthsWoFp": taxRevenueInvoice.get('fpPrev12mthsMthsWoFp', 0),  #  近12个月断票月数
            "fpPrev12mthsMaxconDayNoinvoice": piaoList.get('fpPrev12mthsMaxconDayNoinvoice', 0),  # 近12个月最大连续未开票间隔天数（销项）
            "fpCurmthTotAmt": piaoList.get('fpCurmthTotAmt', 0),  #  近一个月开票总金额
            "fpPrev6mthsTotAmt": piaoList.get('fpPrev6mthsTotAmt', 0),  #  近6个月开票总金额
            "fpPrev12mthsTotAmt": piaoList.get('fpPrev12mthsTotAmt', 0),  #  近12个月开票总金额
            "fpPrev24mthsTotAmt": piaoList.get('fpPrev24mthsTotAmt', 0),  #  近24个月开票总金额
            "fpPrev12mthsTotFpqty": taxRevenueInvoice.get('fpPrev12mthsTotFpqty', 0),  #  近12个月下游开票张数
            "las12mValInvAmtMomIncrRateMmv": taxRevenueInvoice.get('las12mValInvAmtMomIncrRateMmv', 0),  # 近12月月均开票金额增长率
            "las12mInRedInkInvAmtRate": redBi.get('las12mInRedInkInvAmtRate', 0),  # 近12个月红冲金额占比
        }

        taxInfos = {
            "taxInformation": tax_Information,
            "lateFeeInformation": lateFeeInformation,
            "taxPenaltyInformation": chufa,
            "recentThreeYearsTaxInfo":
                {
                    "monthlyData": processed_threeTable,
                    "yearlyTotals": yearly_totals_dict
                }
        }

        invoiceInfo = {
            "invoiceInformation": piaoInfo,
            "recentThreeYearsInvoiceInfo":
                {
                    "monthlyData": piao_threeTable,
                    "yearlyTotals": piao_totals_dict
                }
        }

        silverTaxInteraction = {
            "silverTaxInteractionResult": silverTaxInteractionVOPageResult,
            "totalLoanAmount": totalLoanAmount
        }
        authFinancing = {
            'businessAnalysis': qijingying_analysis,  # 主营产品及主导产品经营情况分析
            'topTenSuppliersInfo': topTenSuppliersInfo,  # 上游前十大供应商及客户信息
            'bottomTenCustomersInfo': bottomTenCustomersInfo,  # 下游前十大销售商及客户信息
            'operatingCashFlow': cashFlow_6_info,  # 经营现金流公司银行近半年
            'financialAnalysis': financialAnalysis,  # 财务指数分析
            'rattingOtherInformation': ratting_other_information,  # 其他信息
            'financeManager': fs,  # 财务负责人
            'taxInfo': taxInfos,
            'invoiceInfo': invoiceInfo,
            'silverTaxInteraction': silverTaxInteraction,
        }

        return authFinancing

    @classmethod
    def combine_unAuth_auth_data(cls, combine_datas, reportData=None):
        """
        授权非授权数据数据库返回聚合融资报告
        """
        # 解析 JSONPath 表达式
        # 获取授权数据

        jsonpath_expr_value_businessAnalysis = parse('$.FullAuthorizationInfo.businessAnalysis')  # 主营业务与主导产品总结分析
        jsonpath_expr_value_topTenSuppliersInfo = parse('$.FullAuthorizationInfo.topTenSuppliersInfo')  # 上游前十大供应商及客户信息
        jsonpath_expr_value_bottomTenCustomersInfo = parse(
            '$.FullAuthorizationInfo.bottomTenCustomersInfo')  # 下游前十大销售商及客户信息

        jsonpath_expr_operatingCashFlow = parse('$.FullAuthorizationInfo.operatingCashFlow')  # 经营现金流公司银行近半年
        jsonpath_expr_value_financialAnalysis = parse('$.FullAuthorizationInfo.financialAnalysis')  # 财务指数分析

        jsonpath_expr_value_ratting_other_information = parse(
            '$.FullAuthorizationInfo.rattingOtherInformation')  # 获取基本信息中授权信息
        jsonpath_expr_value_financeManager = parse(
            '$.FullAuthorizationInfo.financeManager')  # 财务负责人

        jsonpath_expr_value_taxInfo = parse(
            '$.FullAuthorizationInfo.taxInfo')  # 税收信息

        jsonpath_expr_value_invoiceInfo = parse(
            '$.FullAuthorizationInfo.invoiceInfo')  # 发票信息

        jsonpath_expr_value_silverTaxInteraction = parse(
            '$.FullAuthorizationInfo.silverTaxInteraction')  # 银税互动

        # 获取非授权数据
        jsonpath_expr_basic_info = parse('$.FullUnAuthorizationInfo.basicInfo')  # 申请人基本情况
        jsonpath_expr_business_basic_info = parse('$.FullUnAuthorizationInfo.businessBasicInfo')  # 工商报告基本信息
        jsonpath_expr_intellectualProperty = parse('$.FullUnAuthorizationInfo.intellectualProperty')  # 知识产权
        jsonpath_expr_manageRisk = parse('$.FullUnAuthorizationInfo.manageRisk')  # 经营风险
        jsonpath_expr_legalCase = parse('$.FullUnAuthorizationInfo.legalCase')  # 法律诉讼
        jsonpath_expr_bidInfo = parse('$.FullUnAuthorizationInfo.bidInfo')  # 招投标信息
        jsonpath_expr_mainSub = parse('$.FullUnAuthorizationInfo.mainSubsidiaryInfo')  # 主要子公司信息
        jsonpath_expr_equity = parse('$.FullUnAuthorizationInfo.equityFinancingInfo')  # 企业融资信息
        jsonpath_expr_historical = parse('$.FullUnAuthorizationInfo.historicalChangesMarketPosition')  # 企业历史沿革
        jsonpath_expr_creditReport = parse('$.FullUnAuthorizationInfo.creditReporting')  # 银行征信
        jsonpath_expr_creditCheck = parse('$.FullUnAuthorizationInfo.creditCheckInfo')  # 企业法律信用检查
        jsonpath_expr_enterprise = parse('$.FullUnAuthorizationInfo.enterpriseInnovationScore')  # 企业技术分数
        jsonpath_expr_highTech = parse('$.FullUnAuthorizationInfo.highTechCertifications')  # 高端技术认证

        # 提取数据并检查是否存在
        def extract_and_check(expr, key):
            match = expr.find(combine_datas)
            if match:
                return match[0].value
            else:
                logger.warning(f"字段 {key} 未找到")
                return {}

        def extract_and_check_reportData(expr, key):
            match = expr.find(reportData)
            if match:
                return match[0].value
            else:
                logger.warning(f"字段 {key} 未找到")
                return ""

        # 提取授权数据

        businessAnalysis = extract_and_check(jsonpath_expr_value_businessAnalysis,
                                             'businessAnalysis')  # 主营业务与主导产品总结分析
        topTenSuppliersInfo = extract_and_check(jsonpath_expr_value_topTenSuppliersInfo,
                                                'topTenSuppliersInfo')  # 十大供应商
        bottomTenCustomersInfo = extract_and_check(jsonpath_expr_value_bottomTenCustomersInfo,
                                                   'bottomTenCustomersInfo')  # 十大客户
        operatingCashFlow = extract_and_check(jsonpath_expr_operatingCashFlow,
                                              'operatingCashFlow')  # 经营现金流公司银行近半年

        financialAnalysis = extract_and_check(jsonpath_expr_value_financialAnalysis,
                                              'financialAnalysis')  # 财务指标分析

        ratting_other_information = extract_and_check(jsonpath_expr_value_ratting_other_information,
                                                      'rattingOtherInformation')  # 组成企业基本信息关键参数
        financeManager = extract_and_check(
            jsonpath_expr_value_financeManager, 'financeManager')  # 财务负责人

        taxInfo = extract_and_check(
            jsonpath_expr_value_taxInfo, 'taxInfo')  # 税收信息

        invoiceInfo = extract_and_check(
            jsonpath_expr_value_invoiceInfo, 'invoiceInfo')  # 发票信息

        silverTaxInteraction = extract_and_check(
            jsonpath_expr_value_silverTaxInteraction, 'silverTaxInteraction')  # 银税互动

        # 提取非授权数据
        basic_info = extract_and_check(jsonpath_expr_basic_info, 'basicInfo')
        historical = extract_and_check(jsonpath_expr_historical, 'historicalChangesMarketPosition')
        mainSub = extract_and_check(jsonpath_expr_mainSub, 'mainSubsidiaryInfo')
        equity = extract_and_check(jsonpath_expr_equity, 'equityFinancingInfo')
        creditReport = extract_and_check(jsonpath_expr_creditReport, 'creditReporting')
        creditCheck = extract_and_check(jsonpath_expr_creditCheck, 'creditCheckInfo')
        enterprise = extract_and_check(jsonpath_expr_enterprise, 'enterpriseInnovationScore')
        highTech = extract_and_check(jsonpath_expr_highTech, 'highTechCertifications')

        business_basic_info = extract_and_check(jsonpath_expr_business_basic_info, 'businessBasicInfo')  # 工商报告基本信息
        intellectualProperty = extract_and_check(jsonpath_expr_intellectualProperty, 'intellectualProperty')  # 知识产权
        manageRisk = extract_and_check(jsonpath_expr_manageRisk, 'manageRisk')  # 经营风险
        legalCase = extract_and_check(jsonpath_expr_legalCase, 'legalCase')  # 法律诉讼
        bid_info = extract_and_check(jsonpath_expr_bidInfo, 'bidInfo')  # 招投标信息

        if basic_info:
            safe_ratting = ratting_other_information or {}
            basic_info['financialManager'] = financeManager
            basic_info['yearsOfTaxation'] = get_or_default(safe_ratting, 'vatMaxContNrp', '')  # 纳税年限
            one = get_or_default(safe_ratting, 'revenueLastOneYears', 0)  # 近一年纳税收入
            tow = get_or_default(safe_ratting, 'revenueLastTwoYears', 0)  # 近两年纳税收入
            basic_info["revenueLastTwoYears"] = {
                one: one,
                tow: tow
            }
            basic_info["TaxPayable"] = get_or_default(safe_ratting, 'taxPrevyrTaxPayable', 0)  # 纳税收入

        reportFinaning = {
            'businessBasicInfo': business_basic_info,  # 工商报告基本信息
            'intellectualProperty': intellectualProperty,  # 知识产权
            'manageRisk': manageRisk,  # 经营风险,
            'legalCase': legalCase,  # 法律诉讼
            'historicalChangesMarketPosition': historical,  # 企业历史沿革
            'bidInfo': bid_info,  # 招投标信息
            'basicInfo': basic_info,  # 企业基本信息
            'taxInfo': taxInfo,  # 税收信息
            'invoiceInfo': invoiceInfo,  # 发票信息
            'silverTaxInteraction': silverTaxInteraction,  # 银税互动
            'businessAnalysis': businessAnalysis,  # 企业经营主营业务及主导产品分析
            'mainSubsidiaryInfo': mainSub,  # 主要子公司信息
            'equityFinancingInfo': equity,  # 股权融资情况
            'topTenSuppliersInfo': topTenSuppliersInfo,  # 十大供应商信息
            'bottomTenCustomersInfo': bottomTenCustomersInfo,  # 十大客户信息
            'operatingCashFlow': operatingCashFlow,  # 经营现金流公司银行近半年
            "companyPersonCredictInfo": creditReport,  # 征信
            'creditCheckInfo': creditCheck,  # 法律信息
            'enterpriseInnovationScore': enterprise,  # 科创代码分
            'highTechCertifications': highTech,  # 高新证书
            'financialAnalysis': financialAnalysis,  # 财务指标分析
        }

        if reportData is not None:
            # 报告
            jsonpath_expr_panoramicReport = parse('$.reports.panoramicReport')  # 企业全景报告
            jsonpath_expr_taxRiskProfessionalReport = parse('$.reports.taxRiskProfessionalReport')  # 税务风险报告-税优版
            jsonpath_expr_tinvestAnalysisReport = parse('$.reports.tinvestAnalysisReport')  # 投资尽调pdf-doc
            jsonpath_expr_jindiaoCompanyAnalysisReport = parse('$.reports.jindiaoCompanyAnalysisReport')  # 企业尽调pdf-doc
            jsonpath_expr_jindiaoSupplierAnalysisReport = parse(
                '$.reports.jindiaoSupplierAnalysisReport')  # 供应商尽调pdf-doc
            jsonpath_expr_financeReportAnalysisReport = parse('$.reports.financeReportAnalysisReport')  # 获取融资服务报告
            jsonpath_expr_fiscalSubsidiesAnalysisReport = parse('$.reports.fiscalSubsidiesAnalysisReport')  # 财政补贴文档报告
            jsonpath_expr_businessStrategyAnalysisReport = parse('$.reports.businessStrategyAnalysisReport')  # 经营参谋报告
            #
            panoramicReport = extract_and_check_reportData(jsonpath_expr_panoramicReport, 'panoramicReport')  # 企业全景报告
            taxRiskProfessionalReport = extract_and_check_reportData(jsonpath_expr_taxRiskProfessionalReport,
                                                                     'taxRiskProfessionalReport')  # 税务风险报告-税优版
            tinvestAnalysisReport = extract_and_check_reportData(jsonpath_expr_tinvestAnalysisReport,
                                                                 'tinvestAnalysisReport')  # 投资尽调pdf-doc
            jindiaoCompanyAnalysisReport = extract_and_check_reportData(jsonpath_expr_jindiaoCompanyAnalysisReport,
                                                                        'jindiaoCompanyAnalysisReport')  # 企业尽调pdf-doc
            jindiaoSupplierAnalysisReport = extract_and_check_reportData(jsonpath_expr_jindiaoSupplierAnalysisReport,
                                                                         'jindiaoSupplierAnalysisReport')  # 供应商尽调pdf
            financeReportAnalysisReport = extract_and_check_reportData(jsonpath_expr_financeReportAnalysisReport,
                                                                       'financeReportAnalysisReport')  # 获取融资服务报告
            fiscalSubsidiesAnalysisReport = extract_and_check_reportData(jsonpath_expr_fiscalSubsidiesAnalysisReport,
                                                                         'fiscalSubsidiesAnalysisReport')  # 财政补贴文档报告
            businessStrategyAnalysisReport = extract_and_check_reportData(jsonpath_expr_businessStrategyAnalysisReport,
                                                                          'businessStrategyAnalysisReport')  # 经营参谋报告

            reportFinaning["reports"] = {
                'panoramicReport': panoramicReport,
                'taxRiskProfessionalReport': taxRiskProfessionalReport,
                'tinvestAnalysisReport': tinvestAnalysisReport,
                'jindiaoCompanyAnalysisReport': jindiaoCompanyAnalysisReport,
                'jindiaoSupplierAnalysisReport': jindiaoSupplierAnalysisReport,
                'financeReportAnalysisReport': financeReportAnalysisReport,
                'fiscalSubsidiesAnalysisReport': fiscalSubsidiesAnalysisReport,
                'businessStrategyAnalysisReport': businessStrategyAnalysisReport
            }
        return reportFinaning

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
        panoramicReport = (accreditation_data.get(INTERFACE_Panoramic_Report, {})
                           .get("panoramicReport", ''))  # 企业全景报告
        taxRiskProfessionalReport = (accreditation_data.get(INTERFACE_Tax_Risk_Professional_Report, {})
                                     .get("taxRiskProfessionalReport", ''))  # 税务风险报告-税优版
        tinvestAnalysisReport = (accreditation_data.get(INTERFACE_Tinvest_Analysis_Report, {})
                                 .get("tinvestAnalysisReport", ''))  # 投资尽调pdf-doc
        jindiaoCompanyAnalysisReport = (accreditation_data.get(INTERFACE_Jindiao_Company_Analysis_Report, {})
                                        .get("jindiaoCompanyAnalysisReport", ''))  # 企业尽调pdf-doc
        jindiaoSupplierAnalysisReport = (accreditation_data.get(INTERFACE_Jindiao_Supplier_Analysis_Report, {})
                                         .get("jindiaoSupplierAnalysisReport", ''))  # 供应商尽调pdf-doc
        financeReportAnalysisReport = (accreditation_data.get(INTERFACE_Finance_Report_Analysis_Report, {})
                                       .get("financeReportAnalysisReport", ''))  # 获取融资服务报告
        fiscalSubsidiesAnalysisReport = (accreditation_data.get(INTERFACE_Fiscal_Subsidies_Analysis_Report, {})
                                         .get("fiscalSubsidiesAnalysisReport", ''))  # 财政补贴文档报告
        businessStrategyAnalysisReport = (accreditation_data.get(INTERFACE_Business_Strategy_Analysis_Report, {})
                                          .get("businessStrategyAnalysisReport", ''))  # 经营参谋报告

        reportData = {
            "reports": {
                'panoramicReport': panoramicReport,  # 企业全景报告
                'taxRiskProfessionalReport': taxRiskProfessionalReport,  # 税务风险报告-税优版
                'tinvestAnalysisReport': tinvestAnalysisReport,  # 投资尽调pdf-doc
                'jindiaoCompanyAnalysisReport': jindiaoCompanyAnalysisReport,  # 企业尽调pdf-doc
                'jindiaoSupplierAnalysisReport': jindiaoSupplierAnalysisReport,  # 供应商尽调pdf-doc
                'financeReportAnalysisReport': financeReportAnalysisReport,  # 获取融资服务报告
                'fiscalSubsidiesAnalysisReport': fiscalSubsidiesAnalysisReport,  # 财政补贴文档报告
                'businessStrategyAnalysisReport': businessStrategyAnalysisReport  # 经营参谋报告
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

    @staticmethod
    def _extract_tags(tags_str: str, UnuseData: list) -> set:
        """
        从分号分隔的字符串中提取标签，并过滤掉不需要的标签
        """
        if not tags_str:
            return set()
        return {
            tag.strip() for tag in tags_str.split(';')
            if tag.strip() and tag.strip() not in UnuseData
        }

    @classmethod
    async def get_report_by_OrderNo_split_reportType(cls, query_db: AsyncSession,
                                                     companyCode: str,
                                                     userId: str,
                                                     companyId: Optional[str] = None,
                                                     orderNo: Optional[str] = None,
                                                     reportType: Optional[str] = None):
        try:
            # Step 1 : 根据公司编号获取公司信息
            if companyId is None:
                appCompany = await AppCompanyDao.get_appCompany_by_code(query_db, companyCode)
                AssertUtil.true_service(appCompany, f"未找到公司信息: {companyCode}")
                companyId = appCompany.id

            # Step 2: 获取订单号与报告类型
            orderNo, reportType = await cls._get_order_and_report(query_db, orderNo, reportType, companyId)

            # Step 3: 验证参数并获取接口函数
            interface_name_func_list = await cls._validate_report_params(reportType)

            # Step 4: 确保用户与企业已绑定
            user_company = await cls._ensure_user_company_binding(query_db, userId, companyId)
            now = datetime.now()

            if user_company.authorized_time and not cls.is_time_expired_from_obj(user_company.authorized_time, now):
                authId = 1
            else:
                authId = 0

            # Step 5: 查询是否存在已有数据
            try:
                existing_data = await AppCompanyDao.get_company_data_information(
                    db=query_db,
                    companyCode=companyCode,
                    userId=userId,
                    interface_detail=INTERFACE_FULL_AUTHORIZATION_INFO
                )
            except SQLAlchemyError as e:
                logger.exception(f"查询公司数据信息失败: {companyCode}, 错误: {str(e)}")
                raise ServiceException(message="数据库查询失败", data=str(e))

            # Step 6: 尝试从现有数据中获取报告
            result = await cls._try_get_existing_report(query_db, existing_data, authId, companyCode, reportType)
            if result:
                return result, 1

            if authId == 0:
                return None, 0

            # Step 7: 如果没有有效报告，则调用 API 拉取数据
            authOrderNo, tax_No = await cls._fetch_order_no(query_db, companyId)
            if authOrderNo:
                orderNo = authOrderNo
            else:
                return None, 0

            all_api_data = OrderedDict()
            logger.info(f"开始获取报告: {reportType}" + '调用接口拉数据')
            for interface_name, func in interface_name_func_list:
                api_data = await cls._call_api_and_validate(interface_name, func, reportType, companyCode, orderNo,
                                                            userId)
                all_api_data[interface_name] = api_data

            combined_data = cls.combine_Report_data(all_api_data)

            # Step 8: 下载 PDF 并上传 OSS
            report_urls = await cls._download_and_upload_reports(combined_data, userId)
            combined_data['reports'] = report_urls

            # Step 9: 更新数据库中的报告字段
            try:
                await AppCompanyDao.update_company_detail_report(query_db, companyId, companyCode, combined_data,
                                                                 userId)
            except SQLAlchemyError as e:
                logger.exception(f"更新公司报告数据失败: {companyCode}, 错误: {str(e)}")
                raise ServiceException(message="数据库更新失败", data=str(e))

            try:
                await query_db.commit()
            except SQLAlchemyError as e:
                await query_db.rollback()
                logger.exception("事务提交失败")
                raise ServiceException(message="事务提交失败", data=str(e))

            # Step 10: 返回最终结果
            if reportType != '0':
                return await cls.get_single_report_by_type(query_db, companyCode, userId, reportType), 1
            else:
                return None, 1

        except httpx.HTTPError as e:
            await query_db.rollback()
            logger.error(f"HTTP 请求失败: {str(e)}", exc_info=True)
            raise ServiceException(message="远程服务请求失败", data=str(e)) from e
        except json.JSONDecodeError as e:
            await query_db.rollback()
            logger.error(f"JSON 解析失败: {str(e)}", exc_info=True)
            raise ServiceException(message="JSON 数据解析失败", data=str(e)) from e
        except KeyError as e:
            await query_db.rollback()
            logger.error(f"缺少必要字段: {str(e)}", exc_info=True)
            raise ServiceException(message=f"缺少必要字段: {str(e)}", data=str(e)) from e
        except Exception as e:
            await query_db.rollback()
            logger.exception(f"未知异常发生在 get_report_by_OrderNo_reportType for {companyCode}: {str(e)}")
            raise ServiceException(message="此公司没有授权记录，请先授权，否则无法获取报告", data=str(e)) from e

    @classmethod
    async def _call_api_and_validate(cls, interface, func, report_type, companyCode, orderNo, userId):
        """辅助函数，用于使用正确的参数调用 API 函数。"""
        if report_type == "0":
            if interface in [INTERFACE_Tinvest_Analysis_Report, INTERFACE_Jindiao_Company_Analysis_Report]:
                return func(companyCode, orderNo, userId)
            else:
                logger.warning(f"接口 {interface} 不在 report_type=0 的允许列表中")
                raise ValueError(f"接口 {interface} 不在 report_type=0 的允许列表中")

        if interface in REPORT_TYPE_MAP.get(report_type):
            return func(companyCode, orderNo, userId)
        else:
            logger.warning(f"接口 {interface} 未找到")
            raise ValueError(f"Unknown interface: {interface}")

    @classmethod
    async def _validate_report_params(cls, reportType):

        if reportType == "0":  # 表示多个子报告类型
            sub_types = [REPORT_TYPE_TINVEST, REPORT_TYPE_JINDIAO_COMPANY]
            interfaces_and_funcs = []

            for rt in sub_types:
                interface_name = REPORT_TYPE_MAP.get(rt)
                if not interface_name:
                    raise ServiceException(message=f"不支持的报告类型: {rt}")
                func = REPORT_MAP.get(interface_name)
                if not func:
                    raise ServiceException(message=f"未找到报告类型 {rt} 的接口方法")
                interfaces_and_funcs.append((interface_name, func))
            return interfaces_and_funcs

        interface_name = REPORT_TYPE_MAP.get(reportType)
        if not interface_name:
            raise ServiceException(message=f"不支持的报告类型: {reportType}")
        func = REPORT_MAP.get(interface_name)
        if not func:
            raise ServiceException(message=f"未找到报告类型 {reportType} 的接口方法")

        return [(interface_name, func)]

    @classmethod
    async def _download_and_upload_reports(cls, combined_data, userId):
        report_urls = {}
        async with httpx.AsyncClient() as client:
            for report_name, report_content in combined_data.get('reports', {}).items():
                if not report_content:
                    continue
                try:
                    response = await client.get(report_content)
                    if response.status_code != 200:
                        logger.warning(f"下载报告 {report_name} 失败: {response.status_code}")
                        continue

                    file_url = await cls._upload_report_to_oss(response.content, userId, report_name)
                    report_urls[report_name] = file_url

                except Exception as e:
                    logger.error(f"下载或上传报告 {report_name} 失败: {e}")
                    continue
        return report_urls

    @classmethod
    async def _upload_report_to_oss(cls, content, user_id, report_name):
        uuid = get_uuid()
        file_path = f"report/{get_config.run_env}/{user_id}/{uuid}_{report_name}.pdf"
        return await CommonService.upload_oss_back_url(file_path, content)

    @classmethod
    async def get_single_report_by_type(cls, query_db: AsyncSession, companyCode, userId, reportType):

        try:
            existing_datas = await AppCompanyDao.get_detail_by_code(query_db, companyCode)
        except SQLAlchemyError as e:
            logger.exception(f"查询公司详情失败: {companyCode}, 错误: {str(e)}")
            raise ServiceException(message="数据库查询失败", data=str(e))

        if not existing_datas:
            return None

        try:
            app_company = await AppCompanyDao.get_appCompany_by_code(query_db, companyCode)
        except SQLAlchemyError as e:
            logger.exception(f"查询公司失败: {companyCode}, 错误: {str(e)}")
            raise ServiceException(message="数据库查询失败", data=str(e))

        if not app_company:
            return None

        n = app_company.company_name
        report_data = existing_datas.report

        # 解析字符串 JSON
        if isinstance(report_data, str):
            try:
                report_data = json.loads(report_data)
            except json.JSONDecodeError:
                logger.error(f"Invalid JSON format in report: {report_data}")
                return None

        reports = report_data.get('reports', {})
        if not isinstance(reports, dict):
            logger.warning("reports 字段不是一个字典")
            return None

        useCompanyId = existing_datas.company_id

        try:
            app = await AppCompanyDao.get_by_user_id_and_company_id(query_db, userId, useCompanyId)
        except SQLAlchemyError as e:
            logger.exception(f"查询用户-企业关系失败: {userId}, {useCompanyId}, 错误: {str(e)}")
            raise ServiceException(message="数据库查询失败", data=str(e))

        AssertUtil.true_service(app, f"用户不存在, userId: {userId}")

        if app.authorized != 1:
            return None

        field_name = REPORT_REQUIRE_MAP.get(reportType)
        if not field_name:
            raise ServiceException(message=f"不支持的报告类型: {reportType}")

        url = reports.get(field_name)

        if not url or not url.strip():
            return None

        # 构造返回值
        return {
            "name": f"{n}-{REPORT_TYPE_NAME_MAP.get(reportType, '未知报告')}",
            "url": url
        }

    @classmethod
    async def _fetch_order_no(cls, query_db: AsyncSession, companyId: str) -> Tuple[
        Optional[str], Optional[str]]:
        import os
        run_env = os.getenv("RUN_ENV", "")
        order = await AppCompanyDao.select_orderNo(query_db, companyId)

        if order:
            orderId = run_env + order.report_id
            taxNo = order.tax_no
        else:
            orderId = None
            taxNo = None
        return orderId, taxNo

    @classmethod
    async def _get_report_url_from_existing_data(cls, query_db: AsyncSession,
                                                 existing_data, companyCode: str,
                                                 reportType: str):

        try:
            info_dict = json.loads(existing_data.info)
        except json.JSONDecodeError as e:
            logger.exception("解析 existing_data.info 失败")
            raise ServiceException(message="数据解析失败", data=str(e))

        report = info_dict.get('report', None)

        if not report:
            return None

        # 如果是字符串则转成 dict
        if isinstance(report, str):
            try:
                report_dict = json.loads(report)
            except json.JSONDecodeError:
                logger.error("report 字段不是合法的 JSON")
                return None
        else:
            report_dict = report

        field_name = REPORT_REQUIRE_MAP.get(reportType)
        if not field_name:
            raise ServiceException(message=f"不支持的报告类型: {reportType}")

        jsonpath_expr = parse(f'$.reports.{field_name}')
        match = jsonpath_expr.find(report_dict)

        if not match:
            return None

        url = match[0].value
        if not url or not url.strip():
            return None

        try:
            app_company = await AppCompanyDao.get_appCompany_by_code(query_db, companyCode)
        except SQLAlchemyError as e:
            logger.exception(f"查询公司失败: {companyCode}, 错误: {str(e)}")
            raise ServiceException(message="数据库查询失败", data=str(e))

        if not app_company:
            return None

        return {
            "name": f"{app_company.company_name}-{REPORT_TYPE_NAME_MAP.get(reportType, '未知报告')}",
            "url": url
        }

    @classmethod
    async def _get_order_and_report(cls, query_db: AsyncSession, orderNo: Optional[str],
                                    reportType: Optional[str],
                                    companyId: str):

        if orderNo and reportType is None:
            newOrderNo = orderNo.split(".")[-1]
            AssertUtil.true_service(orderNo, "报告ID不能为空")
            app_report = await AppCompanyDao.get_report_by_id(query_db, newOrderNo)
            AssertUtil.true_service(app_report, f"报告不存在,id:{newOrderNo}")
            reportType = str(app_report.type)
            return newOrderNo, reportType
        else:
            AuthSuccess_report = await AppCompanyDao.select_orderNo(query_db, companyId)
            if AuthSuccess_report:
                newOrderNo = AuthSuccess_report.report_id
            else:
                newOrderNo = None

            return newOrderNo, reportType

    @classmethod
    async def _ensure_user_company_binding(cls, query_db: AsyncSession, userId: str, companyId: str):
        try:
            user_company = await AppCompanyDao.get_appUserCompany_by_userId(query_db, userId, companyId)
            if not user_company:
                user_company = await AppCompanyDao.add_user_company(query_db, userId, companyId)
            return user_company
        except SQLAlchemyError as e:
            logger.exception(f"查询/新增用户关联公司失败: {userId}, 错误: {str(e)}")
            raise ServiceException(message="数据库操作失败", data=str(e))

    @classmethod
    async def _try_get_existing_report(cls, query_db, existing_data, authid, companyCode, reportType):
        if existing_data and authid == 1:
            report_url = await cls._get_report_url_from_existing_data(query_db, existing_data, companyCode, reportType)
            if report_url:
                return report_url
        return None

    @classmethod
    def safe_json_load(cls, data: Any) -> Optional[Dict]:
        """
        安全地将任意类型转换为 dict
        """
        if data is None:
            return None
        elif isinstance(data, str):
            data = data.strip()
            if not data:
                return None
            try:
                result = json.loads(data)
                if isinstance(result, dict):
                    return result
                else:
                    logger.warning(f"JSON 解析结果不是 dict，而是 {type(result)}")
                    return None
            except json.JSONDecodeError as e:
                logger.error(f"JSON 解析失败: {data} - {e}")
                return None
        elif isinstance(data, dict):
            return data.copy()
        elif isinstance(data, list):
            return {"data": data}
        else:
            logger.warning(f"未知类型的数据: {type(data)}")
            return None

    @classmethod
    def is_time_expired_from_obj(cls, time: datetime | str | None, now: datetime, days: int = 15) -> bool:

        if not time:
            return True

        if isinstance(time, str):
            time = cls.parse_time_str(time)

        expiration_time = time + timedelta(days=days)
        return expiration_time <= now

    @staticmethod
    def parse_time_str(date_str: str) -> datetime:
        """兼容非标准格式的时间字符串（补全月份和日期的前导零）"""
        try:
            return datetime.fromisoformat(date_str)
        except ValueError:
            # 分割日期和时间部分
            date_part, time_part = date_str.split('T')
            # 分割年、月、日
            year, month, day = date_part.split('-')
            # 补全月份和日期的前导零
            corrected_month = month.zfill(2)
            corrected_day = day.zfill(2)
            corrected_date_str = f"{year}-{corrected_month}-{corrected_day}T{time_part}"
            return datetime.fromisoformat(corrected_date_str)
