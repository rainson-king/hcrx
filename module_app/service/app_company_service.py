import json
import os
from datetime import datetime
from typing import List

import requests
from sqlalchemy.ext.asyncio import AsyncSession

from config.env import WeiFengQiConfig
from exceptions.exception import ServiceException
from module_admin.entity.vo.user_vo import UserModel
from module_app.dao.app_company_dao import AppCompanyDao
from module_app.entity.do.app_company_do import AppCompany, AppReport, AppReportRetry
from module_app.entity.vo.app_company_vo import AppCompanyModel, AppReportCreateModel, AppReportModel, \
    AppReportCountBaseModel, AppReportQueryModel, AuthRequestResultModel
from module_app.entity.vo.app_company_vo import AppReportNodeUpdateModel
from module_app.entity.vo.app_user_vo import AppUserModel
from module_app.service.app_business_detail_service import AppBusinessDetailsService
from module_app.service.app_license_service import AssertUtil
from module_app.service.app_user_service import AppUserService
from module_app.service.node_service import notify_report_authorized, notify_report_authorized_other_report
from module_tool.util.retry_util import cls_retry
from utils.common_util import get_uuid
from utils.log_util import logger
from utils.wfq_util import WfqUtil


class AppCompanyService:

    @classmethod
    async def create(
            cls,
            query_db: AsyncSession,
            model: AppCompanyModel,
            user_id: str
    ) -> AppCompany:
        try:
            app_company = None
            if model.id:
                app_company = await AppCompanyDao.get_by_id(query_db, model.id)
                if not app_company:
                    raise ServiceException(message="企业不存在,id:" + model.id)
            else:
                if not model.company_name or not model.company_code:
                    raise ServiceException(message="当ID为空时,企业名称和企业信用代码不能为空")
                app_company = await AppCompanyDao.get_appCompany_by_code(query_db, model.company_code)
            if not app_company:
                app_company = await AppCompanyDao.create(
                    query_db,
                    user_id=user_id,
                    company_code=model.company_code,
                    company_name=model.company_name
                )
            company_id = app_company.id
            if not await cls.check_user_company(query_db, user_id, company_id):
                await AppCompanyDao.add_user_company(query_db, user_id, app_company.id)
            await query_db.commit()
            return await AppCompanyDao.get_by_id(query_db, company_id)
        except Exception as e:
            logger.exception(f"创建用户企业失败:{model.company_name}")
            await query_db.rollback()
            raise ServiceException(message=f"创建用户企业失败:{model.company_name}")

    @classmethod
    async def check_user_company(cls, db: AsyncSession, user_id, company_id):
        return await AppCompanyDao.get_by_user_id_and_company_id(db, user_id, company_id) is not None

    @classmethod
    async def user_company_list(cls, db: AsyncSession, user_id: str, authorized: bool = None):
        return await AppCompanyDao.user_company_list(db, user_id, authorized)

    @classmethod
    async def find_user_company_cost(cls, query_db: AsyncSession, user_id: str, company_id: str, report_type: int):
        """
        查询用户和企业在15日内是否有扣次数的报告,
        """
        return await AppCompanyDao.find_user_company_cost(query_db, user_id, company_id, report_type)

    @classmethod
    async def create_report(
            cls,
            query_db: AsyncSession,
            model: AppReportCreateModel,
            user_id: str
    ) -> AppReportModel:
        """
        生成报告,用户剩余报告次数必须大于0,如果找到用户历史15天内的付费报告那么此次不扣减次数
        """
        from module_app.service.app_chat_service import AppChatService
        AssertUtil.true_service(model.session_id or model.message_id, "会话ID和消息ID不能同时为空")
        not_business_report = model.type == 0
        not_finalEight_company_report = model.type in [2, 3, 4, 5, 6, 7, 8, 9]
        try:
            # 记录融资服务报告(type=7)及八大报告流程关键参数
            try:
                logger.info(f"[AppCompanyService.create_report] 入参: type={model.type}, user_id={user_id}, "
                            f"session_id={model.session_id}, message_id={model.message_id}, "
                            f"is_final_eight={not_finalEight_company_report}")
            except Exception:
                logger.exception("[AppCompanyService.create_report] 入参日志记录异常")
            app_user = await AppUserService.get_by_id(query_db, user_id)
            if not_business_report:
                # 融资报告判断次数
                AssertUtil.true_service(app_user.report_count > 0, "用户可用报告数量不足")
            elif not_finalEight_company_report:
                # 8大报告判断次数
                AssertUtil.true_service(app_user.other_report_count > 0, "用户可用报告数量不足")
            else:
                AssertUtil.true_service(app_user.business_report_count > 0, "用户可用报告数量不足")

            user_origin = await AppUserService.get_origin_by_phone(query_db, app_user.phonenumber)
            if model.message_id:
                app_message = await AppChatService.get_message_model_by_id(query_db, model.message_id)
                AssertUtil.true_service(app_message, "消息不存在")
                if model.session_id:
                    AssertUtil.true_service(app_message.session_id == model.session_id, "会话不匹配")
                app_session = await AppChatService.get_session_model_by_id(query_db, app_message.session_id)
            else:
                app_session = await AppChatService.get_session_model_by_id(query_db, model.session_id)
            AssertUtil.true_service(app_session, "会话不存在")
            AssertUtil.true_service(app_session.user_id == user_id, "用户不匹配")
            # 查找用户15天内的扣减次数的报告,如果找到那么此次不扣减次数
            use_report_count = await cls.find_user_company_cost(query_db, user_id, app_session.company_id, model.type)
            use_report_count = int(use_report_count) == 0
            logger.debug(f"[AppCompanyService.create_report] use_report_count={use_report_count}, "
                         f"company_id={app_session.company_id}")
            if use_report_count:
                if not_business_report:
                    # 更新用户的可用报告数量
                    app_user.report_count -= 1
                    # 更新手机号的已用报告数量
                    user_origin.used_report_count += 1
                elif not_finalEight_company_report:
                    app_user.other_report_count -= 1
                else:
                    app_user.business_report_count -= 1
            user_ids = app_user.id
            app_company = await AppCompanyDao.get_by_id(query_db, app_session.company_id)
            _, authid = await AppBusinessDetailsService.get_or_fetch_data_auth_anAuth(
                query_db=query_db,
                companyCode=app_company.company_code,
                companyName=app_company.company_name,
                userId=user_id
            )
            report_id = model.id  # get_uuid()
            if not model.id:
                report_id = get_uuid()
            app_report = AppReport(**model.model_dump(exclude_unset=True))
            app_report.user_id = user_id
            app_report.authorized = 4 if authid and (not_business_report or not_finalEight_company_report) else 0
            app_report.notify_mask = 63 if authid and (not_business_report or not_finalEight_company_report) else 0
            app_report.company_id = app_session.company_id
            app_report.session_id = app_session.id
            app_report.create_time = datetime.now()
            app_report.type = model.type
            app_report.id = report_id
            app_report.status = model.status
            app_report.templateid = model.templateid
            app_report.progress_status = model.progress_status
            app_report.cost_report_count = 1 if use_report_count else 0
            await AppCompanyDao.create_report(query_db, app_report)
            try:
                logger.info(f"[AppCompanyService.create_report] 创建成功: report_id={report_id}, type={model.type}, "
                            f"authorized={app_report.authorized}, notify_mask={app_report.notify_mask}")
            except Exception:
                logger.exception("[AppCompanyService.create_report] 创建成功日志记录异常")
            await query_db.commit()
            return await cls.get_report_model_by_id_user_id(query_db, report_id, user_ids)
        except Exception as e:
            logger.exception("创建报告失败")
            await query_db.rollback()
            raise e

    @classmethod
    async def get_report_model_by_id_user_id(cls, query_db, report_id, user_ids):
        app_report = await AppCompanyDao.get_report_by_id(query_db, report_id)
        if app_report:
            if app_report.type == 1:
                # 工商报告
                app_report_dict = app_report.__dict__
                app_user = await AppUserService.get_by_id(query_db, app_report.user_id)
                app_report_dict['count'] = app_user.business_report_count
                return AppReportCountBaseModel.model_construct(**app_report_dict)
            else:
                # 融资报告 / 八大报告
                return AppReportModel.model_construct(**app_report.__dict__)
        return None

    @classmethod
    async def get_report_model_by_id(cls, query_db: AsyncSession, report_id: str):
        app_report = await AppCompanyDao.get_report_by_id(query_db, report_id)
        if app_report:
            return AppReportModel.model_construct(**app_report.__dict__)
        return None

    @classmethod
    async def count_report_by_user_id(cls, query_db: AsyncSession, user_id: str):
        today_zero = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
        return await AppCompanyDao.count_report_by_user_id(query_db, user_id, today_zero)

    @classmethod
    async def get_report_auth_url(cls, query_db: AsyncSession, report_id: str, user_id: str,
                                  callback_url: str = None, url_id: str = None, base_url: str = None) -> str:
        app_report = await AppCompanyDao.get_report_by_id(query_db, report_id)
        AssertUtil.true_service(app_report, "报告不存在")
        AssertUtil.true_service(app_report.user_id == user_id, "用户不匹配")
        AssertUtil.true_service(app_report.authorized <= 0, "报告已授权")
        app_company = await cls.get_company_by_id(query_db, app_report.company_id)
        AssertUtil.true_service(app_company, "系统错误,公司不存在")
        import os
        run_env = os.getenv("RUN_ENV", "")
        return WfqUtil.get_redirect_url(
            base_url=base_url,
            orderNo=run_env + app_report.id,
            company_name=app_company.company_name,
            cburl=callback_url,
            urlId=url_id
        )

    @classmethod
    async def report_authorize_status_callback(
            cls,
            query_db: AsyncSession,
            orderNo: str,
            user_feedback_state: str,
            **kwargs
    ):
        orderNo = orderNo.split(".")[1]
        # 更新报告授权状态
        AssertUtil.true_service(orderNo, "报告ID不能为空")
        app_report = await  AppCompanyDao.get_report_by_id(query_db, orderNo)
        AssertUtil.true_service(app_report, f"报告不存在,id:{orderNo}")
        AssertUtil.true_service(app_report.authorized == 0 or app_report.authorized == -1, f"报告已授权,id:{orderNo}")
        try:
            if user_feedback_state == "2":
                app_report.authorized = 1
                app_report.set_notify_mask("AUTH_SUCCESS")
            else:
                app_report.authorized = -1
            app_report.update_time = datetime.now()
            if app_report.remark is None:
                app_report.remark = ""
            app_report.remark = (json.dumps(kwargs) + "|" + app_report.remark)[:512]
            # 最长保留255位
            await query_db.commit()
        except:
            await query_db.rollback()
            logger.exception("[阿里云报警],处理[微风企]回调失败")

    @classmethod
    async def report_authorized(cls, query_db: AsyncSession, orderNo: str, **kwargs):
        """
        微风企通知数据拉取成功
        """
        orderNo = orderNo.split(".")[1]
        AssertUtil.true_service(orderNo, "报告ID不能为空")
        app_report = await AppCompanyDao.get_report_by_id(query_db, orderNo)
        AssertUtil.true_service(app_report, f"报告不存在,id:{orderNo}")
        company_id = app_report.company_id
        user_id = app_report.user_id
        try:
            logger.info(f"[report_authorized] report_id={orderNo}, type={app_report.type}, company_id={company_id}, "
                        f"user_id={user_id}, kwargs_keys={list(kwargs.keys())}")
        except Exception:
            logger.exception("[report_authorized] 日志记录异常")
        if app_report.authorized > 2:
            logger.info(f"重复通知:{orderNo}")
            return

        report_type = app_report.type
        tax = await AppCompanyDao.select_tax_no(query_db, orderNo, company_id)
        if not tax:
            tax = kwargs.get("tax_no", '')
            logger.info(f"[微风企]通知数据拉取成功,tax_No:{tax}")
            AssertUtil.true_service(tax, "tax_no为空")
            await (AppCompanyDao.
                   insert_tax_no(query_db, user_id, company_id, orderNo, tax))
        await cls.update_report_data_fetched(query_db, orderNo, kwargs)
        await AppCompanyDao.add_user_company_auth(query_db, user_id, company_id)
        await query_db.commit()
        if report_type not in [2, 3, 4, 5, 6, 7, 8, 9]:
            await cls.pull_wfq_data(query_db, orderNo, company_id, user_id)

    @classmethod
    @cls_retry(retry_times=10, retry_delay=10000)
    async def update_report_data_fetched(cls, query_db, order_no, kwargs: dict):
        app_reports = await AppCompanyDao.get_report_by_id(query_db, order_no)
        try:
            app_reports.authorized = 2
            app_reports.set_notify_mask("DATA_FETCHED")
            app_reports.authorized_time = datetime.now()
            if app_reports.remark is None:
                app_reports.remark = ""
            app_reports.remark = (json.dumps(kwargs) + "|" + app_reports.remark)[:512]
            await query_db.commit()
        except Exception as err:
            await query_db.rollback()
            logger.exception("[阿里云报警],处理[微风企]回调失败")
            raise err

    @classmethod
    async def pull_wfq_data(cls, query_db: AsyncSession, report_id: str, company_id: str, user_id: str):
        # 获取 company_code
        app_company = await cls.get_company_by_id(query_db, company_id)
        AssertUtil.true_service(app_company, f"公司不存在,id:{company_id}")
        app_report = await AppCompanyDao.get_report_by_id(query_db, report_id)
        AssertUtil.true_service(app_report, f"报告不存在,id:{report_id}")
        if app_report.has_notify_mask("DATA_PULLED"):
            return
        company_code = app_company.company_code

        tax = await AppCompanyDao.select_tax_no(query_db, report_id, company_id)
        AssertUtil.true_service(tax, f"tax_no不存在,orderNo:{report_id}")
        try:
            run_env = os.getenv("RUN_ENV", "")
            await AppBusinessDetailsService.get_or_fetch_data_auth_anAuth(
                query_db=query_db,
                companyCode=company_code,
                orderNo=run_env + report_id,
                userId=user_id,
                taxNo=tax,
            )
            app_report = await AppCompanyDao.get_report_by_id(query_db, report_id)
            app_report.authorized = 3
            app_report.set_notify_mask("DATA_PULLED")
            await query_db.commit()
            # 通知node端生成报告
            await cls.notify_node_server_single(query_db, report_id=report_id, company_code=company_code)
        except:
            await query_db.rollback()
            logger.exception(f"拉取数据失败, company_id: {company_code},orderNo:{report_id}")

    @classmethod
    async def repull_wfq_data(cls, db: AsyncSession, *args, **kwargs):
        reports = await AppCompanyDao.query_pull_fail_report(db)
        logger.info(f"定时拉取微风企数据:size{len(reports)}")
        for x in reports:
            if x[3] is None or x[3] < 20:
                # 小于20 的继续重试 等于20的只改成21 认为重试失败了
                await cls.pull_wfq_data(db, x[0], x[1], x[2])
            await cls.increase_count(db, report_id=x[0], report_type="data")

    @classmethod
    @cls_retry(retry_times=5, retry_delay=30000)
    async def weifengqi_report_generated(cls, query_db: AsyncSession, orderNo: str, **kwargs):
        orderNo = orderNo.split(".")[1]
        AssertUtil.true_service(orderNo, "报告ID不能为空")
        app_report = await AppCompanyDao.get_report_by_id(query_db, orderNo)
        AssertUtil.true_service(app_report, f"报告不存在,id:{orderNo}")
        company_id = app_report.company_id
        if app_report.has_notify_mask("REPORT_PULLED"):
            return
        user_id = app_report.user_id
        report_type = app_report.type
        try:
            app_report.set_notify_mask("REPORT_GENERATED")
            await query_db.commit()
        except Exception as err:
            await query_db.rollback()
            logger.exception("[阿里云报警],处理[微风企]回调失败")
            raise err
        app_company = await cls.get_company_by_id(query_db, company_id)
        if not app_company:
            logger.error(f"公司不存在, company_id: {company_id}")
            raise ServiceException(message=f"公司不存在, company_id: {company_id}")
        if report_type != 0:
            await cls.pull_report_generated(query_db, orderNo, company_id, app_company.company_code, user_id)

    @classmethod
    async def pull_report_generated(cls, query_db: AsyncSession, report_id: str, company_id: str, company_code: str,
                                    user_id: str):
        try:
            run_env = os.getenv("RUN_ENV", "")
            app_report = await AppCompanyDao.get_report_by_id(query_db, report_id)
            report_type = app_report.type
            report_Id = app_report.id
            logger.info(
                f"[pull_report_generated] 开始: report_id={report_id}, type={report_type}, company_id={company_id}, "
                f"company_code={company_code}, user_id={user_id}")
            if report_type != 0:
                await AppBusinessDetailsService.get_report_by_OrderNo_split_reportType(
                    query_db=query_db,
                    companyId=company_id,
                    companyCode=company_code,
                    orderNo=run_env + report_id,
                    userId=user_id)
                app_reports = await AppCompanyDao.get_report_by_id(query_db, report_Id)
                app_reports.authorized = 3
                app_reports.set_notify_mask("REPORT_PULLED")
                app_reports_id = app_reports.id
                await query_db.commit()
                logger.info(
                    f"[pull_report_generated] 拉取成功, 准备通知Node: report_id={app_reports_id}, type={report_type}")
                await cls.notify_node_generate_financing_other_report(query_db, report_id=app_reports_id,
                                                                      company_code=company_code)
        except:
            logger.exception(f"拉取数据失败, company_id: {company_id},orderNo:{report_id}")
            await query_db.rollback()

    @classmethod
    async def repull_report_generated(cls, db: AsyncSession, *args, **kwargs):
        reports = await AppCompanyDao.query_report_fail_report(db)
        logger.info(f"定时拉取微风企报告:size{len(reports)}")
        for x in reports:
            if x[4] is None or x[4] < 20:
                # 小于20 的继续重试 等于20的只改成21 认为重试失败了
                await cls.pull_report_generated(db, x[0], x[1], x[2], x[3])
            await cls.increase_count(db, report_id=x[0], report_type="report")

    @classmethod
    async def get_company_by_id(cls, db: AsyncSession, company_id: str) -> AppCompany:
        return await AppCompanyDao.get_by_id(db, company_id)

    @classmethod
    async def update_report(
            cls,
            query_db: AsyncSession,
            report_id: str,
            model: AppReportNodeUpdateModel,
            update_by: str = None
    ) -> None:
        app_report = await AppCompanyDao.get_report_by_id(query_db, report_id)
        AssertUtil.true_service(app_report, "报告不存在")
        try:
            app_report.update_by = update_by
            app_report.update_time = datetime.now()
            if model.company_info is not None:
                if app_report.company_info is None:
                    app_report.company_info = model.company_info
                else:
                    buf = app_report.company_info.copy()
                    buf.update(model.company_info)
                    app_report.company_info = buf
            if model.extend is not None:
                if app_report.extend is None:
                    app_report.extend = model.extend
                else:
                    buf = app_report.extend.copy()
                    buf.update(model.extend)
                    app_report.extend = buf
            if model.report_analysis is not None:
                if app_report.report_analysis is None:
                    app_report.report_analysis = model.report_analysis
                else:
                    buf = app_report.report_analysis.copy()
                    buf.update(model.report_analysis)
                    app_report.report_analysis = buf
            if model.user_input_info is not None:
                if app_report.user_input_info is None:
                    app_report.user_input_info = model.user_input_info
                else:
                    buf = app_report.user_input_info.copy()
                    buf.update(model.user_input_info)
                    app_report.user_input_info = buf
            if model.status is not None:
                app_report.status = model.status
            if model.remark is not None:
                if app_report.remark is None or app_report.remark == "":
                    app_report.remark = model.remark
                else:
                    app_report.remark = (model.remark + "|" + app_report.remark)[:512]
            if model.progress_status is not None:
                app_report.progress_status = model.progress_status

            await query_db.commit()
        except Exception as e:
            await query_db.rollback()
            logger.exception(f"更新报告失败:report_id:{report_id}")
            raise e

    @classmethod
    async def notify_node_server_single(cls, db: AsyncSession, report_id: str, company_code: str):
        logger.info(f"通知node服务开始,id:{report_id}")
        # 通知完node端后
        result = await notify_report_authorized(report_id, company_code)
        if result:
            app_report = await AppCompanyDao.get_report_by_id(db, report_id)
            app_report.set_notify_mask("NOTIFY_NODE")
            await db.commit()

    @classmethod
    async def notify_node_server(cls, db: AsyncSession, *args, **kwargs):
        logger.info("通知node服务开始")
        # 取小于等于20次的
        results = await AppCompanyDao.query_fail_report(db)
        for (report_id, company_code, retry_count, report_type) in results:
            if retry_count is None or retry_count < 20:
                # 如果重试次数小于20则直接重试,等于20 则加1  改成重试21次,21次的认为失败了
                if report_type == 0:
                    await cls.notify_node_server_single(db, report_id=report_id, company_code=company_code)
                else:
                    await cls.notify_node_generate_financing_other_report(db, report_id=report_id,
                                                                          company_code=company_code)

            await cls.increase_count(db, report_id=report_id, report_type="node")

    @classmethod
    async def query_report_authorized(cls, query_db: AsyncSession, session_id: str,
                                      except_report_ids: List[str] = None) -> List[str]:
        return await AppCompanyDao.query_report_authorized(query_db, session_id, except_report_ids)

    @classmethod
    async def get_report_auth_url_id(cls):
        url = "https://api.enterpriseservice.cn/mini-program-index-api/accounts/authorize_url_ids"

        param = {
            "interfaceCode": WeiFengQiConfig.WEIFENGQI_REPORT_INTERFACE_CODE,
            "secretKey": WeiFengQiConfig.WEIFENGQI_REPORT_SECRET_KEY,
            "remain_times": 1
        }

        headers = {
            "Content-Type": "application/json"
        }

        try:
            response = requests.post(url, headers=headers, json=param)
            if response.status_code == 200:
                data = response.json()
                urlId = data.get("data", {}).get("url_id")
                return urlId
            else:
                logger.error(f"Failed to get report auth URL ID, status code: {response.status_code}")
                raise ServiceException(f"Failed to get report auth URL ID, status code: {response.status_code}")
        except Exception as e:
            logger.exception("Failed to get report auth URL ID")
            raise ServiceException(f"Failed to get report auth URL ID: {str(e)}")

    @classmethod
    async def get_wfq_report(cls, query_db: AsyncSession, report_id: str) -> List[dict]:
        app_report = await AppCompanyDao.get_report_by_id(query_db, report_id)
        if not app_report:
            return []
        app_company = await AppCompanyDao.get_by_id(query_db, app_report.company_id)
        if not app_company:
            return []
        app_user_company = await AppCompanyDao.get_by_user_id_and_company_id(query_db, app_report.user_id,
                                                                             app_report.company_id)
        if not app_user_company:
            return []
        if not app_user_company.authorized:
            return []
        app_company_detail = await AppCompanyDao.get_last_company_detail(query_db, app_report.company_id)
        if not app_company_detail:
            return []
        n = app_company.company_name
        if not app_company_detail.report:
            return []
        if 'reports' not in app_company_detail.report:
            return []

            # 检查 report 是否为字符串并解析为字典
        if isinstance(app_company_detail.report, str):
            try:
                app_company_detail.report = json.loads(app_company_detail.report)
            except json.JSONDecodeError:
                logger.error(f"Invalid JSON format in report: {app_company_detail.report}")
                return []

        # 确保 report 是一个字典
        if not isinstance(app_company_detail.report, dict):
            logger.error(f"report is not a dictionary: {app_company_detail.report}")
            return []

        # 确保 reports 是一个字典
        reports = app_company_detail.report.get('reports')
        if not isinstance(reports, dict):
            logger.error(f"reports is not a dictionary: {reports}")
            return []
        app = await AppCompanyDao.get_by_user_id_and_company_id(query_db, app_report.user_id, app_report.company_id)
        AssertUtil.true_service(app, f"用户不存在, userId: {app.user_id}")
        if app.authorized == 1:
            result = [
                {"name": f"{n}-财政补贴报告",
                 "url": reports.get("fiscalSubsidiesAnalysisReport")},
                {"name": f"{n}-供应商尽调报告",
                 "url": reports.get("jindiaoSupplierAnalysisReport")},
                {"name": f"{n}-经营参谋报告",
                 "url": reports.get("businessStrategyAnalysisReport")},
                {"name": f"{n}-企业尽调报告",
                 "url": reports.get("jindiaoCompanyAnalysisReport")},
                {"name": f"{n}-企业全景报告",
                 "url": reports.get("panoramicReport")},
                {"name": f"{n}-税务风险报告-税优版",
                 "url": reports.get("taxRiskProfessionalReport")},
                {"name": f"{n}-投资尽调报告",
                 "url": reports.get("tinvestAnalysisReport")},
                {"name": f"{n}-融资服务报告",
                 "url": reports.get("financeReportAnalysisReport")}
            ]
            return [x for x in result if x['url'] and x['url'] != ""]
        else:
            return []

    @classmethod
    async def increase_count(cls, db: AsyncSession, report_id: str, report_type: str):
        await AppCompanyDao.increase_count(db, report_id, report_type)
        await db.commit()

    @classmethod
    async def get_report_retry_by_id(cls, query_db: AsyncSession, report_id: str) -> AppReportRetry | None:
        """类方法-根据报告ID获取重试报告数据

        通过AppCompanyDao层方法获取指定报告的重试信息

        Args:
            query_db: 异步数据库会话实例
                Type: AsyncSession  # 参数类型说明
            report_id: 需要查询的报告唯一标识
                Type: str

        """
        return await AppCompanyDao.get_report_retry_by_id(query_db, report_id)

    @classmethod
    async def list_report_by_session_id(cls, db: AsyncSession, session_id: str) -> [AppReport]:
        """
        根据会话获取report
        """
        return await AppCompanyDao.list_report_by_session_id(db, session_id)

    @classmethod
    async def query_report(cls, db: AsyncSession, model: AppReportQueryModel, is_page: bool = False,
                           query_list: bool = False):
        return await AppCompanyDao.query_report(db, model, is_page, query_list)

    @classmethod
    async def query_report_state(cls, db: AsyncSession, report_id: str):
        return await AppCompanyDao.query_report_state(db, report_id)

    @classmethod
    async def query_report_state_By_SessionIdUserIdAndCompanyId(cls, db: AsyncSession, session_id: str, user_id: str,
                                                                type: int):
        return await AppCompanyDao.query_report_state_By_SessionIdUserIdAndCompanyId(db, session_id, user_id, type)

    @classmethod
    async def auth_to_user(
            cls, query_db: AsyncSession,
            user: AppUserModel,
            model: AuthRequestResultModel
    ) -> None:
        await AppCompanyDao.auth_to_user(query_db, user, model)
        await AppCompanyDao.update_msg_auth_state(query_db, model)
        await query_db.commit()

    @classmethod
    async def create_auth_request(cls, query_db: AsyncSession, user_id: int, report_id: str) -> str:
        auth_request_id = await AppCompanyDao.create_auth_request(query_db, user_id, report_id)
        await query_db.commit()
        return auth_request_id

    @classmethod
    async def notify_node_generate_financing_other_report(cls, query_db: AsyncSession, report_id: str,
                                                          company_code: str):
        logger.info(f"通知node服务开始,id:{report_id}")

        # 初始化 url
        url = ""
        company = await AppCompanyDao.get_appCompany_by_code(query_db, company_code)
        AssertUtil.true_service(company, f"公司不存在,id:{company.id}")
        # 获取公司详情
        app_company_detail = await AppCompanyDao.get_last_company_detail(query_db, company.id)

        report = await AppCompanyDao.get_report_by_id(query_db, report_id)
        if not app_company_detail:
            logger.warning(f"报告 {report_id}: 公司详情不存在")
        elif 'reports' not in app_company_detail.report:
            logger.warning(f"报告 {report_id}: reports 字段缺失")
        elif not report:
            logger.warning(f"报告 {report_id}: 报告不存在")
        else:
            # 如果 report 是字符串，尝试解析为字典
            report_data = app_company_detail.report
            if isinstance(report_data, str):
                try:
                    report_data = json.loads(report_data)
                except json.JSONDecodeError:
                    logger.error(f"报告 {report_id}: report 数据不是合法 JSON")
                    report_data = None

            if isinstance(report_data, dict):
                reports = report_data.get('reports', {})
                if isinstance(reports, dict):
                    # 根据 report_type 获取对应 URL
                    if report.type == 2:
                        url = reports.get("panoramicReport")
                    elif report.type == 3:
                        url = reports.get("taxRiskProfessionalReport")
                    elif report.type == 4:
                        url = reports.get("tinvestAnalysisReport")
                    elif report.type == 5:
                        url = reports.get("jindiaoCompanyAnalysisReport")
                    elif report.type == 6:
                        url = reports.get("jindiaoSupplierAnalysisReport")
                    elif report.type == 7:
                        url = reports.get("financeReportAnalysisReport")
                    elif report.type == 8:
                        url = reports.get("fiscalSubsidiesAnalysisReport")
                    elif report.type == 9:
                        url = reports.get("businessStrategyAnalysisReport")
                    else:
                        logger.warning(f"报告 {report_id}: 不支持的 report_type={report.type}")
                else:
                    logger.warning(f"报告 {report_id}: reports 字段不是一个字典")
            else:
                logger.warning(f"报告 {report_id}: report 数据不是一个字典")

        # 统一调用通知函数
        try:
            logger.info(
                f"[notify_final_eight] 发送至Node: report_id={report_id}, type={getattr(report, 'type', None)}, url_len={len(url) if url else 0}")
        except Exception:
            logger.exception("[notify_final_eight] 发送前日志记录异常")
        result = await notify_report_authorized_other_report(report_id, url)
        if result:
            app_report = await AppCompanyDao.get_report_by_id(query_db, report_id)
            if app_report:
                # app_report.authorized = 4
                # app_report.set_notify_mask("NOTIFY_NODE")
                # await query_db.commit()

                await AppCompanyDao.update_report_mask_and_authorized(query_db, report_id, 63, 4)
                await query_db.commit()
                logger.info(f"[notify_final_eight] 通知成功并更新状态: report_id={report_id}")

    @classmethod
    async def testNotifyNodeGenerateFinancingOtherReport(cls, query_db: AsyncSession, report_id: str,
                                                         company_code: str):
        logger.info(f"通知node服务开始,id:{report_id}")

        # 初始化 url
        company = await AppCompanyDao.get_appCompany_by_code(query_db, company_code)
        AssertUtil.true_service(company, f"公司不存在,id:{company.id}")
        # 获取公司详情

        report = await AppCompanyDao.get_report_by_id(query_db, report_id)

        await query_db.refresh(report)

        idreport = report.id
        if not report:
            raise ServiceException(f"报告不存在,id:{report_id}")
            # 根据 report_type 获取对应 URL
        if report.type == 2:
            url = "http://huacheng-heyuan-public.oss-cn-heyuan.aliyuncs.com/backend/dev/2771b18d2ca711f0bc763043d7ecbc38/103893b8356711f096bb3043d7ecbc38_tinvestAnalysisReport.pdf"
        elif report.type == 3:
            url = "http://huacheng-heyuan-public.oss-cn-heyuan.aliyuncs.com/backend/dev/2771b18d2ca711f0bc763043d7ecbc38/103893b8356711f096bb3043d7ecbc38_tinvestAnalysisReport.pdf"
        elif report.type == 4:
            url = "http://huacheng-heyuan-public.oss-cn-heyuan.aliyuncs.com/backend/dev/2771b18d2ca711f0bc763043d7ecbc38/103893b8356711f096bb3043d7ecbc38_tinvestAnalysisReport.pdf"
        elif report.type == 5:
            url = "http://huacheng-heyuan-public.oss-cn-heyuan.aliyuncs.com/backend/dev/2771b18d2ca711f0bc763043d7ecbc38/103893b8356711f096bb3043d7ecbc38_tinvestAnalysisReport.pdf"
        elif report.type == 6:
            url = "http://huacheng-heyuan-public.oss-cn-heyuan.aliyuncs.com/backend/dev/2771b18d2ca711f0bc763043d7ecbc38/103893b8356711f096bb3043d7ecbc38_tinvestAnalysisReport.pdf"
        elif report.type == 7:
            url = "http://huacheng-heyuan-public.oss-cn-heyuan.aliyuncs.com/backend/dev/2771b18d2ca711f0bc763043d7ecbc38/103893b8356711f096bb3043d7ecbc38_tinvestAnalysisReport.pdf"
        elif report.type == 8:
            url = "http://huacheng-heyuan-public.oss-cn-heyuan.aliyuncs.com/backend/dev/2771b18d2ca711f0bc763043d7ecbc38/103893b8356711f096bb3043d7ecbc38_tinvestAnalysisReport.pdf"
        elif report.type == 9:
            url = "http://huacheng-heyuan-public.oss-cn-heyuan.aliyuncs.com/backend/dev/2771b18d2ca711f0bc763043d7ecbc38/103893b8356711f096bb3043d7ecbc38_tinvestAnalysisReport.pdf"
        else:
            logger.warning(f"报告 {report_id}: 不支持的 report_type={report.type}")
            url = None

        # 统一调用通知函数
        result = await notify_report_authorized_other_report(report_id, url)

        if result:
            await query_db.refresh(report)
            logger.info(f"报告 {report}: 通知成功")
            if report:
                report.authorized = 4
                report.set_notify_mask("NOTIFY_NODE")
                await query_db.commit()

    @classmethod
    async def query_report_process_stateByUserId(cls, query_db: AsyncSession, user_id: str):
        return await AppCompanyDao.query_report_process_stateByUserId(query_db, user_id)
