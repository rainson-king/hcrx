import json
from datetime import datetime, timedelta, timezone
from typing import Any, Sequence, List

from sqlalchemy import select, and_, Row, RowMapping, func, case
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy import update, func, cast, JSON
from sqlalchemy.dialects.postgresql import JSONB, array
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import defer

from exceptions.exception import ServiceException
from module_admin.entity.vo.user_vo import UserModel
from module_app.entity.do.app_company_do import AppCompany, AppUserCompany, AppCompanyDataInformation, AppReport, \
    AppReportRetry, ApiCallInfo, ApiCostInfo, ApiInterfaceMoney, AppAuthSuccessReport, AppReportAuthRequest
from module_app.entity.do.app_user_do import AppUser
from module_app.entity.vo.app_company_vo import ApiUrlQueryModel, ApiUrlCountQueryModel, AppReportQueryModel, \
    AppReportAuthResultModel, AuthRequestResultModel, AppReportAuthResultSimpleModel, AppReportProcessStatusModel
from module_app.entity.vo.app_user_vo import AppUserModel
from module_tool.util.all_interface_name import INTERFACE_FULL_AUTHORIZATION_INFO, INTERFACE_FULL_UN_AUTHORIZATION_INFO
from module_app.entity.do.app_session_do import AppChatSession, AppChatMessage
from utils.common_util import get_uuid, AssertUtil
from utils.log_util import logger
from utils.page_util import PageUtil, PageRespModel


class AppCompanyDao:
    @classmethod
    async def get_by_id(cls, db: AsyncSession, id: str) -> AppCompany:
        return (
            await db.execute(
                select(AppCompany).where(AppCompany.id == id)
            )
        ).scalars().first()

    @classmethod
    async def get_by_name(cls, db: AsyncSession, company_name: str) -> AppCompany:
        return (
            await db.execute(
                select(AppCompany).where(AppCompany.company_name == company_name)
            )
        ).scalars().first()

    @classmethod
    async def get_appCompany_by_code(cls, db: AsyncSession, company_code: str) -> AppCompany:
        return (
            await db.execute(
                select(AppCompany).where(AppCompany.company_code == company_code)
            )
        ).scalars().first()

    @classmethod
    async def get_appUserCompany_by_userId(cls, db: AsyncSession, user_id: str, company_id: str) -> AppUserCompany:
        return (
            await db.execute(
                select(AppUserCompany).where(AppUserCompany.user_id == user_id,
                                             AppUserCompany.company_id == company_id)
            )
        ).scalars().first()

    @classmethod
    async def create(
            cls,
            db: AsyncSession,
            user_id: str,
            **kwargs
    ):
        if 'create_time' not in kwargs or kwargs['create_time'] is None:
            kwargs['create_time'] = datetime.now()
        if 'update_time' not in kwargs or kwargs['update_time'] is None:
            kwargs['update_time'] = datetime.now()
        assert ('company_name' in kwargs
                and kwargs['company_name'] is not None
                and 'company_code' in kwargs
                and kwargs['company_code'] is not None), "企业名称和统一信用代码不能为空"
        app_company = AppCompany(
            id=get_uuid(),
            create_user=user_id,
            update_user=user_id,
            **kwargs
        )
        db.add(app_company)
        await db.flush()
        return app_company

    @classmethod
    async def add_user_company(cls, db: AsyncSession, user_id: str, company_id: str) -> AppUserCompany:
        user_company = AppUserCompany(
            id=get_uuid(),
            user_id=user_id,
            company_id=company_id,
            authorized=0,
            create_time=datetime.now()
        )
        db.add(user_company)
        await db.flush()
        return user_company

    @classmethod
    async def add_user_company_auth(cls, db: AsyncSession, user_id: str, company_id: str) -> AppUserCompany:
        user_company = await cls.get_by_user_id_and_company_id(db, user_id, company_id)
        if not user_company:
            user_company = await cls.add_user_company(db, user_id, company_id)
        user_company.authorized = 1
        now = datetime.now()
        if (
                user_company.authorized_time is None
                or user_company.authorized_time + timedelta(days=15) < now
        ):
            user_company.authorized_time = now
        return user_company

    @classmethod
    async def get_by_user_id_and_company_id(cls, db: AsyncSession, user_id: str, company_id: str) -> AppUserCompany:
        return (
            await db.execute(
                select(AppUserCompany).where(
                    AppUserCompany.user_id == user_id,
                    AppUserCompany.company_id == company_id
                )
            )
        ).scalars().first()

    @classmethod
    async def user_company_list(cls, db: AsyncSession, user_id: str, authorized: bool = None) -> Sequence[
        Row[AppUserCompany] | RowMapping | Any]:
        # 子查询：为每个 company_id 的记录按 create_time 排名
        subquery = (
            select(
                AppCompanyDataInformation.company_id,
                func.row_number()
                .over(partition_by=AppCompanyDataInformation.company_id,
                      order_by=AppCompanyDataInformation.create_time.desc())
                .label("rn")
            )
            .subquery()
        )
        return (
            await db.execute(
                select(
                    AppCompany, AppUserCompany
                ).join(
                    AppCompany, AppUserCompany.company_id == AppCompany.id
                ).join(
                    subquery,
                    and_(subquery.c.company_id == AppCompany.id, subquery.c.rn == 1),
                    isouter=True
                ).where(
                    AppUserCompany.user_id == user_id,
                    AppUserCompany.authorized == (1 if authorized else 0) if authorized is not None else True
                ).order_by(AppCompany.create_time)
            )
        ).all()

    @classmethod
    async def get_auth_anAuthorization_data_by_code_and_id(cls, db: AsyncSession, company_code: str, company_id: str):

        return (
            await db.execute(
                select(AppCompanyDataInformation)
                .where(
                    and_(
                        AppCompanyDataInformation.company_code == company_code,
                        AppCompanyDataInformation.company_id == company_id,
                    )
                )
                .order_by(AppCompanyDataInformation.create_time.desc())
            )
        ).scalars().first()

    @classmethod
    async def get_detail_by_code(cls, db: AsyncSession, company_code: str) -> AppCompanyDataInformation:
        return (
            await db.execute(
                select(AppCompanyDataInformation).where(AppCompanyDataInformation.company_code == company_code)
                .order_by(AppCompanyDataInformation.create_time.desc())
            )
        ).scalars().first()

    @classmethod
    async def update_user_auth_id(cls, query_db: AsyncSession, companyCode: str, userId: str, auth_id: int) -> bool:
        try:
            # 获取 AppCompany 对象
            app_company = await cls.get_appCompany_by_code(query_db, companyCode)
            AssertUtil.true_service(app_company, f"企业代码:{companyCode}不存在")

            company_id = app_company.id

            # 获取 AppUserCompany 对象
            user_company = await cls.get_by_user_id_and_company_id(query_db, userId, company_id)

            AssertUtil.true_service(user_company, f"用户和公司不匹配,id:{userId}")
            if user_company:
                # 更新 authorized 字段和 update_time 字段
                if auth_id == 0:
                    user_company.authorized = auth_id
                    user_company.authorized_time = datetime.now() - timedelta(days=16)
                if auth_id == 1:
                    user_company.authorized = auth_id
                    user_company.authorized_time = datetime.now()
            else:
                # 新增 AppUserCompany 记录
                user_company = AppUserCompany(
                    id=get_uuid(),
                    user_id=userId,
                    company_id=company_id,
                    authorized=0,  # 设置为传入的 auth_id
                    create_time=datetime.now()
                )
                query_db.add(user_company)

            await query_db.flush()
            await query_db.commit()
            logger.info(f"AppUserCompany updated/added successfully for user_id: {userId}, company_id: {company_id}")
            return True
        except Exception as e:
            logger.exception(
                f"Error updating/adding AppUserCompany for user_id: {userId}, {str(e)}")
            await query_db.rollback()  # 确保事务回滚
            return False

    @classmethod
    async def save_or_update_company_data_information(cls, db: AsyncSession, companyCode: str, data: dict,
                                                      interface_detail: dict, user_Id: str):
        """
        将接口数据保存到数据库，非授权数据更新，非授权数据新增
        """
        now = datetime.now()
        # 获取公司ID
        app_company = await cls.get_appCompany_by_code(db, companyCode)
        if not app_company:
            raise ValueError(f"Company with name {companyCode} not found")
        company_id = app_company.id

        user_company = await cls.get_by_user_id_and_company_id(db, user_Id, company_id)  # 获取用户公司关系
        if not user_company:
            user_company = await cls.add_user_company(db, user_Id, company_id)
            logger.info(user_company.company_id + "查询的company_id是")
        # 构建JSON数据
        json_data = json.dumps(data, ensure_ascii=False, sort_keys=False)

        # 查询是否存在历史记录
        existing_data = await cls.get_auth_anAuthorization_data_by_code_and_id(db, companyCode, company_id)

        # 授权时间判断（字段在对象上）
        auth_time = user_company.authorized_time
        authorized_expired = cls.is_time_expired_from_obj(auth_time, now)
        # 判断是否为授权数据
        if interface_detail.get('authorized') is not None:
            if existing_data:
                # 加载现有字段
                details = cls._safe_json_load(existing_data.interface_detail)
                info = cls._safe_json_load(existing_data.info)

                # 确保 details 和 info 不为 None
                if details is None:
                    details = {}
                if info is None:
                    info = {}

                # 只更新授权字段，保留非授权字段不变/ 或保留报告字段不变
                details["authorized"] = interface_detail.get("authorized")
                details["authorized_time"] = interface_detail.get("authorized_time")

                # 更新 info 中的授权数据部分
                info[INTERFACE_FULL_AUTHORIZATION_INFO] = data.get(INTERFACE_FULL_AUTHORIZATION_INFO)

                # 写回数据库
                existing_data.interface_detail = json.dumps(details, ensure_ascii=False, sort_keys=False)
                existing_data.info = json.dumps(info, ensure_ascii=False, sort_keys=False)
                await db.flush()
            else:
                new_kwargs = {
                    "id": get_uuid(),
                    "company_id": company_id,
                    "company_code": companyCode,
                    "interface_detail": json.dumps({
                        "authorized": interface_detail.get("authorized"),
                        "authorized_time": interface_detail.get("authorized_time")
                    }, ensure_ascii=False, sort_keys=False),
                    "info": json.dumps({
                        INTERFACE_FULL_AUTHORIZATION_INFO: data.get(INTERFACE_FULL_AUTHORIZATION_INFO)
                    }, ensure_ascii=False, sort_keys=False),
                    "create_time": datetime.now()
                }

                new_record = AppCompanyDataInformation(**new_kwargs)
                db.add(new_record)
                await db.flush()
        else:
            if existing_data and not authorized_expired:
                # 加载现有字段
                details = cls._safe_json_load(existing_data.interface_detail)
                info = cls._safe_json_load(existing_data.info)

                if details is None:
                    details = {}
                if info is None:
                    info = {}

                details["unauthorized"] = interface_detail.get("unauthorized")
                details["unauthorized_time"] = interface_detail.get("unauthorized_time")
                info[INTERFACE_FULL_UN_AUTHORIZATION_INFO] = data.get(INTERFACE_FULL_UN_AUTHORIZATION_INFO)

                existing_data.interface_detail = json.dumps(details, ensure_ascii=False, sort_keys=False)
                existing_data.info = json.dumps(info, ensure_ascii=False, sort_keys=False)
                await db.flush()

            # 构建 kwargs
            kwargs = {
                "id": get_uuid(),
                "company_id": company_id,
                "company_code": companyCode,
                "interface_detail": interface_detail,
                "info": json_data,
                "create_time": datetime.now()
            }

            # 创建并插入新记录
            new_data = AppCompanyDataInformation(**kwargs)
            db.add(new_data)
            await db.flush()

    @classmethod
    def _safe_json_load(cls, data: Any) -> dict | None:
        """
        安全地将任意类型转换为 dict 或保持为 None
        """
        if data is None:
            return None  # ← 关键修改：保留 None 不变
        if isinstance(data, str):
            try:
                return json.loads(data)
            except json.JSONDecodeError:
                logger.warning(f"Invalid JSON string: {data}")
                return None  # ← 出错也返回 None 而不是 {}
        elif isinstance(data, dict):
            return data.copy()
        elif isinstance(data, list):
            return None
        else:
            return data  # 如 int、str 等直接返回

    @classmethod
    async def update_company_data_information(cls, db: AsyncSession, companyCode: str, data: dict,
                                              interface_detail: dict, authData: dict):
        """授权状态 非授权数据过期，授权数据未过期 更新数据"""
        app_company = await cls.get_appCompany_by_code(db, companyCode)
        if not app_company:
            raise ValueError(f"Company with name {companyCode} not found")
        company_id = app_company.id

        # 获取最新的授权数据记录
        earliest_authorized_record = await cls.get_auth_anAuthorization_data_by_code_and_id(db, companyCode, company_id)

        # 提取授权字段
        has_authorization = False
        authorized_details = None
        authorized_info_data = None
        report_data_copy = None

        if earliest_authorized_record:
            # 从历史记录中提取授权字段和报告数据
            authorized_details = cls._safe_json_load(earliest_authorized_record.interface_detail)
            info_data = cls._safe_json_load(earliest_authorized_record.info)

            # 判断是否真正含有授权字段
            if authorized_details and authorized_details.get("authorized") is not None:
                has_authorization = True

            if info_data and info_data.get(INTERFACE_FULL_AUTHORIZATION_INFO) is not None:
                authorized_info_data = info_data[INTERFACE_FULL_AUTHORIZATION_INFO]

            # 报告数据复制
            report_data = cls._safe_json_load(earliest_authorized_record.report)
            if isinstance(report_data, dict):
                report_data_copy = report_data.copy()
            elif isinstance(report_data, list):
                report_data_copy = report_data[:]
            else:
                report_data_copy = report_data

        # 构建 info 和 details 内容
        combined_info = {}
        combined_details = {}

        if has_authorization:
            # 有授权字段才合并授权+非授权
            combined_info.update({
                INTERFACE_FULL_AUTHORIZATION_INFO: authorized_info_data,
                INTERFACE_FULL_UN_AUTHORIZATION_INFO: data.get(INTERFACE_FULL_UN_AUTHORIZATION_INFO)
            })
            combined_details.update({
                "authorized": authorized_details.get("authorized"),
                "authorized_time": authorized_details.get("authorized_time"),
                "unauthorized": interface_detail.get("unauthorized"),
                "unauthorized_time": interface_detail.get("unauthorized_time")
            })
        else:
            # 无授权字段，只保留非授权
            combined_info[INTERFACE_FULL_UN_AUTHORIZATION_INFO] = data.get(INTERFACE_FULL_UN_AUTHORIZATION_INFO)
            combined_details.update({
                "unauthorized": interface_detail.get("unauthorized"),
                "unauthorized_time": interface_detail.get("unauthorized_time")
            })

        kwargs = {
            "id": get_uuid(),
            "company_id": company_id,
            "company_code": companyCode,
            "interface_detail": json.dumps(combined_details, ensure_ascii=False, sort_keys=False),
            "info": json.dumps(combined_info, ensure_ascii=False, sort_keys=False),
            "create_time": datetime.now()
        }

        if report_data_copy is not None:
            kwargs["report"] = report_data_copy

        new_data = AppCompanyDataInformation(**kwargs)
        db.add(new_data)
        await db.flush()

    @classmethod
    async def get_company_data_information(cls, db: AsyncSession, companyCode, userId, interface_detail,
                                           financing_report=None, orderNo=None):
        """根据公司名和接口名称获取15天内接口数据"""
        now = datetime.now()
        AssertUtil.true_service(companyCode, "公司Code不能为空")

        app_company = await cls.get_appCompany_by_code(db, companyCode)

        AssertUtil.true_service(app_company, "公司未找到")
        logger.info(companyCode + "查询的companyCode是")
        company_id = app_company.id
        user_company = await cls.get_by_user_id_and_company_id(db, userId, company_id)  # 获取用户公司关系
        if not user_company:
            user_company = await cls.add_user_company(db, userId, company_id)
            logger.info(user_company.company_id + "查询的company_id是")

        auth_status = user_company.authorized  # 更清晰的变量名
        logger.info(str(auth_status) + "授权状态为")
        #  查询最新生成的记录
        earliest_authorized_record = await cls.get_auth_anAuthorization_data_by_code_and_id(db,
                                                                                            companyCode, company_id)

        if not earliest_authorized_record:
            logger.info("earliest_authorized_record为空")
            return None

        auth_unAuth_details = cls._safe_json_load(earliest_authorized_record.interface_detail)
        info = cls._safe_json_load(earliest_authorized_record.info)
        report = cls._safe_json_load(earliest_authorized_record.report)

        unAuthorizeInfo = info.get(INTERFACE_FULL_UN_AUTHORIZATION_INFO) if info else None
        authorizeInfo = info.get(INTERFACE_FULL_AUTHORIZATION_INFO) if info else None

        # 非授权时间判断（字段在字典中）
        unauthorized_expired = cls.is_time_expired(auth_unAuth_details, "unauthorized_time", now)

        # 授权时间判断（字段在对象上）
        auth_time = user_company.authorized_time
        authorized_expired = cls.is_time_expired_from_obj(auth_time, now)

        def build_temp_record(original: AppCompanyDataInformation, new_info: dict,
                              reports: Any = None) -> AppCompanyDataInformation:
            temp_dict = original.__dict__.copy()
            temp_dict.pop('_sa_instance_state', None)
            temp = AppCompanyDataInformation(**temp_dict)
            if reports is not None:
                new_info["report"] = reports
            temp.info = json.dumps(new_info, ensure_ascii=False, sort_keys=False)
            return temp

        if auth_status == 0:
            if interface_detail == "FullUnAuthorizationInfo":
                if not unauthorized_expired and unAuthorizeInfo:  # 15天内未过期，且存在非授权信息
                    comDate = {
                        "authId": auth_status,
                        "data": {INTERFACE_FULL_UN_AUTHORIZATION_INFO: unAuthorizeInfo}
                    }
                    return build_temp_record(earliest_authorized_record, comDate)
                elif not authorized_expired and unAuthorizeInfo:  # 授权未过期，且存在授权信息存在
                    comDate = {
                        "authId": auth_status,
                        "data": {INTERFACE_FULL_AUTHORIZATION_INFO: authorizeInfo}
                    }
                    return build_temp_record(earliest_authorized_record, comDate)
                else:
                    return None
            else:
                if not unauthorized_expired and unAuthorizeInfo:  # 非授权15天内未过期，且存在非授权信息
                    comDate = {
                        "authId": auth_status,
                        "data": {INTERFACE_FULL_UN_AUTHORIZATION_INFO: unAuthorizeInfo}
                    }
                    return build_temp_record(earliest_authorized_record, comDate)
                elif not authorized_expired and unAuthorizeInfo:  # 授权未过期，且存在非授权信息存在
                    comDate = {
                        "authId": auth_status,
                        "data": {INTERFACE_FULL_AUTHORIZATION_INFO: authorizeInfo}
                    }
                    return build_temp_record(earliest_authorized_record, comDate)
                else:
                    comDate = {
                        "authId": auth_status,
                        "data": {}
                    }
                    return build_temp_record(earliest_authorized_record, comDate)
        elif auth_status == 1:
            if not authorized_expired and authorizeInfo and not unauthorized_expired:  # 授权和未授权数据都未过期
                comDate = {
                    "authId": auth_status,
                    "data": info
                }
                return build_temp_record(earliest_authorized_record, comDate, report)
            elif not authorized_expired and authorizeInfo:  # 授权数据未过期且数据存在 未授权数据已过期
                comDate = {
                    "authId": auth_status,
                    "data": {INTERFACE_FULL_AUTHORIZATION_INFO: authorizeInfo}
                }
                return build_temp_record(earliest_authorized_record, comDate, report)
            elif not authorized_expired:  # 报告存在， 授权未过期，授权数据不存在
                if report and unAuthorizeInfo:
                    if financing_report is None and orderNo is None:
                        comDate = {
                            "authId": auth_status,
                            "data": {INTERFACE_FULL_UN_AUTHORIZATION_INFO: unAuthorizeInfo}
                        }
                    else:
                        comDate = {
                            "authId": 1,
                            "data": {INTERFACE_FULL_UN_AUTHORIZATION_INFO: unAuthorizeInfo}
                        }
                elif unAuthorizeInfo:
                    comDate = {
                        "authId": 1,
                        "data": {INTERFACE_FULL_UN_AUTHORIZATION_INFO: unAuthorizeInfo}
                    }
                else:
                    comDate = {
                        "authId": 0,
                        "data": {}
                    }
                return build_temp_record(earliest_authorized_record, comDate, report)
            elif not unauthorized_expired:  # 授权数据已过期 未授权数据未过期, financing_report 用于控制单独调用授权接口方法是授权状态过期不进行授权接口的更新操作
                if interface_detail == INTERFACE_FULL_AUTHORIZATION_INFO and financing_report is None:
                    comDate = {
                        "authId": 0,
                        "data": {INTERFACE_FULL_UN_AUTHORIZATION_INFO: unAuthorizeInfo}
                    }
                else:
                    comDate = {
                        "authId": 0,
                        "data": {INTERFACE_FULL_UN_AUTHORIZATION_INFO: unAuthorizeInfo}
                    }
                return build_temp_record(earliest_authorized_record, comDate)
            else:
                return None

    @classmethod
    def is_time_expired(cls, data: dict, time_key: str, now: datetime, days: int = 15) -> bool:
        """
        判断指定键的时间是否在指定天数内过期。

        :param data: 包含时间字段的字典
        :param time_key: 时间字段的 key，如 'unauthorized_time' 或 'authorized_time'
        :param now: 当前时间
        :param days: 多少天后过期，默认 15 天
        :return: 是否已过期 (True 表示已过期)
        """
        if not isinstance(data, dict):
            return True

        time_str = data.get(time_key)
        if not time_str:
            return True

        try:
            create_time = cls.parse_time_str(time_str)
            expiration_time = create_time + timedelta(days=days)
            return expiration_time <= now
        except Exception as e:
            logger.warning(f"解析 {time_key} 出错: {e}")
            return True

    @classmethod
    def is_time_expired_from_obj(cls, time: datetime | str | None, now: datetime, days: int = 15) -> bool:

        if not time:
            return True

        if isinstance(time, str):
            time = cls.parse_time_str(time)

        expiration_time = time + timedelta(days=days)
        return expiration_time <= now

    @classmethod
    async def create_report(cls, db: AsyncSession, app_report: AppReport):
        db.add(app_report)
        await db.flush()
        return app_report

    @classmethod
    async def get_report_by_id(cls, db: AsyncSession, report_id: str) -> AppReport:
        return (
            await db.execute(
                select(AppReport).where(
                    AppReport.id == report_id
                )
            )
        ).scalars().first()

    @classmethod
    async def update_report_mask_and_authorized(cls, query_db: AsyncSession, report_id, notify_mask, authorized):
        await query_db.execute(
            update(
                AppReport
            ).where(
                AppReport.id == report_id
            ).values(
                notify_mask=notify_mask,
                authorized=authorized
            )
        )

    @classmethod
    async def query_fail_report(cls, db: AsyncSession, retry_count: int = 20):
        """
        获取通知node失败的
        """
        return (
            await db.execute(
                select(AppReport.id, AppCompany.company_code, AppReportRetry.node_retry_count, AppReport.type).join(
                    AppCompany, AppReport.company_id == AppCompany.id
                ).outerjoin(
                    AppReportRetry, AppReport.id == AppReportRetry.report_id
                ).where(
                    AppReport.authorized > 0,
                    AppReport.type == 0,
                    ((AppReportRetry.node_retry_count <= retry_count) | (AppReportRetry.node_retry_count.is_(None))),
                    AppReport.notify_mask.op('&')(AppReport.STATUS_BITS['DATA_PULLED']) > 0,
                    AppReport.notify_mask.op('&')(AppReport.STATUS_BITS['NOTIFY_NODE']) == 0
                ).distinct(
                    AppReport.session_id
                ).order_by(AppReport.session_id, AppReport.create_time.desc())
            )
        ).all()

    @classmethod
    async def query_pull_fail_report(cls, db: AsyncSession, retry_count: int = 20):
        # 取数据已经生成成功的但是数据拉取还没成功的
        return (
            await db.execute(
                select(
                    AppReport.id, AppReport.company_id, AppReport.user_id, AppReportRetry.data_retry_count
                ).outerjoin(
                    AppReportRetry, AppReport.id == AppReportRetry.report_id
                ).where(
                    AppReport.authorized > 0,
                    AppReport.type == 0,
                    AppReport.notify_mask.op('&')(AppReport.STATUS_BITS['DATA_FETCHED']) > 0,
                    AppReport.notify_mask.op('&')(AppReport.STATUS_BITS['DATA_PULLED']) == 0,
                    ((AppReportRetry.data_retry_count <= retry_count) | (AppReportRetry.node_retry_count.is_(None)))
                ).distinct(
                    AppReport.session_id
                ).order_by(AppReport.session_id, AppReport.create_time.desc())
            )
        ).all()

    @classmethod
    async def query_report_fail_report(cls, db: AsyncSession, retry_count: int = 20):
        # 取微风企已经生成报告的但是还没有从微风企拉取成功的
        return (
            await db.execute(
                select(
                    AppReport.id, AppReport.company_id, AppCompany.company_code, AppReport.user_id,
                    AppReportRetry.report_retry_count
                ).join(
                    AppCompany, AppReport.company_id == AppCompany.id
                ).outerjoin(
                    AppReportRetry, AppReport.id == AppReportRetry.report_id,
                ).where(
                    AppReport.authorized > 0,
                    AppReport.type == 0,
                    AppReport.notify_mask.op('&')(AppReport.STATUS_BITS['REPORT_GENERATED']) > 0,
                    AppReport.notify_mask.op('&')(AppReport.STATUS_BITS['REPORT_PULLED']) == 0,
                    ((AppReportRetry.report_retry_count <= retry_count) | (AppReportRetry.report_retry_count.is_(None)))
                ).distinct(
                    AppReport.session_id
                ).order_by(AppReport.session_id, AppReport.create_time.desc())
            )
        ).all()

    @classmethod
    async def query_report_authorized(cls, query_db: AsyncSession, session_id: str,
                                      except_report_ids: List[str] = None):
        # 数据生成功的开始轮询
        return (
            await query_db.execute(
                select(AppReport.id)
                .where(
                    AppReport.session_id == session_id,
                    AppReport.notify_mask.op('&')(AppReport.STATUS_BITS['REPORT_PULLED']) > 0,
                    AppReport.id.not_in(except_report_ids) if except_report_ids else True
                )
            )
        ).scalars().all()

    @classmethod
    async def update_company_detail_report(cls, query_db, companyId, companyCode, combined_data, user_id):

        now = datetime.now()
        # 查询最新生成的记录
        stmt = (
            select(AppCompanyDataInformation)
            .where(
                AppCompanyDataInformation.company_code == companyCode,
                AppCompanyDataInformation.company_id == companyId,
            )
            .order_by(AppCompanyDataInformation.create_time.desc())
            .limit(1)
        )
        result = await query_db.execute(stmt)
        latest_record = result.scalar_one_or_none()

        app_company = await cls.get_appCompany_by_code(query_db, companyCode)

        AssertUtil.true_service(app_company, "公司未找到")
        logger.info(companyCode + "查询的companyCode是")
        company_id = app_company.id
        user_company = await cls.get_by_user_id_and_company_id(query_db, user_id, company_id)  # 获取用户公司关系
        if not user_company:
            user_company = await cls.add_user_company(query_db, user_id, company_id)
            logger.info(user_company.company_id + "查询的company_id是")

        if latest_record is None:
            # 没有最新数据记录就新增
            logger.warning(f"No record found for companyCode: {companyCode}")
            insert_stmt = insert(AppCompanyDataInformation).values(
                id=get_uuid(),
                company_id=companyId,
                company_code=companyCode,
                report=combined_data,
                create_time=datetime.now()
            )
            await query_db.execute(insert_stmt)
        else:
            # 获取当前 report 字段内容
            existing_report = latest_record.report
            try:
                if isinstance(existing_report, str):
                    existing_report_dict = json.loads(existing_report)
                elif isinstance(existing_report, dict):
                    existing_report_dict = existing_report.copy()
                else:
                    existing_report_dict = {"reports": {}}
            except json.JSONDecodeError as e:
                logger.error(f"解析现有 report 失败: {e}")
                existing_report_dict = {"reports": {}}

            # 如果 reports 字段不存在，则初始化
            if not existing_report_dict.get("reports"):
                existing_report_dict["reports"] = {}

                # 将新数据中的 reports 部分合并到旧数据中
            new_reports = combined_data.get("reports", {})
            existing_report_dict["reports"].update(new_reports)

            # 构建更新语句
            # 构建最终要保存的 JSON 数据
            updated_report_json = json.dumps(existing_report_dict, ensure_ascii=False, sort_keys=False)

            # 执行更新
            update_stmt = (
                update(AppCompanyDataInformation)
                .where(AppCompanyDataInformation.id == latest_record.id)
                .values(report=updated_report_json)
            )
            await query_db.execute(update_stmt)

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

    @classmethod
    async def get_last_company_detail(cls, db: AsyncSession, company_id: str) -> AppCompanyDataInformation:
        return (
            await db.execute(
                select(AppCompanyDataInformation)
                .where(
                    AppCompanyDataInformation.company_id == company_id,
                ).order_by(
                    AppCompanyDataInformation.create_time.desc()
                ).limit(1)
            )
        ).scalars().first()

    @classmethod
    async def increase_count(cls, db, report_id, report_type: str):
        await db.execute(
            insert(AppReportRetry).values(report_id=report_id).on_conflict_do_nothing()
        )
        if report_type == 'data':
            update_stmt = (
                update(AppReportRetry)
                .where(AppReportRetry.report_id == report_id)
                .values(data_retry_count=AppReportRetry.data_retry_count + 1)
            )
        elif report_type == 'node':
            update_stmt = (
                update(AppReportRetry)
                .where(AppReportRetry.report_id == report_id)
                .values(node_retry_count=AppReportRetry.node_retry_count + 1)
            )
        else:
            update_stmt = (
                update(AppReportRetry)
                .where(AppReportRetry.report_id == report_id)
                .values(report_retry_count=AppReportRetry.report_retry_count + 1)
            )
        await db.execute(update_stmt)

    @classmethod
    async def get_api_call_info(
            cls, query_db: AsyncSession,
            model: ApiUrlQueryModel,
            is_page: bool = False,
    ):
        assert model, 'query is required'
        # 构建查询语句，选择 ApiCallInfo 表中的所有列
        query = (
            select(
                ApiCallInfo.user_id,
                AppUser.phonenumber,
                ApiCallInfo.company_code,
                ApiCallInfo.url,
                ApiCostInfo.url_name,
                ApiCostInfo.cost,
                ApiCallInfo.call_time,
                ApiCallInfo.info,
                ApiCallInfo.error_detail
            )
            .select_from(ApiCallInfo)
            .join(ApiCostInfo, ApiCallInfo.app_call_id == ApiCostInfo.app_call_id)
            .join(AppUser, ApiCallInfo.user_id == AppUser.id)
            .where(
                ApiCallInfo.user_id == model.user_id if model.user_id else True,
                AppUser.phonenumber == model.phone_number if model.phone_number else True,
            )
            .order_by(ApiCallInfo.call_time.desc())
        )

        return await PageUtil.paginate(
            query_db,
            query,
            model.page_num,
            model.page_size,
            is_page
        )

    @classmethod
    async def get_api_call_counts(
            cls, query_db: AsyncSession,
            model: ApiUrlCountQueryModel,
            is_page: bool = False,
    ):
        assert model, 'query is required'
        # 构建查询语句，选择 ApiCallInfo 表中的所有列

        if model.user_id is not None and model.url_name is None and model.phone_number is None:
            user_query = (
                select(
                    ApiCallInfo.user_id,
                    func.sum(ApiCostInfo.cost).label('total_costs'),  # 计算用户调用总费用
                    func.count(ApiCallInfo.id).label('total_call_counts'),  # 计算用户的总调用次数
                    func.sum(
                        case(
                            (ApiCallInfo.app_call_id.like('TY_%'), 1),
                            else_=0
                        )
                    ).label('ty_calls'),  # 计算天眼查开头的调用次数
                    func.sum(
                        case(
                            (ApiCallInfo.app_call_id.like('TY_%'), ApiCostInfo.cost),
                            else_=0
                        )
                    ).label('ty_total_cost'),  # 计算天眼查开头的调用总费用
                    func.sum(
                        case(
                            (ApiCallInfo.app_call_id.like('JH_%'), 1),
                            else_=0
                        )
                    ).label('ty_jh_calls'),  # 计算天眼查开头的聚合接口调用次数
                    func.sum(
                        case(
                            (ApiCallInfo.app_call_id.like('JH_%'), ApiCostInfo.cost),
                            else_=0
                        )
                    ).label('ty_jh_total_cost'),  # 计算天眼查聚合开头的调用总费用
                    func.sum(
                        case(
                            (ApiCallInfo.app_call_id.like('ID_%'), 1),
                            else_=0
                        )
                    ).label('id_calls'),  # 计算小程序开头的调用次数
                    func.sum(
                        case(
                            (ApiCallInfo.app_call_id.like('ID_%'), ApiCostInfo.cost),
                            else_=0
                        )
                    ).label('id_total_cost'),  # 计算小程序开头的调用总费用
                    func.sum(
                        case(
                            (ApiCallInfo.app_call_id.like('RPA_%'), 1),
                            else_=0
                        )
                    ).label('rpa_calls'),  # 计算RPC开头的调用次数
                    func.sum(
                        case(
                            (ApiCallInfo.app_call_id.like('RPA_%'), ApiCostInfo.cost),
                            else_=0
                        )
                    ).label('rpa_total_cost'),  # 计算 RPC开头的调用总费用
                )
                .select_from(ApiCallInfo)
                .join(ApiCostInfo, ApiCallInfo.app_call_id == ApiCostInfo.app_call_id)
                .join(AppUser, ApiCallInfo.user_id == AppUser.id)
                .where(
                    ApiCallInfo.user_id == model.user_id if model.user_id is not None else True,
                )
                .group_by(ApiCallInfo.user_id)
            )
        elif model.url_name is not None and model.user_id is None and model.phone_number is None:
            user_query = (
                select(
                    ApiCostInfo.url_name,
                    func.sum(ApiCostInfo.cost).label('total_costs'),  # 计算用户调用总费用
                    func.count(ApiCallInfo.id).label('total_call_counts'),  # 计算用户的总调用次数
                    func.sum(
                        case(
                            (ApiCallInfo.app_call_id.like('TY_%'), 1),
                            else_=0
                        )
                    ).label('ty_calls'),  # 计算天眼查开头的调用次数
                    func.sum(
                        case(
                            (ApiCallInfo.app_call_id.like('TY_%'), ApiCostInfo.cost),
                            else_=0
                        )
                    ).label('ty_total_cost'),  # 计算天眼查普通开头的调用总费用
                    func.sum(
                        case(
                            (ApiCallInfo.app_call_id.like('JH_%'), 1),
                            else_=0
                        )
                    ).label('ty_jh_calls'),  # 计算天眼查开头的聚合接口调用次数
                    func.sum(
                        case(
                            (ApiCallInfo.app_call_id.like('JH_%'), ApiCostInfo.cost),
                            else_=0
                        )
                    ).label('ty_jh_total_cost'),  # 计算天眼查聚合开头的调用总费用
                    func.sum(
                        case(
                            (ApiCallInfo.app_call_id.like('ID_%'), 1),
                            else_=0
                        )
                    ).label('id_calls'),  # 计算小程序开头的调用次数
                    func.sum(
                        case(
                            (ApiCallInfo.app_call_id.like('ID_%'), ApiCostInfo.cost),
                            else_=0
                        )
                    ).label('id_total_cost'),  # 计算小程序开头的调用总费用
                    func.sum(
                        case(
                            (ApiCallInfo.app_call_id.like('RPA_%'), 1),
                            else_=0
                        )
                    ).label('rpa_calls'),  # 计算RPC开头的调用次数
                    func.sum(
                        case(
                            (ApiCallInfo.app_call_id.like('RPA_%'), ApiCostInfo.cost),
                            else_=0
                        )
                    ).label('rpa_total_cost'),  # 计算 RPC开头的调用总费用
                )
                .select_from(ApiCallInfo)
                .join(ApiCostInfo, ApiCallInfo.app_call_id == ApiCostInfo.app_call_id)
                .join(AppUser, ApiCallInfo.user_id == AppUser.id)
                .where(
                    ApiCostInfo.url_name == model.url_name if model.url_name is not None else True
                )
                .group_by(ApiCostInfo.url_name)
            )
        elif model.phone_number is not None and model.url_name is None and model.user_id is None:
            user_query = (
                select(
                    AppUser.phonenumber,
                    func.sum(ApiCostInfo.cost).label('total_costs'),  # 计算用户调用总费用
                    func.count(ApiCallInfo.id).label('total_call_counts'),  # 计算用户的总调用次数
                    func.sum(
                        case(
                            (ApiCallInfo.app_call_id.like('TY_%'), 1),
                            else_=0
                        )
                    ).label('ty_calls'),  # 计算天眼查开头的调用次数
                    func.sum(
                        case(
                            (ApiCallInfo.app_call_id.like('TY_%'), ApiCostInfo.cost),
                            else_=0
                        )
                    ).label('ty_total_cost'),  # 计算天眼查开头普通的调用总费用
                    func.sum(
                        case(
                            (ApiCallInfo.app_call_id.like('JH_%'), 1),
                            else_=0
                        )
                    ).label('ty_jh_calls'),  # 计算天眼查开头的聚合接口调用次数
                    func.sum(
                        case(
                            (ApiCallInfo.app_call_id.like('JH_%'), ApiCostInfo.cost),
                            else_=0
                        )
                    ).label('ty_jh_total_cost'),  # 计算天眼查聚合开头的调用总费用
                    func.sum(
                        case(
                            (ApiCallInfo.app_call_id.like('ID_%'), 1),
                            else_=0
                        )
                    ).label('id_calls'),  # 计算小程序开头的调用次数
                    func.sum(
                        case(
                            (ApiCallInfo.app_call_id.like('ID_%'), ApiCostInfo.cost),
                            else_=0
                        )
                    ).label('id_total_cost'),  # 计算小程序开头的调用总费用
                    func.sum(
                        case(
                            (ApiCallInfo.app_call_id.like('RPA_%'), 1),
                            else_=0
                        )
                    ).label('rpa_calls'),  # 计算RPC开头的调用次数
                    func.sum(
                        case(
                            (ApiCallInfo.app_call_id.like('RPA_%'), ApiCostInfo.cost),
                            else_=0
                        )
                    ).label('rpa_total_cost'),  # 计算 RPC开头的调用总费用
                )
                .select_from(ApiCallInfo)
                .join(ApiCostInfo, ApiCallInfo.app_call_id == ApiCostInfo.app_call_id)
                .join(AppUser, ApiCallInfo.user_id == AppUser.id)
                .where(
                    AppUser.phonenumber == model.phone_number if model.phone_number is not None else True
                )
                .group_by(
                    AppUser.phonenumber
                )
                .order_by(AppUser.phonenumber.desc())
            )
        else:
            user_query = (
                select(
                    ApiCallInfo.user_id,
                    ApiCostInfo.url_name,
                    AppUser.phonenumber,
                    ApiCallInfo.company_code,
                    ApiCallInfo.url,
                    func.sum(ApiCostInfo.cost).label('total_costs'),  # 计算用户调用总费用
                    func.count(ApiCallInfo.id).label('total_call_counts'),  # 计算用户的总调用次数
                )
                .select_from(ApiCallInfo)
                .join(ApiCostInfo, ApiCallInfo.app_call_id == ApiCostInfo.app_call_id)
                .join(AppUser, ApiCallInfo.user_id == AppUser.id)
                .where(
                    ApiCallInfo.user_id == model.user_id if model.user_id is not None else True,
                    ApiCostInfo.url_name == model.url_name if model.url_name is not None else True,
                    AppUser.phonenumber == model.phone_number if model.phone_number is not None else True
                )
                .group_by(
                    ApiCostInfo.url_name,
                    ApiCallInfo.user_id,
                    ApiCallInfo.company_code,
                    ApiCallInfo.url,
                    AppUser.phonenumber
                )
                .order_by(AppUser.phonenumber.desc())
            )

        return await PageUtil.paginate(
            query_db,
            user_query,
            model.page_num,
            model.page_size,
            is_page
        )

    @classmethod
    async def get_api_call_cost_sum(cls, query_db):
        try:
            # 执行查询并获取结果
            result = await query_db.execute(
                select(
                    func.sum(ApiCostInfo.cost).label('total_costs'),  # 计算用户调用总费用
                    func.count(ApiCallInfo.id).label('total_call_counts'),  # 计算用户的总调用次数
                    func.sum(
                        case(
                            (ApiCallInfo.app_call_id.like('TY_%'), 1),
                            else_=0
                        )
                    ).label('ty_calls'),  # 计算天眼查开头的调用次数
                    func.sum(
                        case(
                            (ApiCallInfo.app_call_id.like('TY_%'), ApiCostInfo.cost),
                            else_=0
                        )
                    ).label('ty_total_cost'),  # 计算天眼查开头的调用总费用
                    func.sum(
                        case(
                            (ApiCallInfo.app_call_id.like('JH_%'), 1),
                            else_=0
                        )
                    ).label('ty_jh_calls'),  # 计算天眼查开头的聚合接口调用次数
                    func.sum(
                        case(
                            (ApiCallInfo.app_call_id.like('JH_%'), ApiCostInfo.cost),
                            else_=0
                        )
                    ).label('ty_jh_total_cost'),  # 计算天眼查聚合开头的调用总费用
                    func.sum(
                        case(
                            (ApiCallInfo.app_call_id.like('ID_%'), 1),
                            else_=0
                        )
                    ).label('id_calls'),  # 计算小程序开头的调用次数
                    func.sum(
                        case(
                            (ApiCallInfo.app_call_id.like('ID_%'), ApiCostInfo.cost),
                            else_=0
                        )
                    ).label('id_total_cost'),  # 计算小程序开头的调用总费用
                    func.sum(
                        case(
                            (ApiCallInfo.app_call_id.like('RPA_%'), 1),
                            else_=0
                        )
                    ).label('rpa_calls'),  # 计算RPC开头的调用次数
                    func.sum(
                        case(
                            (ApiCallInfo.app_call_id.like('RPA_%'), ApiCostInfo.cost),
                            else_=0
                        )
                    ).label('rpa_total_cost'),  # 计算 RPC开头的调用总费用

                )
                .select_from(ApiCallInfo)
                .join(ApiCostInfo, ApiCallInfo.app_call_id == ApiCostInfo.app_call_id)
                .join(AppUser, ApiCallInfo.user_id == AppUser.id)
            )

            # 获取第一行数据
            row = result.one_or_none()

            # 如果有数据，返回计算结果；否则返回默认值
            if row:
                return {
                    'total_costs': row.total_costs or 0,  # 处理可能的 None 值
                    'total_call_counts': row.total_call_counts or 0,
                    'ty_calls': row.ty_calls or 0,
                    'ty_total_cost': row.ty_total_cost or 0,
                    'ty_jh_calls': row.ty_jh_calls or 0,
                    'ty_jh_total_cost': row.ty_jh_total_cost or 0,
                    'id_calls': row.id_calls or 0,
                    'id_total_cost': row.id_total_cost or 0,
                    'rpa_calls': row.rpa_calls or 0,
                    'rpa_total_cost': row.rpa_total_cost or 0,
                }
            else:
                return {
                    'total_costs': 0,
                    'total_call_counts': 0,
                    'ty_calls': 0,
                    'ty_total_cost': 0,
                    'ty_jh_calls': 0,
                    'ty_jh_total_cost': 0,
                    'id_calls': 0,
                    'id_total_cost': 0,
                    'rpa_calls': 0,
                    'rpa_total_cost': 0,
                }  # 默认返回值

        except Exception as e:
            logger.error(f"Error in get_api_call_cost_sum: {str(e)}")
            return {
                'total_costs': 0,
                'total_call_counts': 0,
                'ty_calls': 0,
                'ty_total_cost': 0,
                'ty_jh_calls': 0,
                'ty_jh_total_cost': 0,
                'id_calls': 0,
                'id_total_cost': 0,
                'rpa_calls': 0,
                'rpa_total_cost': 0,
            }  # 异常情况下的默认返回值

    @classmethod
    async def get_report_retry_by_id(cls, db: AsyncSession, report_id: str) -> AppReportRetry | None:
        return (
            await db.execute(
                select(AppReportRetry)
                .where(
                    AppReportRetry.report_id == report_id,
                ).limit(1)
            )
        ).scalars().first()

    @classmethod
    async def get_api_call_money(cls, query_db):
        try:
            # 执行查询并获取结果
            today_start = datetime.now().replace(hour=1, minute=30, second=0, microsecond=0)
            today_end = datetime.now().replace(hour=23, minute=59, second=59, microsecond=999999)
            result = await query_db.execute(
                select(
                    func.sum(
                        case(
                            (and_(
                                ApiCallInfo.app_call_id.like('TY_%'),
                                ApiCallInfo.call_time >= today_start,
                                ApiCallInfo.call_time <= today_end
                            ), 1),  # 返回 1 表示调用次数
                            else_=0
                        )
                    ).label('ty_calls'),  # 天眼查常规接口调用次数
                    func.sum(
                        case(
                            (and_(
                                ApiCallInfo.app_call_id.like('JH_%'),
                                ApiCallInfo.call_time >= today_start,
                                ApiCallInfo.call_time <= today_end
                            ), 1),  # 返回 1 表示调用次数
                            else_=0
                        )
                    ).label('ty_026_calls'),  # 天眼查组合接口调用次数
                    func.sum(
                        case(
                            (ApiCallInfo.app_call_id.like('ID_%'), ApiCostInfo.cost),
                            else_=0
                        )
                    ).label('id_total_cost'),  # 计算小程序开头的调用总费用
                    func.sum(
                        case(
                            (ApiCallInfo.app_call_id.like('RPA_%'), ApiCostInfo.cost),
                            else_=0
                        )
                    ).label('rpa_total_cost'),  # 计算 RPA开头的调用总费用

                )
                .select_from(ApiCallInfo)
                .join(ApiCostInfo, ApiCallInfo.app_call_id == ApiCostInfo.app_call_id)
                .join(AppUser, ApiCallInfo.user_id == AppUser.id)
            )

            # 获取第一行数据
            row = result.one_or_none()

            # 如果有数据，返回计算结果；否则返回默认值
            if row:
                return {
                    'ty_calls': row.ty_calls or 0,
                    'ty_026_calls': row.ty_026_calls or 0,
                    'id_total_cost': row.id_total_cost or 0,
                    'rpa_total_cost': row.rpa_total_cost or 0,
                }
            else:
                return {
                    'ty_calls': 0,
                    'ty_026_calls': 0,
                    'id_total_cost': 0,
                    'rpa_total_cost': 0,
                }  # 默认返回值

        except Exception as e:
            logger.error(f"Error in get_api_call_cost_sum: {str(e)}")
            return {
                'ty_calls': 0,
                'ty_026_calls': 0,
                'id_total_cost': 0,
                'rpa_total_cost': 0,
            }  # 异常情况下的默认返回值

    # 消耗速率
    @classmethod
    async def get_api_call_daysOrHour_money(cls, query_db, hours: int = None):
        try:
            # 计算时间范围

            end_date = datetime.now()
            start_date = end_date - timedelta(hours=hours)

            # 执行查询并获取结果
            result = await AppCompanyDao.get_call_cost_sum(query_db, start_date, end_date)

            # 获取第一行数据
            row = result.one_or_none()

            # 如果有数据，返回计算结果；否则返回默认值
            if row:
                return {
                    'ty_calls': row.ty_calls or 0,
                    'ty_026_calls': row.ty_026_calls or 0,
                    'id_total_cost': row.id_total_cost or 0,
                    'rpa_total_cost': row.rpa_total_cost or 0,
                }
            else:
                return {
                    'ty_calls': 0,
                    'ty_026_calls': 0,
                    'id_total_cost': 0,
                    'rpa_total_cost': 0,
                }  # 默认返回值

        except Exception as e:
            logger.error(f"Error in get_api_call_cost_sum: {str(e)}")
            return {
                'ty_calls': 0,
                'ty_026_calls': 0,
                'id_total_cost': 0,
                'rpa_total_cost': 0,
            }  # 异常情况下的默认返回值

    @classmethod
    async def get_call_cost_sum(cls, query_db, start_date, end_date):
        return await query_db.execute(
            select(
                func.sum(
                    case(
                        (and_(
                            ApiCallInfo.app_call_id.like('TY_%'),
                            ApiCallInfo.call_time >= start_date,
                            ApiCallInfo.call_time < end_date
                        ), 1),
                        else_=0
                    )
                ).label('ty_calls'),  # 天眼查常规接口调用次数（不含TY_026）
                func.sum(
                    case(
                        (and_(
                            ApiCallInfo.app_call_id.like('JH_%'),
                            ApiCallInfo.call_time >= start_date,
                            ApiCallInfo.call_time < end_date
                        ), 1),  # 直接传递条件元组
                        else_=0
                    )
                ).label('ty_026_calls'),  # 天眼查组合接口调用次数（仅统计TY_026）
                func.sum(
                    case(
                        (and_(
                            ApiCallInfo.app_call_id.like('ID_%'),
                            ApiCallInfo.call_time >= start_date,
                            ApiCallInfo.call_time < end_date
                        ), ApiCostInfo.cost),
                        else_=0
                    )
                ).label('id_total_cost'),  # 计算小程序开头的调用总费用
                func.sum(
                    case(
                        (and_(
                            ApiCallInfo.app_call_id.like('RPA_%'),
                            ApiCallInfo.call_time >= start_date,
                            ApiCallInfo.call_time < end_date
                        ), ApiCostInfo.cost),
                        else_=0
                    )
                ).label('rpa_total_cost'),  # 计算 RPA开头的调用总费用

            )
            .select_from(ApiCallInfo)
            .join(ApiCostInfo, ApiCallInfo.app_call_id == ApiCostInfo.app_call_id)
            .join(AppUser, ApiCallInfo.user_id == AppUser.id)
        )

    # - 短时间内（10 分钟）某个接口高频调用（如超过 100 次）
    @classmethod
    async def get_high_frequency_hour_calls(cls, query_db: AsyncSession, time_threshold: int = 10,
                                            call_threshold: int = 100):
        try:
            # 计算时间范围
            end_date = datetime.now()
            start_date = end_date - timedelta(minutes=time_threshold)

            # 执行查询并获取结果
            result = await query_db.execute(
                select(
                    ApiCallInfo.user_id,
                    ApiCallInfo.app_call_id,
                    ApiCostInfo.url_name,
                    func.count(ApiCallInfo.id).label('total_calls'),
                )
                .select_from(ApiCallInfo)
                .join(ApiCostInfo, ApiCallInfo.app_call_id == ApiCostInfo.app_call_id)  # 添加 join 语句
                .where(
                    ApiCallInfo.call_time >= start_date,
                    ApiCallInfo.call_time < end_date,
                )
                .group_by(ApiCallInfo.user_id, ApiCostInfo.url_name, ApiCallInfo.app_call_id)  # 使用 url_name 进行分组
                .having(func.count(ApiCallInfo.id) > call_threshold)
            )

            # 获取所有符合条件的记录
            rows = result.all()

            return rows

        except Exception as e:
            logger.error(f"Error in get_high_frequency_calls: {str(e)}")
            return []

    @classmethod
    async def get_api_interface_money_fields(cls, query_db):
        """
        查询 ApiInterfaceMoney 表中的特定字段并返回这些字段的值
        """
        try:
            # 查询表中的第一条记录
            result = (
                await query_db.execute(
                    select(ApiInterfaceMoney).limit(1)
                )
            ).scalar_one_or_none()

            return result

        except Exception as e:
            logger.exception(f"Error querying ApiInterfaceMoney fields: {str(e)}")
            return None

    @classmethod
    async def insert_tax_no(cls, query_db: AsyncSession, user_id: str, company_id: str, orderNo: str, tax: str):
        """
        插入或更新 tax_no 到 AppAuthSuccessReport 表
        """
        try:
            # 检查是否已存在记录
            existing_record = await cls.select_tax_no(query_db, orderNo, company_id)

            now = datetime.now()
            if existing_record:
                # 如果存在，则更新 tax_no
                existing_record.tax_no = tax
                existing_record.create_time = now
                existing_record.expires_at = now + timedelta(days=15)
                query_db.add(existing_record)
            else:
                # 如果不存在，则插入新记录
                new_record = AppAuthSuccessReport(
                    id=get_uuid(),
                    user_id=user_id,
                    company_id=company_id,
                    report_id=orderNo,
                    tax_no=tax
                )
                query_db.add(new_record)
        except Exception as e:
            await query_db.rollback()
            logger.exception(f"插入或更新 tax_no 失败: {e}")
            raise e

    @classmethod
    async def select_tax_no(cls, query_db: AsyncSession, orderNo: str, company_id: str) -> str | None:
        """
        根据 orderNo 查询 tax_no
        """
        result = await query_db.execute(
            select(AppAuthSuccessReport.tax_no)
            .where(
                AppAuthSuccessReport.report_id == orderNo,
                AppAuthSuccessReport.company_id == company_id
            )
            .order_by(AppAuthSuccessReport.created_at.desc())
            .limit(1)
        )
        return result.scalars().first()

    @classmethod
    async def count_report_by_user_id(cls, query_db: AsyncSession, user_id: str, date_start: datetime,
                                      date_end: datetime = None):
        return (await query_db.execute(
            select(func.count(func.distinct(AppReport.company_id)))
            .where(
                AppReport.user_id == user_id,
                AppReport.create_time >= date_start,
                AppReport.type == 1,
                (AppReport.create_time <= date_end) if date_end else True
            )
        )).scalar() or 0

    @classmethod
    async def list_report_by_session_id(cls, db: AsyncSession, session_id: str) -> [AppReport]:
        return (await db.execute(
            select(AppReport)
            .where(
                AppReport.session_id == session_id
            )
        )).scalars().all()

    @classmethod
    async def select_orderNo(cls, query_db: AsyncSession, company_id: str) -> AppAuthSuccessReport | None:
        """
        根据 company_id 查询 order_no，取创建时间最新的那条有效报告（未过期）
        """
        now = datetime.now()
        result = await query_db.execute(
            select(AppAuthSuccessReport)
            .where(
                AppAuthSuccessReport.company_id == company_id,
                AppAuthSuccessReport.expiry_at > now
            )
            .order_by(AppAuthSuccessReport.created_at.desc())
            .limit(1)
        )
        return result.scalars().first()

    @classmethod
    async def find_user_company_cost(
            cls, query_db: AsyncSession, user_id: str, company_id: str, report_type: int,
            days_before: int = 15):
        """
        此人此公司最近15天的扣费的报告数量
        """
        return (await query_db.execute(
            select(func.count(1)).where(
                AppReport.user_id == user_id,
                AppReport.company_id == company_id,
                AppReport.type == report_type,
                AppReport.cost_report_count == 1,
                AppReport.create_time >= datetime.now() - timedelta(days=days_before)
            )
        )).scalar() or 0

    # #读取报告列表-仅保存必要信息，剔除报告详情内容
    # @classmethod
    # async def query_report(
    #         cls, db: AsyncSession, model: AppReportQueryModel, is_page: bool = False
    # ) -> PageRespModel[AppReportAuthResultModel]:
    #     grouped_auth_request = (
    #         select(
    #             AppReportAuthRequest.report_id,
    #             func.max(AppReportAuthRequest.status).label('request_auth_status')
    #         )
    #         .group_by(AppReportAuthRequest.report_id)
    #         .subquery('grouped_auth')  # 显式指定子查询别名
    #     )
    #     query = select(
    #         # AppReport, 
    #         AppReport.id,
    #         AppReport.user_id,
    #         AppReport.session_id,
    #         AppReport.company_id,
    #         AppReport.type,
    #         AppReport.create_time,  # 如果需要排序，可以保留
    #         AppReport.status,       # 如果需要状态过滤，可以保留
    #         func.coalesce(grouped_auth_request.c.request_auth_status, 0).label('request_auth_status')
    #     ).join(
    #         grouped_auth_request,
    #         AppReport.id == grouped_auth_request.c.report_id,
    #         isouter=True
    #     ).where(
    #         AppReport.user_id == model.user_id if model.user_id else True,
    #         AppReport.session_id == model.session_id if model.session_id is not None else True,
    #         AppReport.company_id == model.company_id if model.company_id else True,
    #         AppReport.id == model.report_id if model.report_id else True,
    #         AppReport.type == model.type if model.type is not None else True,
    #     ).order_by(AppReport.create_time.desc())

    #     def row_callback(result):
    #         return [
    #             AppReportAuthResultModel.model_construct(
    #                 id=x[0],          # AppReport.id
    #                 user_id=x[1],     # AppReport.user_id
    #                 session_id=x[2],  # AppReport.session_id
    #                 company_id=x[3],  # AppReport.company_id
    #                 type=x[4],        # AppReport.type
    #                 create_time=x[5], # AppReport.create_time
    #                 status=x[6],      # AppReport.status
    #                 auth_request_status=x[7]  # request_auth_status (from subquery)
    #             )
    #             for x in result
    #         ]

    #     return await PageUtil.paginate(db, query, model.page_num, model.page_size, is_page, row_callback=row_callback)

    # 备-读取报告列表-包含报告列表及各报告具体详情内容
    @classmethod
    async def query_report(
            cls, db: AsyncSession, model: AppReportQueryModel, is_page: bool = False, query_list: bool = False
    ) -> PageRespModel[AppReportAuthResultModel]:
        grouped_auth_request = (
            select(
                AppReportAuthRequest.report_id,
                func.max(AppReportAuthRequest.status).label('request_auth_status')
            )
            .group_by(AppReportAuthRequest.report_id)
            .subquery('grouped_auth')  # 显式指定子查询别名
        )

        if query_list:
            query = select(
                AppReport,
                func.coalesce(grouped_auth_request.c.request_auth_status, 0).label('request_auth_status'),
                AppReport.company_info['basicInfo']
            ).options(
                defer(AppReport.company_info)
            ).join(
                grouped_auth_request,
                AppReport.id == grouped_auth_request.c.report_id,
                isouter=True
            ).where(
                AppReport.user_id == model.user_id if model.user_id else True,
                AppReport.session_id == model.session_id if model.session_id is not None else True,
                AppReport.company_id == model.company_id if model.company_id else True,
                AppReport.id == model.report_id if model.report_id else True,
                AppReport.type == model.type if model.type is not None else True,
            ).order_by(AppReport.create_time.desc())
        else:
            query = select(
                AppReport, func.coalesce(grouped_auth_request.c.request_auth_status, 0).label('request_auth_status')
            ).join(
                grouped_auth_request,
                AppReport.id == grouped_auth_request.c.report_id,
                isouter=True
            ).where(
                AppReport.user_id == model.user_id if model.user_id else True,
                AppReport.session_id == model.session_id if model.session_id is not None else True,
                AppReport.company_id == model.company_id if model.company_id else True,
                AppReport.id == model.report_id if model.report_id else True,
                AppReport.type == model.type if model.type is not None else True,
            ).order_by(AppReport.create_time.desc())

        def row_callback(result):
            if query_list:
                return [AppReportAuthResultSimpleModel.model_construct(**x[0].__dict__, auth_request_status=x[1],
                                                                       company_info={"basicInfo": x[2]}) for x in
                        result]
            else:
                return [AppReportAuthResultModel.model_construct(**x[0].__dict__, auth_request_status=x[1]) for x in
                        result]

        return await PageUtil.paginate(db, query, model.page_num, model.page_size, is_page, row_callback=row_callback)

    @classmethod
    async def query_report_state(
            cls, db: AsyncSession, report_id: str
    ):
        grouped_auth_request = (
            select(
                AppReportAuthRequest.report_id,
                func.max(AppReportAuthRequest.status).label('request_auth_status')
            )
            .group_by(AppReportAuthRequest.report_id)
            .subquery('grouped_auth')  # 显式指定子查询别名
        )

        query = select(
            AppReport,
            func.coalesce(grouped_auth_request.c.request_auth_status, 0).label('request_auth_status'),
        ).options(
            defer(AppReport.company_info),
            defer(AppReport.extend)
        ).join(
            grouped_auth_request,
            AppReport.id == grouped_auth_request.c.report_id,
            isouter=True
        ).where(
            AppReport.id == report_id,
        )

        def row_callback(result):
            return [AppReportAuthResultModel.model_construct(**x[0].__dict__, auth_request_status=x[1]) for x in result]

        return await PageUtil.paginate(db, query, 1, 1, False, row_callback=row_callback)

    @classmethod
    async def query_report_state_By_SessionIdUserIdAndCompanyId(
            cls, db: AsyncSession, session_id: str, user_id: str, type: int
    ):
        stmt = (
            select(
                AppCompany.company_name,
                AppReport.status,
                func.count().label('count')  # 使用 count() 进行计数
            )
            .select_from(AppReport)  # 主表是 AppReport
            .outerjoin(AppCompany, AppReport.company_id == AppCompany.id)  # 左连接公司表
            .where(
                AppReport.user_id == user_id,
                AppReport.session_id == session_id,
                AppReport.type == type if type is not None else True
            )
            .group_by(AppCompany.company_name, AppReport.status)  # 按公司名和状态分组
        )

        # 执行查询
        result = await db.execute(stmt)
        return result.all()  # 返回所有结果，每个元素是 (company_name, status, count) 元组

    @classmethod
    async def auth_to_user(cls, query_db: AsyncSession, user: AppUserModel, model: AuthRequestResultModel):
        await query_db.execute(
            update(
                AppReportAuthRequest
            ).where(
                AppReportAuthRequest.id.in_(model.id),
                AppReportAuthRequest.user_id == user.id,
                AppReportAuthRequest.status == 1
            ).values(
                status=model.result
            )
        )

    @classmethod
    async def update_msg_auth_state(cls, query_db: AsyncSession, model: AuthRequestResultModel):
        """
        更新授权消息中的状态值
        """
        message_ids = model.message_ids if model.message_ids else []
        await query_db.execute(
            update(
                AppChatMessage
            ).where(
                AppChatMessage.id.in_(message_ids),
                AppChatMessage.message_type == "REPORT_AUTH"
            ).values(
                message=func.jsonb_set(
                    func.cast(AppChatMessage.message, JSONB),  # 转为 JSONB
                    array(['content', 'authState']),  # 路径：文本数组（关键修复）
                    func.to_jsonb(model.result),  # 新值转为 JSONB
                    True  # create_missing=True
                ).cast(JSON)  # 转回原字段类型（若原字段是 JSON）
            )
        )

    @classmethod
    async def create_auth_request(cls, query_db: AsyncSession, request_user_id: int, report_id: str) -> str:
        app_report = await  cls.get_report_by_id(query_db, report_id)
        AssertUtil.true_service(app_report is not None, "报告不存在")
        app_report_auth_request = (await query_db.execute(
            select(AppReportAuthRequest).where(
                AppReportAuthRequest.report_id == report_id,
                AppReportAuthRequest.status == 2
            )
        )).scalar_one_or_none()
        AssertUtil.true_service(app_report_auth_request is None, "报告已授权")
        # 更新所有授权中的报告状态为已过期
        await query_db.execute(
            update(AppReportAuthRequest).where(
                AppReportAuthRequest.report_id == report_id,
                AppReportAuthRequest.status == 1
            ).values(
                status=-1
            )
        )
        insert_id = get_uuid()
        # 插入授权请求记录
        await query_db.execute(
            insert(AppReportAuthRequest).values(
                id=insert_id,
                report_id=report_id,
                user_id=app_report.user_id,
                auth_user_id=request_user_id,
                status=1,
                create_time=datetime.now(),
                update_time=datetime.now()
            )
        )
        return insert_id

    @classmethod
    async def query_auth_request_by_ids(cls, query_db: AsyncSession, user_id: str, auth_request_ids: list[str]):
        return (
            await query_db.execute(
                select(
                    AppReportAuthRequest
                ).where(
                    AppReportAuthRequest.id.in_(auth_request_ids),
                    AppReportAuthRequest.user_id == user_id
                )
            )
        ).scalars().all()

    @classmethod
    async def query_report_process_stateByUserId(
            cls, db: AsyncSession, user_id: str
    ):
        grouped_auth_request = (
            select(
                AppReportAuthRequest.report_id,
                func.max(AppReportAuthRequest.status).label('request_auth_status')
            )
            .group_by(AppReportAuthRequest.report_id)
            .subquery('grouped_auth')  # 显式指定子查询别名
        )

        query = select(
            AppReport
        ).options(
            defer(AppReport.company_info),
            defer(AppReport.extend)
        ).join(
            grouped_auth_request,
            AppReport.id == grouped_auth_request.c.report_id,
            isouter=True
        ).where(
            AppReport.user_id == user_id,

        )

        def row_callback(result):
            return [AppReportProcessStatusModel.model_construct(report_id=getattr(x, 'id', None),
                                                                progress_status=getattr(x, 'progress_status', None),
                                                                report_status=getattr(x, 'status', None)
                                                                ) for x in result]

        return await PageUtil.paginate(db, query, 1, 1, False, row_callback=row_callback)
