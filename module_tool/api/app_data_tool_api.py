from io import BytesIO

from fastapi import APIRouter, Query, Depends, UploadFile, File, HTTPException, Body
from markitdown import MarkItDown
from requests.models import Response
from sqlalchemy.ext.asyncio import AsyncSession

from config.env import TianYanChaConfig
from config.get_db import get_db
from module_admin.entity.vo.data_manage_vo import TycInterfaceReqModel, TycInterfaceToolReqModel
from module_admin.entity.vo.user_vo import CurrentUserModel
from module_admin.service.data_manage_service import DataManageService
from module_admin.service.login_service import LoginService
from module_admin.service.report_template_service import ReportTemplateService
from module_app.entity.vo.app_company_vo import ApiUrlQueryModel, ApiUrlCountQueryModel
from module_app.entity.vo.app_user_vo import AppUserModel
from module_app.service.app_business_detail_service import AppBusinessDetailsService
from module_app.service.app_company_details_service import AppCompanyDetailsService
from module_app.service.app_user_service import AppUserService
from module_tool.util.constans import *
from module_tool.util.function_business_data_util import native_parse_docx, logger
from module_tool.util.response_business_model import ParseDocFileResponse, StandardResponseModels
from module_tool.util.function_business_data_util import native_parse_docx, native_parse_xlsx
from module_tool.util.response_models import StandardResponseModel
from utils.common_util import AssertUtil
from utils.page_util import PageResponseModel, PageRespModel
from utils.response_util import ResponseUtil

appDataToolApi = APIRouter(prefix='/app/appDataToolApi')


# 授权非授权数据


# @appDataToolApi.get('/fullCompanyInfo', summary='融资模版信息', description='获取所有融资相关信息',
#                     operation_id="融资模版信息", response_model=StandardResponseModel)
# async def get_un_authorization_info(
#         companyCode: str = Query(..., description="公司统一信用代码"),
#         companyName: str = Query(None, description="公司名称"),
#         current_user: AppUserModel = Depends(AppUserService.get_current_app_user),
#         query_db: AsyncSession = Depends(get_db),
# ):
#     #  通过 当前用户id app_userCompany查 查他的 auth是0还是1
#     token = TianYanChaConfig.TIANYAN_TOKEN
#     logger.info("我执行了app_Data_tool里面的方法获取数据")
#     """
#     获取所有非授权/授权企业信息
#     """
#     combined_data, authid = await AppCompanyDetailsService.get_or_fetch_data_auth_anAuth(
#         query_db=query_db,
#         companyCode=companyCode,
#         companyName=companyName,
#         token=token,
#         userId=current_user.id
#     )
#     AssertUtil.true_service(combined_data is not None and authid is not None, "数据未找到")
#     return ResponseUtil.success(data=combined_data, dict_content={"authId": authid})


@appDataToolApi.post('/parseDocFile', summary='解析文本文件', response_model=ParseDocFileResponse)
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


@appDataToolApi.get('/finialEightReport', summary='报告', description='根据报告类型获取需要的融资报告',
                    operation_id="融资报告")
async def get_authReport(
        query_db: AsyncSession = Depends(get_db),
        current_user: AppUserModel = Depends(AppUserService.get_current_app_user),
        companyCode: str = Query(..., description="公司统一信用代码"),
        reportType: str = Query(None, description="报告类型"),
):
    reportData, authid = await AppBusinessDetailsService.get_report_by_OrderNo_split_reportType(
        query_db=query_db,
        companyCode=companyCode,
        userId=current_user.id,
        reportType=reportType
    )

    return ResponseUtil.success(data=reportData, dict_content={"authId": authid})


# @appDataToolApi.get('/fullAuthInfo',
# summary='i授权', description='授权',
#                 rt_tax    operation_id="授权")
# async def get_authorization_info(
#         # response_model=StandardResponseModel
#         companyCode: str = Query(..., description="公司统一信用代码"),
#         orderNo: str = Query(..., description="公司统一信用代码"),
#         current_user: AppUserModel = Depends(AppUserService.get_current_app_user),
#         query_db: AsyncSession = Depends(get_db),
# ):
#     """
#     获取所有非授权/授权企业信息
#     """
#     try:
#         await AppCompanyDetailsService.get_or_fetch_data_auth_anAuth(
#             query_db=query_db,
#             companyCode=companyCode,
#             orderNo=orderNo,
#             userId=current_user.id
#         )
#         return {"message": "拉取数据成功"}
#     except Exception as e:
#         logger.error(f"Error updating report for companyCode {companyCode}: {str(e)}")
#         raise HTTPException(status_code=500, detail=f"Error updating report: {str(e)}")


@appDataToolApi.get("/apiApiCallInfo",
                    summary="分页获取api数据接口调用情况",
                    response_model=PageRespModel[dict])
async def getApiCallInfo(
        model: ApiUrlQueryModel = Depends(ApiUrlQueryModel.as_query),
        query_db: AsyncSession = Depends(get_db),
        current_user: CurrentUserModel = Depends(LoginService.get_current_user)
):
    return ResponseUtil.success(
        data=await AppBusinessDetailsService.getApiCallInfo(
            query_db=query_db,
            model=model,
            is_page=True
        ),
        msg="success"
    )


@appDataToolApi.get("/apiCallCostSum",
                    summary="调用接口总数，全用户调用价钱")
async def getApiCallCostSum(
        query_db: AsyncSession = Depends(get_db),
        current_user: CurrentUserModel = Depends(LoginService.get_current_user)
):
    return ResponseUtil.success(
        data=await AppBusinessDetailsService.getApiCallCostSum(
            query_db=query_db
        ),
        msg="success"
    )


@appDataToolApi.get("/apiCallCostCount",
                    summary="按照用户或者url分组查询api调用费用和次数",
                    response_model=PageRespModel[dict])
async def getApiCallCostCount(
        model: ApiUrlCountQueryModel = Depends(ApiUrlCountQueryModel.as_query),
        query_db: AsyncSession = Depends(get_db),
        current_user: CurrentUserModel = Depends(LoginService.get_current_user)
):
    return ResponseUtil.success(
        data=await AppBusinessDetailsService.getApiCallCost(
            query_db=query_db,
            model=model,
            is_page=True
        ),
        msg="success"
    )


@appDataToolApi.get('/updateUserAuthId',
                    summary="更新用户授权id",
                    operation_id="更新用户授权id 0或1")
async def updateUserAuthId(
        current_user: AppUserModel = Depends(AppUserService.get_current_app_user),
        query_db: AsyncSession = Depends(get_db),
        auth_id: int = Query(..., description="授权id")
):
    return ResponseUtil.success(
        data=await AppBusinessDetailsService.updateUserAuthId(
            query_db=query_db,
            companyCode='91110105MACJHKK43X',
            userId=current_user.id,
            auth_id=auth_id
        ),
        msg="success"
    )


@appDataToolApi.get('/businessFullCompanyInfo', summary='工商报告模版信息', description='工商报告模版信息',
                    operation_id="工商报告模版信息", response_model=StandardResponseModels)
async def get_un_authorization_business_info(
        companyCode: str = Query(..., description="公司统一信用代码"),
        companyName: str = Query(None, description="公司名称"),
        financingReport: int = Query(None, description="融资报告"),
        current_user: AppUserModel = Depends(AppUserService.get_current_app_user),
        query_db: AsyncSession = Depends(get_db),
):
    #  通过 当前用户id app_userCompany查 查他的 auth是0还是1
    token = TianYanChaConfig.TIANYAN_TOKEN
    logger.info("我执行了工商报告 里面的方法获取数据")
    """
    获取所有非授权/授权企业信息
    """
    combined_data, authid = await AppBusinessDetailsService.get_or_fetch_data_auth_anAuth(
        query_db=query_db,
        companyCode=companyCode,
        companyName=companyName,
        financing_report=financingReport,
        token=token,
        userId=current_user.id
    )
    AssertUtil.true_service(combined_data is not None and authid is not None, "数据未找到")
    return ResponseUtil.success(data=combined_data, dict_content={"authId": authid})


@appDataToolApi.get('/newFullAuthInfo', summary='新授权数据接口', description='新授权接口',
                    operation_id="新授权")
async def get_new_authorization_info(
        # response_model=StandardResponseModel
        companyCode: str = Query(..., description="公司统一信用代码"),
        orderNo: str = Query(..., description="订单号"),
        current_user: AppUserModel = Depends(AppUserService.get_current_app_user),
        query_db: AsyncSession = Depends(get_db),
):
    """
    获取所有新非授权/授权企业信息
    """

    combined_data, authid = await AppBusinessDetailsService.get_or_fetch_data_auth_anAuth(
        query_db=query_db,
        companyCode=companyCode,
        orderNo=orderNo,
        userId=current_user.id
    )

    AssertUtil.true_service(combined_data is not None and authid is not None, "数据未找到")
    return ResponseUtil.success(data=combined_data, dict_content={"authId": authid})


@appDataToolApi.post('/tya', description='调用天眼查接口')
async def query_tya(
        model: TycInterfaceToolReqModel = Body(..., description='接口参数对象'),
        current_user: AppUserModel = Depends(AppUserService.get_current_app_user),
        query_db: AsyncSession = Depends(get_db),
):
    try:
        # result = await DataManageService.tycInterfaceReq_tool(query_db, model, current_user.id)
        # 使用模版创建，不能直接调用天眼查接口，需要调用【亚东】方法
        result = await ReportTemplateService.query_report_template_data_req(query_db, current_user.id,
                                                                            model.company_name, model.company_code,
                                                                            model.templateId)
        return ResponseUtil.success(data=result)
    except Exception as e:
        logger.error(f"Error : {str(e)}")
        return ResponseUtil.failure(msg="Error："+str(e))
