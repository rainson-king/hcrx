import asyncio
from contextlib import asynccontextmanager
from datetime import datetime, timedelta
from typing import Union

from fastapi import APIRouter, Depends, Query, Body, Path, BackgroundTasks, Form, Request
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.responses import RedirectResponse
from starlette.status import HTTP_302_FOUND

from config.database import AsyncSessionLocal
from config.env import TianYanChaConfig
from config.get_db import get_db
from module_app.dao.app_company_dao import AppCompanyDao
from module_app.entity.do.app_company_do import AppReport, AppCompany, AppUserCompany
from module_app.entity.vo.app_company_vo import AppCompanyModel, AppReportModel, AppReportCreateModel, \
    AppReportCountBaseModel, AuthRequestResultModel, AppReportQueryModel, AppReportNodeUpdateModel
from module_app.entity.vo.app_user_vo import AppUserModel
from module_app.service.app_business_detail_service import AppBusinessDetailsService
from module_app.service.app_company_name_servie import AppCompanyNameService
from module_app.service.app_company_service import AppCompanyService
from module_app.service.app_license_service import AssertUtil
from module_app.service.app_user_service import AppUserService
from utils.log_util import logger
from utils.page_util import PageResponseModel, PageRespModel
from utils.response_util import ResponseUtil

appCompanyApi = APIRouter(prefix='/app/company')


@appCompanyApi.get("/userCompanyList", summary="当前用户的企业列表,本地存储的",
                   response_model=list[AppCompanyModel])
async def user_company_list(
        query_db: AsyncSession = Depends(get_db),
        user: AppUserModel = Depends(AppUserService.get_current_app_user)
):
    data = await AppCompanyService.user_company_list(query_db, user_id=user.id)

    def to_model(company: AppCompany, user_company: AppUserCompany):
        if (user_company.authorized is not None and user_company.authorized > 0
                and user_company.authorized_time is not None):
            auth_not_expired = user_company.authorized_time > datetime.now() - timedelta(days=15)
            auth_not_expired = 1 if auth_not_expired else 2
        else:
            auth_not_expired = 0
        return AppCompanyModel.model_construct(
            id=company.id,
            company_code=company.company_code,
            company_name=company.company_name,
            authorized=auth_not_expired,
            info=company.info
        )

    if data:
        data = [to_model(*i) for i in data]
    return ResponseUtil.success(data=data)


@appCompanyApi.get("/search", summary="查询企业列表,企查查/天眼查提供的", response_model=PageResponseModel)
async def search(
        company_name: str = Query(..., description='企业名称'),
        page_num: int = Query(1, description='页码'),
        page_size: int = Query(10, description='每页数量'),
        current_user: AppUserModel = Depends(AppUserService.get_current_app_user)
):
    result = AppCompanyNameService.searchCompanyNameTianYan(
        company_name=company_name,
        page_num=page_num,
        page_size=page_size,
        user_id=current_user.id
    )
    return ResponseUtil.success(
        data=result,
        msg="success"
    )


@appCompanyApi.post("/create", summary="用户选择企业", response_model=AppCompanyModel)
async def create(
        model: AppCompanyModel = Body(..., description="uuid和(企业名称&信用代码)选其一"),
        query_db: AsyncSession = Depends(get_db),
        user: AppUserModel = Depends(AppUserService.get_current_app_vip_user)
):
    return ResponseUtil.success(
        data=await AppCompanyService.create(
            query_db,
            model=model,
            user_id=user.id
        ),
        msg="success"
    )


@appCompanyApi.post("/createReport", summary="生成报告,会话ID和消息ID必填其一", response_model=Union[AppReportModel,
AppReportCountBaseModel])
async def create_report(
        model: AppReportCreateModel = Body(..., description="报告内容"),
        query_db: AsyncSession = Depends(get_db),
        user: AppUserModel = Depends(AppUserService.get_current_app_vip_user)
):
    # 日志仅用于追踪融资服务报告(type=7)及其它类型的入参与用户信息，不改变原有逻辑
    try:
        safe_payload = {
            "type": model.type,
            "session_id": model.session_id,
            "message_id": model.message_id,
            "has_user_input_info": model.user_input_info is not None,
            "has_extend": model.extend is not None,
            "has_company_info": model.company_info is not None,
        }
        if model.type == 7:
            logger.info(f"[createReport][type=7] 入参: {safe_payload}, user_id: {user.id}")
        else:
            logger.debug(f"[createReport] 入参: {safe_payload}, user_id: {user.id}")
    except Exception:
        logger.exception("[createReport] 入参日志记录异常")
    AssertUtil.true_service(model.type is not None, "报告类型不能为空")
    if model.type == 0:
        AssertUtil.true_service(user.report_count > 0, "用户可用报告数量不足")
    if model.type == 1:
        AssertUtil.true_service(user.business_report_count > 0, "用户可用报告数量不足")
    if model.type in [2, 3, 4, 5, 6, 7, 8, 9]:
        AssertUtil.true_service(user.other_report_count > 0, "用户可用报告数量不足")
    try:
        result = await AppCompanyService.create_report(query_db, model, user_id=user.id)
        if model.type == 7:
            logger.info(f"[createReport][type=7] 创建完成, report_id: {getattr(result, 'id', None)}")
        return ResponseUtil.success(data=result)
    except Exception as e:
        if model.type == 7:
            logger.exception(f"[createReport][type=7] 发生异常: {str(e)}")
        raise


@appCompanyApi.get("/getReport/{report_id}", summary="获取报告", response_model=AppReportModel)
async def get_report(
        report_id: str = Path(..., description="报告ID"),
        query_db: AsyncSession = Depends(get_db),
        user: AppUserModel = Depends(AppUserService.get_current_app_user)
):
    report = await AppCompanyService.get_report_model_by_id(query_db, report_id)
    AssertUtil.true_service(report, "报告不存在")
    AssertUtil.true_service(report.user_id == user.id, "用户不匹配")
    return ResponseUtil.success(data=report)


def get_status(report_model: AppReportModel):
    if report_model.type == 0:
        if report_model.notify_mask & AppReport.STATUS_BITS['DATA_PULLED'] != 0:
            return 4
        if report_model.notify_mask & AppReport.STATUS_BITS['DATA_FETCHED'] != 0:
            return 2
        if report_model.notify_mask & AppReport.STATUS_BITS['AUTH_SUCCESS'] != 0:
            return 1
    elif report_model.type in [2, 3, 4, 5, 6, 7, 8, 9]:
        if report_model.notify_mask & AppReport.STATUS_BITS['NOTIFY_NODE'] != 0:
            return 4
        if report_model.notify_mask & AppReport.STATUS_BITS['REPORT_PULLED'] != 0:
            return 2
        if report_model.notify_mask & AppReport.STATUS_BITS['AUTH_SUCCESS'] != 0:
            return 1
    else:
        return 0


@appCompanyApi.get("/getReportStatusNotSse/{report_id}", summary="获取报告进度条", response_model=int)
async def get_report_status_not_sse(
        report_id: str = Path(..., description="报告ID"),
        query_db: AsyncSession = Depends(get_db),
        _: AppUserModel = Depends(AppUserService.get_current_app_user)
):
    report_model = await AppCompanyService.get_report_model_by_id(query_db, report_id)
    if not report_model:
        logger.error(f"报告不存在,返回:{report_id}")
        return ResponseUtil.success()
    if report_model.authorized <= 0:
        logger.error(f"报告未授权,返回:{report_id}")
        return ResponseUtil.success()
    s = get_status(report_model)
    if s != 4:
        logger.info(f"[微风企报告状态],report_id:{report_id},状态:{s}")
        report_retry = await AppCompanyService.get_report_retry_by_id(query_db, report_id)
        if report_retry:
            if report_retry.data_retry_count > 20 or report_retry.node_retry_count > 20:
                logger.error(
                    f"[微风企报告状态],report_id:{report_id},data:{report_retry.data_retry_count},report:{report_retry.report_retry_count},node:{report_retry.node_retry_count}")
                s = -1
                if report_model.type == 0 or report_model.type in [2, 3, 4, 5, 6, 7, 8, 9]:
                    # 只有融资报告会有-2,-3
                    app_report = await AppCompanyDao.get_report_by_id(query_db, report_id)
                    app_report.authorized = -2 if report_retry.data_retry_count > 20 else -3
                    await query_db.commit()
    return ResponseUtil.success(data=s)


@appCompanyApi.get("/getCompanyWfqReportNotSse/{session_id}",
                   summary="获取公司的微风企报告状态,data=[{'report_id':'xxx',reports=[{'name':'xx','url':'xx'}...]}]")
async def get_report_status(
        session_id: str = Path(..., description="会话ID"),
        query_db: AsyncSession = Depends(get_db)
):
    logger.info(f"[微风企报告状态],session_id:{session_id}")

    reports = await AppCompanyService.query_report_authorized(query_db, session_id, [])
    results = []
    for report_id in reports:
        report_url = await AppCompanyService.get_wfq_report(query_db, report_id)
        if report_url:
            event_data = {
                "report_id": report_id,
                "reports": report_url
            }
            results.append(event_data)
    return ResponseUtil.success(data=results)


@appCompanyApi.get("/getCompanyWfqReport/{report_id}",
                   summary="获取公司的微风企报告状态,data=[{'name':'xx','url':'xx'}...]")
async def get_report_status(
        query_db: AsyncSession = Depends(get_db),
        report_id: str = Path(..., description="报告ID"),
        _: AppUserModel = Depends(AppUserService.get_current_app_user)
):
    logger.info(f"[微风企报告状态],report_id:{report_id}")
    report_url = await AppCompanyService.get_wfq_report(query_db, report_id)
    return ResponseUtil.success(data=report_url)


@asynccontextmanager
async def db_transaction(db_session):
    try:
        yield db_session
        await db_session.commit()
    except Exception as e:
        await db_session.rollback()
        logger.error(f"数据库事务回滚: {e}")
        raise


@appCompanyApi.get("/simulateReportStatus/{report_id}", summary="模拟尚云数智公司授权")
async def simulate_report_status(
        report_id: str = Path(..., description="报告ID"),
        query_db: AsyncSession = Depends(get_db),
        AppUser: AppUserModel = Depends(AppUserService.get_current_app_user),
        background_tasks: BackgroundTasks = BackgroundTasks()
):
    # 验证输入参数
    AssertUtil.true_service(report_id, "报告ID不能为空")
    app_report = await AppCompanyDao.get_report_by_id(query_db, report_id)
    AssertUtil.true_service(app_report, f"报告不存在,id:{report_id}")
    AssertUtil.true_service(app_report.authorized == 0 or app_report.authorized == -1, f"报告已授权,id:{report_id}")
    AppCompany = await AppCompanyDao.get_by_id(query_db, app_report.company_id)
    AssertUtil.true_service(AppCompany, f"公司不存在,id:{app_report.company_id}")
    AppUserCompany = await AppCompanyDao.get_by_user_id_and_company_id(query_db, AppUser.id, app_report.company_id)
    AssertUtil.true_service(AppUserCompany, f"用户和公司不匹配,id:{AppUser.id}")

    if AppCompany.company_code == '91110105MACJHKK43X':
        if AppUserCompany.authorized == 0:
            async def simulate_states():
                nonlocal query_db, report_id, app_report, AppCompany, AppUserCompany
                try:
                    # 微风企通知我们授权完成
                    async with AsyncSessionLocal() as db:
                        app_report = await AppCompanyDao.get_report_by_id(db, report_id)
                        AssertUtil.true_service(app_report, f"报告不存在,id:{report_id}")
                        app_report.authorized = 1
                        app_report.update_time = datetime.now()
                        app_report.set_notify_mask("AUTH_SUCCESS")
                        if app_report.remark is None:
                            app_report.remark = ""
                        async with db_transaction(db) as transaction_db:
                            await transaction_db.commit()
                        logger.info("授权回调成功")
                    await asyncio.sleep(120)  # 等待120秒

                    # 微风企通知授权数据拉取成功
                    async with AsyncSessionLocal() as db:
                        app_report = await AppCompanyDao.get_report_by_id(db, report_id)
                        AssertUtil.true_service(app_report, f"报告不存在,id:{report_id}")
                        app_report.authorized = 2
                        app_report.set_notify_mask("DATA_FETCHED")
                        app_report.authorized_time = datetime.now()
                        if app_report.remark is None:
                            app_report.remark = ""
                        await AppCompanyDao.add_user_company_auth(db, app_report.user_id, app_report.company_id)
                        # 修改用户权限
                        async with db_transaction(db) as transaction_db:
                            await transaction_db.commit()
                        logger.info("授权数据拉取完成")
                    await asyncio.sleep(120)  # 等待120秒

                    # 数据拉取成功
                    async with AsyncSessionLocal() as db:
                        app_report = await AppCompanyDao.get_report_by_id(db, report_id)
                        AssertUtil.true_service(app_report, f"报告不存在,id:{report_id}")
                        app_report.authorized = 3
                        app_report.set_notify_mask("DATA_PULLED")
                        async with db_transaction(db) as transaction_db:
                            await transaction_db.commit()
                        logger.info("数据拉取成功")
                    await asyncio.sleep(120)  # 等待120秒

                    # 通知node端生成报告
                    async with AsyncSessionLocal() as db:
                        app_report = await AppCompanyDao.get_report_by_id(db, report_id)
                        AssertUtil.true_service(app_report, f"报告不存在,id:{report_id}")
                        await AppCompanyService.notify_node_server_single(db, report_id=report_id,
                                                                          company_code=AppCompany.company_code)
                        async with db_transaction(db) as transaction_db:
                            await transaction_db.commit()
                        logger.info("通知node端生成报告")
                    await asyncio.sleep(120)  # 等待120秒

                    # 报告生成完成
                    async with AsyncSessionLocal() as db:
                        app_report = await AppCompanyDao.get_report_by_id(db, report_id)
                        AssertUtil.true_service(app_report, f"报告不存在,id:{report_id}")
                        app_report.set_notify_mask("REPORT_GENERATED")
                        async with db_transaction(db) as transaction_db:
                            await transaction_db.commit()
                        logger.info("报告生成完成")
                    await asyncio.sleep(120)  # 等待120秒

                    # 报告拉取完成
                    async with AsyncSessionLocal() as db:
                        app_report = await AppCompanyDao.get_report_by_id(db, report_id)
                        AssertUtil.true_service(app_report, f"报告不存在,id:{report_id}")
                        if not app_report.has_notify_mask("REPORT_PULLED"):
                            app_report.set_notify_mask("REPORT_PULLED")
                            async with db_transaction(db) as transaction_db:
                                await transaction_db.commit()
                            logger.info("报告拉取完成")

                except Exception as e:
                    logger.error(f"模拟授权过程中出现错误: {e}")

            # 将任务添加到后台
            background_tasks.add_task(simulate_states)
        else:
            token = TianYanChaConfig.TIANYAN_TOKEN
            logger.info("我执行了测试里面的方法获取数据")
            combined_data, authid = await AppBusinessDetailsService.get_or_fetch_data_auth_anAuth(
                query_db=query_db,
                companyCode=AppCompany.company_code,
                companyName=AppCompany.company_name,
                token=token,
                userId=AppUser.id
            )
            AssertUtil.true_service(combined_data is not None and authid is not None, "数据未找到")
            return ResponseUtil.success(data=combined_data, dict_content={"authId": authid})

    else:
        raise Exception("公司必须是尚云数智科技")


@appCompanyApi.get("/simulateEighReportFinalReportStatus/{report_id}", summary="模拟尚云数智公司八大报告授权")
async def simulate_report_status(
        report_id: str = Path(..., description="模拟授权时需要报告ID，type为[2-9]会触发通知node端生成8大报告请求"),
        report_type: str = Query(None, description="报告类型,授权成功后传递 参数获取相应的报告"),
        query_db: AsyncSession = Depends(get_db),
        AppUser: AppUserModel = Depends(AppUserService.get_current_app_user),
        background_tasks: BackgroundTasks = BackgroundTasks()
):
    async with AsyncSessionLocal() as db:
        # 验证输入参数
        AssertUtil.true_service(report_id, "报告ID不能为空")
        app_report = await AppCompanyDao.get_report_by_id(db, report_id)
        AssertUtil.true_service(app_report, f"报告不存在,id:{report_id}")
        # AssertUtil.true_service(app_report.authorized == 0 or app_report.authorized == -1, f"报告已授权,id:{report_id}")
        AppCompany = await AppCompanyDao.get_by_id(db, app_report.company_id)
        AssertUtil.true_service(AppCompany, f"公司不存在,id:{app_report.company_id}")
        AppUserCompany = await AppCompanyDao.get_by_user_id_and_company_id(db, AppUser.id, app_report.company_id)
        AssertUtil.true_service(AppUserCompany, f"用户和公司不匹配,id:{AppUser.id}")
        AssertUtil.true_service(AppCompany.company_code == '91110105MACJHKK43X',
                                f"公司必须是尚云数智科技,id:{AppCompany.company_code}")

    if (
            (app_report.authorized == 0 or app_report.authorized == -1)
            and AppUserCompany.authorized == 0
            and (
            AppUserCompany.authorized_time is None
            or AppUserCompany.authorized_time + timedelta(days=15) < datetime.now()
    )
    ):
        async def simulate_states():
            try:

                # 微风企通知我们授权完成
                await _step_authorize(report_id)

                await asyncio.sleep(10)
                logger.info("授权回调成功")

                # 微风企通知授权数据拉取成功
                await _step_data_fetched(report_id)

                await asyncio.sleep(10)
                logger.info("授权数据拉取完成")

                # 获取当前报告类型
                async with AsyncSessionLocal() as inner_db:
                    app_reports = await AppCompanyDao.get_report_by_id(inner_db, report_id)
                    AssertUtil.true_service(app_reports, f"报告不存在,id:{report_id}")
                    current_type = app_reports.type

                if current_type == 0:
                    await _step_data_pulled(report_id)
                    await asyncio.sleep(10)
                    logger.info("数据拉取成功")

                    await _step_notify_node_generate_report(report_id)
                    await asyncio.sleep(10)
                    logger.info("通知node端生成报告")

                else:
                    await _step_data_pulled(report_id)
                    await asyncio.sleep(10)
                    logger.info("数据拉取成功")

                    await _step_report_generated(report_id)
                    await asyncio.sleep(10)
                    logger.info("报告生成完成")

                    await _step_report_pulled(report_id)
                    await asyncio.sleep(10)
                    logger.info("报告拉取完成")

                    await _step_notify_node_generate_other_reports(report_id)
                    await asyncio.sleep(10)
                    logger.info("通知node端生成8大报告")

            except Exception as e:
                logger.error(f"模拟授权过程中出现错误: {e}")

        background_tasks.add_task(simulate_states)

    elif report_type:
        if report_type == "2":
            comData = {
                "name": "北京尚云数智科技有限公司-企业全景报告",
                "url": "http://huacheng-heyuan-public.oss-cn-heyuan.aliyuncs.com/backend/dev/2771b18d2ca711f0bc763043d7ecbc38/103893b8356711f096bb3043d7ecbc38_tinvestAnalysisReport.pdf"
            }
            authid = 1
        elif report_type == "3":
            comData = {
                "name": "北京尚云数智科技有限公司-税务风险报告-税优版报告",
                "url": "http://huacheng-heyuan-public.oss-cn-heyuan.aliyuncs.com/backend/dev/2771b18d2ca711f0bc763043d7ecbc38/103893b8356711f096bb3043d7ecbc38_tinvestAnalysisReport.pdf"
            }
            authid = 1
        elif report_type == "4":
            comData = {
                "name": "北京尚云数智科技有限公司-投资尽调报告",
                "url": "http://huacheng-heyuan-public.oss-cn-heyuan.aliyuncs.com/backend/dev/2771b18d2ca711f0bc763043d7ecbc38/103893b8356711f096bb3043d7ecbc38_tinvestAnalysisReport.pdf"
            }
            authid = 1
        elif report_type == "5":
            comData = {
                "name": "北京尚云数智科技有限公司-企业尽调报告",
                "url": "http://huacheng-heyuan-public.oss-cn-heyuan.aliyuncs.com/backend/dev/2771b18d2ca711f0bc763043d7ecbc38/103893b8356711f096bb3043d7ecbc38_tinvestAnalysisReport.pdf"
            }
            authid = 1
        elif report_type == "6":
            comData = {
                "name": "北京尚云数智科技有限公司-供应商尽调报告",
                "url": "http://huacheng-heyuan-public.oss-cn-heyuan.aliyuncs.com/backend/dev/2771b18d2ca711f0bc763043d7ecbc38/103893b8356711f096bb3043d7ecbc38_tinvestAnalysisReport.pdf"
            }
            authid = 1
        elif report_type == "7":
            comData = {
                "name": "北京尚云数智科技有限公司-融资服务报告",
                "url": "http://huacheng-heyuan-public.oss-cn-heyuan.aliyuncs.com/backend/dev/2771b18d2ca711f0bc763043d7ecbc38/103893b8356711f096bb3043d7ecbc38_tinvestAnalysisReport.pdf"
            }
            authid = 1
        elif report_type == "8":
            comData = {
                "name": "北京尚云数智科技有限公司-财政补贴报告",
                "url": "http://huacheng-heyuan-public.oss-cn-heyuan.aliyuncs.com/backend/dev/2771b18d2ca711f0bc763043d7ecbc38/103893b8356711f096bb3043d7ecbc38_tinvestAnalysisReport.pdf"
            }
            authid = 1
        elif report_type == "9":
            comData = {
                "name": "北京尚云数智科技有限公司-经营参谋报告",
                "url": "http://huacheng-heyuan-public.oss-cn-heyuan.aliyuncs.com/backend/dev/2771b18d2ca711f0bc763043d7ecbc38/103893b8356711f096bb3043d7ecbc38_tinvestAnalysisReport.pdf"
            }
            authid = 1
        else:
            comData = None
            authid = 0

        return ResponseUtil.success(data=comData, dict_content={"authId": authid})

    else:
        token = TianYanChaConfig.TIANYAN_TOKEN
        logger.info("我执行了测试里面的方法获取数据")
        combined_data, authid = await AppBusinessDetailsService.get_or_fetch_data_auth_anAuth(
            query_db=query_db,
            companyCode=AppCompany.company_code,
            companyName=AppCompany.company_name,
            token=token,
            userId=AppUser.id
        )
        AssertUtil.true_service(combined_data is not None and authid is not None, "数据未找到")
        return ResponseUtil.success(data=combined_data, dict_content={"authId": authid})


async def _step_authorize(report_id: str):
    async with AsyncSessionLocal() as db:
        app_report = await AppCompanyDao.get_report_by_id(db, report_id)
        AssertUtil.true_service(app_report, f"报告不存在,id:{report_id}")

        app_report.authorized = 1
        app_report.update_time = datetime.now()
        app_report.set_notify_mask("AUTH_SUCCESS")
        if app_report.remark is None:
            app_report.remark = ""
        await db.commit()


async def _step_data_fetched(report_id: str):
    async with AsyncSessionLocal() as db:
        app_report = await AppCompanyDao.get_report_by_id(db, report_id)
        AssertUtil.true_service(app_report, f"报告不存在,id:{report_id}")

        app_report.authorized = 2
        app_report.set_notify_mask("DATA_FETCHED")
        app_report.authorized_time = datetime.now()
        if app_report.remark is None:
            app_report.remark = ""
        await AppCompanyDao.add_user_company_auth(db, app_report.user_id, app_report.company_id)
        await db.commit()


async def _step_data_pulled(report_id: str):
    async with AsyncSessionLocal() as db:
        app_report = await AppCompanyDao.get_report_by_id(db, report_id)
        AssertUtil.true_service(app_report, f"报告不存在,id:{report_id}")

        app_report.authorized = 3
        app_report.set_notify_mask("DATA_PULLED")
        await db.commit()


async def _step_notify_node_generate_report(report_id: str):
    async with AsyncSessionLocal() as db:
        app_report = await AppCompanyDao.get_report_by_id(db, report_id)
        AssertUtil.true_service(app_report, f"报告不存在,id:{report_id}")
        AppCompany = await AppCompanyDao.get_by_id(db, app_report.company_id)

        AssertUtil.true_service(AppCompany, f"公司不存在,id:{app_report.company_id}")
        await AppCompanyService.notify_node_server_single(db, report_id=report_id, company_code=AppCompany.company_code)
        await db.commit()


async def _step_notify_node_generate_other_reports(report_id: str):
    async with AsyncSessionLocal() as db:
        try:
            app_report = await AppCompanyDao.get_report_by_id(db, report_id)

            # 刷新对象以获取最新状态（防止乐观锁冲突）

            AssertUtil.true_service(app_report, f"报告不存在,id:{report_id}")
            AppCompany = await AppCompanyDao.get_by_id(db, app_report.company_id)
            AssertUtil.true_service(AppCompany, f"公司不存在,id:{app_report.company_id}")
            reportId = app_report.id
            if app_report.type != 0:
                await AppCompanyService.testNotifyNodeGenerateFinancingOtherReport(db, report_id=reportId,
                                                                                   company_code=AppCompany.company_code)
        except Exception as e:
            await db.rollback()
            logger.error(f"生成报告失败: {e}")
            raise


async def _step_report_generated(report_id: str):
    async with AsyncSessionLocal() as db:
        app_report = await AppCompanyDao.get_report_by_id(db, report_id)
        AssertUtil.true_service(app_report, f"报告不存在,id:{report_id}")
        app_report.set_notify_mask("REPORT_GENERATED")
        await db.commit()


async def _step_report_pulled(report_id: str):
    async with AsyncSessionLocal() as db:
        app_report = await AppCompanyDao.get_report_by_id(db, report_id)
        AssertUtil.true_service(app_report, f"报告不存在,id:{report_id}")

        if not app_report.has_notify_mask("REPORT_PULLED"):
            app_report.set_notify_mask("REPORT_PULLED")
        await db.commit()


@appCompanyApi.get("/getReportAuthUrl/{report_id}", summary="获取报告授权申请页面", response_model=bool)
async def report_request_authorized(
        request: Request,
        report_id: str = Path(..., description="报告ID"),
        callback_url: str = Query(..., description="回调地址,必填,可以为小程序的网址,也可以为webview网址"),
        query_db: AsyncSession = Depends(get_db),
        user: AppUserModel = Depends(AppUserService.get_current_app_vip_user)
):
    url_id = await AppCompanyService.get_report_auth_url_id()
    url = await AppCompanyService.get_report_auth_url(
        query_db, report_id, user.id, callback_url=callback_url, url_id=url_id,
        base_url=f"https://{request.base_url.hostname}")
    return ResponseUtil.success(data=url)


@appCompanyApi.get("/redirectReportAuthUrl/{report_id}", summary="直接跳转报告授权申请页面", response_model=bool)
async def report_request_authorized(
        request: Request,
        report_id: str = Path(..., description="报告ID"),
        callback_url: str = Query(..., description="回调地址,必填,可以为小程序的网址,也可以为webview网址"),
        query_db: AsyncSession = Depends(get_db),
        user: AppUserModel = Depends(AppUserService.get_current_app_vip_user)
):
    url_id = await AppCompanyService.get_report_auth_url_id()
    url = await AppCompanyService.get_report_auth_url(
        query_db, report_id, user.id, callback_url=callback_url, url_id=url_id,
        base_url=f"https://{request.base_url.hostname}")
    return RedirectResponse(url=url, status_code=HTTP_302_FOUND)


@appCompanyApi.post("/reportAuthorizeResult", summary="微风企通知我们授权结果", response_model=dict)
async def report_authorized(
        request: Request,
        query_db: AsyncSession = Depends(get_db),
        background_queue: BackgroundTasks = BackgroundTasks,
        orderNo: str = Form(..., description="微风企回调内容")
):
    form_data = await request.form()
    logger.info(f"授权结果回调数据: {form_data}")  # 使用逗号分隔字符串和变量
    background_queue.add_task(
        func=AppCompanyService.report_authorize_status_callback,
        query_db=query_db,
        **form_data
    )
    return {"reasonCode": "200", "reasonDesc": "通知成功", "reasonSuccess": "true"}


@appCompanyApi.post("/reportAuthorized", summary="微风企通知我们授权数据拉取完成", response_model=dict)
async def report_authorized_success(
        request: Request,
        query_db: AsyncSession = Depends(get_db),
        background_queue: BackgroundTasks = BackgroundTasks,
        orderNo: str = Form(..., description="微风企回调内容")
):
    form_data = await request.form()
    logger.info(f"拉取结果回调数据: {form_data}")  # 使用逗号分隔字符串和变量
    background_queue.add_task(func=AppCompanyService.report_authorized, query_db=query_db, **form_data)
    return {"reasonCode": "200", "reasonDesc": "通知成功", "reasonSuccess": "true"}


@appCompanyApi.post("/reportGenerated", summary="微风企通知我们报告生成完成", response_model=dict)
async def report_generated(
        query_db: AsyncSession = Depends(get_db),
        background_queue: BackgroundTasks = BackgroundTasks,
        data: dict = Body(..., description="微风企回调内容")
):
    logger.info(f"报告通知数据: {data}")
    AssertUtil.true_service(data, "回调内容不能为空")
    background_queue.add_task(func=AppCompanyService.weifengqi_report_generated, query_db=query_db, **data)
    return {"reasonCode": "200", "reasonDesc": "通知成功", "reasonSuccess": "true"}


@appCompanyApi.get("/regenerateFailReport", summary="重新通知Node端生成报告", response_model=bool)
async def regenerate_fail_report(
        query_db: AsyncSession = Depends(get_db),
        _: AppUserModel = Depends(AppUserService.get_current_app_vip_user)
):
    await AppCompanyService.notify_node_server(query_db)
    return ResponseUtil.success(data=True)


@appCompanyApi.get("/repullData", summary="ceshi", response_model=AppReportModel)
async def repullData(
        query_db: AsyncSession = Depends(get_db),
):
    await AppCompanyService.repull_wfq_data(query_db)
    return ResponseUtil.success(data=True)


@appCompanyApi.get("/repullReport", summary="ceshi", response_model=AppReportModel)
async def repullReport(
        query_db: AsyncSession = Depends(get_db),
):
    await AppCompanyService.repull_report_generated(query_db)
    return ResponseUtil.success(data=True)


@appCompanyApi.post("/authRequestResult", summary="授权给后台用户结果", response_model=None)
async def auth_to_user(
        query_db: AsyncSession = Depends(get_db),
        model: AuthRequestResultModel = Body(..., description="授权结果"),
        app_user: AppUserModel = Depends(AppUserService.get_current_app_vip_user),
        session_id: str = Query(None, description="会话session_id非必填,如果有session_id 那么会通知")
):
    await AppCompanyService.auth_to_user(query_db, app_user, model)
    if session_id:
        auth_requests = await AppCompanyDao.query_auth_request_by_ids(query_db, app_user.id, model.id)
        from utils.websokct_utils import websocket_clients, MessageModel
        for x in auth_requests:
            websocket = websocket_clients.get_client(x.user_id, False)
            if websocket:
                websocket.send_text(
                    MessageModel.md(
                        content="我同意了你的查看报告请求" if x.status == 2 else "我拒绝了你的查看报告请求",
                        from_user_id=app_user.id,
                        from_username=app_user.user_name, to_user_id=x.user_id,
                        session_id=session_id
                    )
                )
    return ResponseUtil.success()


@appCompanyApi.get("/queryReport", summary="查询报告列表", response_model=PageRespModel[AppReportModel])
async def query_report(
        query_db: AsyncSession = Depends(get_db),
        app_user: AppUserModel = Depends(AppUserService.get_current_app_user),
        model: AppReportQueryModel = Depends(AppReportQueryModel)
):
    model.user_id = app_user.id
    return ResponseUtil.success(data=await AppCompanyService.query_report(query_db, model, True, True))


@appCompanyApi.get("/repullWfqData/{report_id}", summary="重新拉取微风企数据", response_model=AppReportModel)
async def repull_wfq_data(
        query_db: AsyncSession = Depends(get_db),
        app_user: AppUserModel = Depends(AppUserService.get_current_app_vip_user),
        report_id: str = Path(..., description="报告ID")
):
    report = await AppCompanyService.get_report_model_by_id(query_db, report_id)
    if report and report.user_id == app_user.id:
        return ResponseUtil.success(
            data=await AppCompanyService.pull_wfq_data(query_db, report_id, report.company_id, user_id=app_user.id))
    return ResponseUtil.success()


@appCompanyApi.post('/updateReportContactBankStaffId/{report_id}', summary="更新报告", response_model=None)
async def update_report(
        query_db: AsyncSession = Depends(get_db),
        _: AppUserModel = Depends(AppUserService.get_current_app_user),
        report_id: str = Path(..., description="报告ID"),
        model: dict = Body(..., description="extend.contactBankStaffId")
):
    app_report = await AppCompanyService.get_report_model_by_id(query_db, report_id)
    if not app_report:
        return ResponseUtil.error(msg="报告不存在")
    if not app_report.extend:
        app_report.extend = {}
    if 'contactBankStaffId' not in app_report.extend:
        app_report.extend['contactBankStaffId'] = {}
    app_report.extend['contactBankStaffId'].update(model)
    await AppCompanyService.update_report(query_db, report_id,
                                          AppReportNodeUpdateModel.model_construct(extend=app_report.extend))


@appCompanyApi.get("/getReportPrecessStatus", summary="获取报告进度条状态值0-100", response_model=list)
async def getReportPrecessStatus(
        query_db: AsyncSession = Depends(get_db),
        user: AppUserModel = Depends(AppUserService.get_current_app_user)
):
    report_model = await AppCompanyService.query_report_process_stateByUserId(query_db, user.id)
    return ResponseUtil.success(data=report_model)
