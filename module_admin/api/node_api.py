from sqlalchemy.orm.exc import StaleDataError

from module_admin.entity.vo.user_vo import UserModel
from module_app.entity.vo.app_agent_vo import KnowledgeQueryModel
from module_app.entity.vo.app_chat_vo import AppMessageQueryModel
from module_app.entity.vo.app_company_vo import AppReportModel, AppReportNodeUpdateModel
from module_app.service.app_chat_service import AppChatService
from module_app.service.app_company_details_service import AppCompanyDetailsService
from module_app.service.app_company_service import AppCompanyService
from module_tool.util.function_data_util import native_parse_docx, native_parse_xlsx
from module_tool.util.response_models import StandardResponseModel, ParseDocFileResponse
from module_tool.util.retry_util import cls_retry
from utils.log_util import logger
from utils.page_util import PageRespModel
from utils.response_util import ResponseUtil
from module_app.service.huoshan_service import huoshan_client
from io import BytesIO
from fastapi import APIRouter, Query, Depends, UploadFile, File, Body, Path
from markitdown import MarkItDown
from requests.models import Response
from sqlalchemy.ext.asyncio import AsyncSession
from config.env import TianYanChaConfig
from config.get_db import get_db
from module_admin.service.login_service import LoginService
from module_app.service.app_business_detail_service import AppBusinessDetailsService
from module_tool.util.response_business_model import ParseDocFileResponse, StandardResponseModels
from module_tool.util.function_business_data_util import native_parse_docx, native_parse_xlsx, logger
from utils.common_util import AssertUtil

nodeApi = APIRouter(prefix='/node')


@nodeApi.post("/report/update/{report_id}", summary="更新报告",
              response_model=AppReportModel)
async def update_report(
        report_id: str = Path(..., description="报告ID"),
        query_db: AsyncSession = Depends(get_db),
        model: AppReportNodeUpdateModel = Body(..., description="报告内容"),
        user: UserModel = Depends(LoginService.get_current_user_basic)
):
    # max_retry_times = 3
    # retry_times = 0
    # while True:
    #     try:
    #         await AppCompanyService.update_report(query_db, report_id, model, user[0].user_name)
    #         break
    #     except StaleDataError as e:
    #         logger.error(f"重试失败,继续重试,{retry_times},report_id:{report_id}")
    #         retry_times += 1
    #         if retry_times >= max_retry_times:
    #             raise e
    #相当于给update_report 加了个注解cls_retry(retry_times=2, retry_delay=2000) 然后调用 AppCompanyService.update_report
    await cls_retry(retry_times=2, retry_delay=200)(AppCompanyService.update_report)(query_db, report_id, model, user[0].user_name)
    return ResponseUtil.success(data=await AppCompanyService.get_report_model_by_id(query_db, report_id))


@nodeApi.get("/report/get/{report_id}", summary="获取报告", response_model=AppReportModel)
async def get_report(
        report_id: str = Path(..., description="报告ID"),
        query_db: AsyncSession = Depends(get_db),
        _: UserModel = Depends(LoginService.get_current_user_basic)
):
    report = await AppCompanyService.get_report_model_by_id(query_db, report_id)
    AssertUtil.true_service(report, "报告不存在")
    return ResponseUtil.success(data=report)


@nodeApi.get("/fullCompanyInfo", summary='融资模版信息', description='获取所有融资相关信息',
             operation_id="融资模版信息", response_model=StandardResponseModel)
async def get_full_company_info(
        companyCode: str = Query(..., description="公司统一信用代码"),
        companyName: str = Query(None, description="公司名称"),
        reportId: str = Query(..., description="报告ID"),
        _: UserModel = Depends(LoginService.get_current_user_basic),
        query_db: AsyncSession = Depends(get_db),
):
    token = TianYanChaConfig.TIANYAN_TOKEN
    """
    获取所有非授权/授权企业信息
    """
    app_report = await AppCompanyService.get_report_model_by_id(query_db, reportId)
    AssertUtil.true_service(app_report, "报告不存在")
    logger.info("我执行了Node里面的方法获取数据")
    combined_data, authid = await AppCompanyDetailsService.get_or_fetch_data_auth_anAuth(
        query_db=query_db,
        companyCode=companyCode,
        companyName=companyName,
        token=token,
        userId=app_report.user_id
    )
    AssertUtil.true_service(combined_data is not None and authid is not None, "数据未找到")
    return ResponseUtil.success(data=combined_data, dict_content={"authId": authid})


@nodeApi.get("/businessFullCompanyInfo", summary='工商报告模版信息', description='获取工商报告相关信息',
             operation_id="工商报告模版信息Node", response_model=StandardResponseModels)
async def get_business_full_company_info(
        companyCode: str = Query(..., description="公司统一信用代码"),
        companyName: str = Query(None, description="公司名称"),
        reportId: str = Query(..., description="报告ID"),
        financingReport: int = Query(None, description="融资报告字段"),
        _: UserModel = Depends(LoginService.get_current_user_basic),
        query_db: AsyncSession = Depends(get_db),
):
    token = TianYanChaConfig.TIANYAN_TOKEN
    """
    获取所有非授权/授权企业信息
    """
    app_report = await AppCompanyService.get_report_model_by_id(query_db, reportId)
    AssertUtil.true_service(app_report, "报告不存在")
    logger.info("我执行了Node里面的方法获取数据")
    combined_data, authid = await AppBusinessDetailsService.get_or_fetch_data_auth_anAuth(
        query_db=query_db,
        companyCode=companyCode,
        companyName=companyName,
        financing_report=financingReport,
        token=token,
        userId=app_report.user_id
    )
    AssertUtil.true_service(combined_data is not None and authid is not None, "数据未找到")
    return ResponseUtil.success(data=combined_data, dict_content={"authId": authid})


@nodeApi.get('/finialEightReport', summary='报告', description='根据报告类型获取需要的融资报告',
             operation_id="finialReport")
async def get_authReport_infos(
        query_db: AsyncSession = Depends(get_db),
        _: UserModel = Depends(LoginService.get_current_user_basic),
        companyCode: str = Query(..., description="公司统一信用代码"),
        reportType: str = Query(None, description="报告类型"),
        reportId: str = Query(None, description="订单号"),
):
    app_report = await AppCompanyService.get_report_model_by_id(query_db, reportId)
    AssertUtil.true_service(app_report, "报告不存在")
    logger.info("我执行了Node里面的方法获取数据")
    reportData, authid = await AppBusinessDetailsService.get_report_by_OrderNo_split_reportType(
        query_db=query_db,
        companyCode=companyCode,
        userId=app_report.user_id,
        reportType=reportType
    )

    return ResponseUtil.success(data=reportData, dict_content={"authId": authid})


@nodeApi.get("/login", summary="验证登录,后台的账号密码", response_model=None)
async def login(user: UserModel = Depends(LoginService.get_current_user_basic)):
    user = user[0].__dict__
    del user['password']
    return ResponseUtil.success(data=user)


@nodeApi.post("/knowledge", summary="知识库", response_model=None)
async def knowledge(
        _: UserModel = Depends(LoginService.get_current_user_basic),
        model: KnowledgeQueryModel = Body(None, description="知识库查询"),
):
    return ResponseUtil.success(data=await huoshan_client.query_knowledgebase(model))


@nodeApi.post('/parseDocFile', summary='解析文本文件', response_model=ParseDocFileResponse)
async def parse_doc_file(
        file: UploadFile = File(..., description="文件"),
):
    parsed_text = ""
    # 读取文件内容（二进制数据）
    content = await file.read()
    if file.filename.endswith('.xlsx'):
        parsed_text = native_parse_xlsx(BytesIO(content))
    else:
        md = MarkItDown()  # Set to True to enable plugins
        # 创建一个类似 requests.Response 的对象
        response = Response()
        response._content = content
        response.status_code = 200
        response.raw = BytesIO(content)  # 初始化 raw 属性
        # response.raw = file.headers.raw  # 初始化 raw 属性
        result = md.convert(response)
        parsed_text = result.text_content
        if file.filename.endswith('.docx') and parsed_text.startswith('Content from the zip file'):
            parsed_text = native_parse_docx(BytesIO(content))
    return ParseDocFileResponse(text=parsed_text)

@nodeApi.get("/message/query", summary="查询会话历史记录", response_model=PageRespModel[dict])
async def query_chat_history(
        model: AppMessageQueryModel = Depends(AppMessageQueryModel.as_query),
        query_db: AsyncSession = Depends(get_db),
        _: UserModel = Depends(LoginService.get_current_user_basic),
        userId: str | None = Query(default=None, description="用户ID"),
        expertId: str | None = Query(default=None, description="专家ID")
):
    # 从当前用户对象中获取专家ID》》【手机版用？这里的expertId应该是普通用户id，待查，看是否要重写加另一套逻辑】
    expertId = str(_.user.user_id) if _.user else None
    return ResponseUtil.success(
        data=await AppChatService.query_chat_history_admin(
            db=query_db,
            model=model,
            is_page=False,
            user_id = userId,#用户id
            expert_id = expertId#专家id
        ),
        msg="success"
    )
