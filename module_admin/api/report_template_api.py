from typing import List
from fastapi import APIRouter, Body, Depends, Path
from sqlalchemy.ext.asyncio import AsyncSession

from config.get_db import get_db
from module_admin.aspect.interface_auth import CheckUserInterfaceAuth
from module_admin.entity.vo.report_template_vo import FavoritesReqModel, FavoritesResModel, InterfaceListReqModel, InterfaceListResModel, InterfaceResModel, PrevReportTempInfoResModel, ReportTempConfigReqModel, ReportTempReqModel, ReportTemplateDataReqModel, ReportTemplateInfoResModel, ReportTemplateListReqModel, ReportTemplateListResModel, UpdReportTempReqModel
from module_admin.entity.vo.user_vo import CurrentUserModel
from module_admin.service.login_service import LoginService
from module_admin.service.report_template_service import ReportTemplateService
from module_app.entity.vo.app_common_vo import ValueLabelResModel
from utils.page_util import PageRespModel
from utils.response_util import ResponseUtil

reportTemplateApi = APIRouter(prefix="/report/template")

# 创建数据模板相关接口

@reportTemplateApi.get("/queryReportTemplateList", summary="根据条件查询报告模板列表", response_model=PageRespModel[ReportTemplateListResModel], 
                   dependencies=[Depends(CheckUserInterfaceAuth("::list"))])
async def query_report_template_list(
    model: ReportTemplateListReqModel = Depends(ReportTemplateListReqModel.as_query),
    _: CurrentUserModel = Depends(LoginService.get_current_user),
    query_db: AsyncSession = Depends(get_db)
):
    list = await ReportTemplateService.query_report_template_list(query_db, model)
    return ResponseUtil.success(data=list)

@reportTemplateApi.post("/updReportTemplateStatus", summary="报告模板开启关闭", 
                   dependencies=[Depends(CheckUserInterfaceAuth("::list"))])
async def upd_report_template_status(
    model: UpdReportTempReqModel = Body(..., description="接口开启关闭对象"),
    query_db: AsyncSession = Depends(get_db),
    current_user: CurrentUserModel = Depends(LoginService.get_current_user)
):
    await ReportTemplateService.upd_report_template_status(query_db, model, current_user.user.user_name)
    return ResponseUtil.success()

@reportTemplateApi.post("/saveReportTemplate", summary="保存报告模板信息")
async def save_report_template(
    model: ReportTempReqModel = Body(..., description="保存报告模板信息"),
    query_db: AsyncSession = Depends(get_db),
    current_user: CurrentUserModel = Depends(LoginService.get_current_user)
):
    template_id = await ReportTemplateService.save_report_template(query_db, model, current_user.user.user_name)
    return ResponseUtil.success(data=template_id)


@reportTemplateApi.post("/saveReportTemplateConfig", summary="保存报告模板配置信息")
async def save_report_template_config(
    model: ReportTempConfigReqModel = Body(..., description="保存报告模板配置信息"),
    query_db: AsyncSession = Depends(get_db),
    current_user: CurrentUserModel = Depends(LoginService.get_current_user)
):
    template_id = await ReportTemplateService.save_report_template_config(query_db, model, current_user.user.user_name)
    return ResponseUtil.success(data=template_id)

@reportTemplateApi.get("/queryReportTemplateInfo/{id}", summary="查询报告模板详情", response_model=ReportTemplateInfoResModel, 
                   dependencies=[Depends(CheckUserInterfaceAuth("::details"))])
async def query_report_template_Info(
    id: int = Path(..., description="报告模板id"),
    _: CurrentUserModel = Depends(LoginService.get_current_user),
    query_db: AsyncSession = Depends(get_db)
):
    report_template_info = await ReportTemplateService.query_report_template_Info(query_db, id)
    return ResponseUtil.success(data=report_template_info)

@reportTemplateApi.get("/queryReportTemplateHistoryList/{id}", summary="查询报告模板历史记录列表", response_model=List[ReportTemplateListResModel], 
                   dependencies=[Depends(CheckUserInterfaceAuth("::details"))])
async def query_report_template_history_list(
    id: int = Path(..., description="报告模板id"),
    _: CurrentUserModel = Depends(LoginService.get_current_user),
    query_db: AsyncSession = Depends(get_db)
):
    report_template_history_list = await ReportTemplateService.query_report_template_history_list(query_db, id)
    return ResponseUtil.success(data=report_template_history_list)

@reportTemplateApi.get("/queryReportTemplateHistoryInfo/{historyId}", summary="查询报告模板历史记录详情", response_model=ReportTemplateInfoResModel, 
                   dependencies=[Depends(CheckUserInterfaceAuth("::details"))])
async def query_report_template_history_Info(
    historyId: int = Path(..., description="报告模板历史记录id"),
    _: CurrentUserModel = Depends(LoginService.get_current_user),
    query_db: AsyncSession = Depends(get_db)
):
    report_template_history_info = await ReportTemplateService.query_report_template_history_Info(query_db, historyId)
    return ResponseUtil.success(data=report_template_history_info)

@reportTemplateApi.get("/getShowTypeList", summary="查询PDF展示类型列表", response_model=List[ValueLabelResModel])
async def query_pdf_show_type_list(
    _: CurrentUserModel = Depends(LoginService.get_current_user),
    query_db: AsyncSession = Depends(get_db)
):
    typeList = await ReportTemplateService.query_pdf_show_type_list(query_db)
    return ResponseUtil.success(data=typeList)

@reportTemplateApi.get("/previewReportTemplateInfo/{templateId}", summary="预览报告模板信息", response_model=List[PrevReportTempInfoResModel], 
                   dependencies=[Depends(CheckUserInterfaceAuth("::preview"))])
async def preview_report_template_Info(
    templateId: int = Path(..., description="报告模板id"),
    _: CurrentUserModel = Depends(LoginService.get_current_user),
    query_db: AsyncSession = Depends(get_db)
):
    preview_report_template_info = await ReportTemplateService.preview_report_template_Info(query_db, templateId)
    return ResponseUtil.success(data=preview_report_template_info)

# 数据模板检索相关接口

@reportTemplateApi.get("/queryAllInterfaceList", summary="查询所有接口列表", response_model=List[InterfaceResModel], 
                   dependencies=[Depends(CheckUserInterfaceAuth(":"))])
async def query_all_interface_list(
    _: CurrentUserModel = Depends(LoginService.get_current_user),
    query_db: AsyncSession = Depends(get_db)
):
    interfaceList = await ReportTemplateService.query_all_interface_list(query_db)
    return ResponseUtil.success(data=interfaceList)

@reportTemplateApi.get("/queryMyFavoritesList", summary="查询我的收藏列表", response_model=List[FavoritesResModel], 
                   dependencies=[Depends(CheckUserInterfaceAuth(":"))])
async def query_my_favorites_list(
    current_user: CurrentUserModel = Depends(LoginService.get_current_user),
    query_db: AsyncSession = Depends(get_db)
):
    favoritesList = await ReportTemplateService.query_my_favorites_list(query_db, current_user.user.user_id)
    return ResponseUtil.success(data=favoritesList)

@reportTemplateApi.post("/saveMyFavorites", summary="保存我的收藏信息")
async def save_my_favorites(
    model: FavoritesReqModel = Body(..., description="保存我的收藏信息"),
    query_db: AsyncSession = Depends(get_db),
    current_user: CurrentUserModel = Depends(LoginService.get_current_user)
):
    await ReportTemplateService.save_my_favorites(query_db, model, current_user.user)
    return ResponseUtil.success()

@reportTemplateApi.get("/queryInterfaceList", summary="根据条件查询接口列表", response_model=PageRespModel[InterfaceListResModel], 
                   dependencies=[Depends(CheckUserInterfaceAuth("::list"))])
async def query_interface_list_by_param(
    model: InterfaceListReqModel = Depends(InterfaceListReqModel.as_query),
    current_user: CurrentUserModel = Depends(LoginService.get_current_user),
    query_db: AsyncSession = Depends(get_db)
):
    list = await ReportTemplateService.query_interface_list_by_param(query_db, model, current_user.user.user_id)
    return ResponseUtil.success(data=list)

# 提供给企小叮小程序相关接口

@reportTemplateApi.post("/queryReportTemplateData", summary="查询模板相关数据信息")
async def query_report_template_data(
    model: ReportTemplateDataReqModel = Body(..., description="模板相关数据请求对象"),
    query_db: AsyncSession = Depends(get_db),
    _: CurrentUserModel = Depends(LoginService.get_current_user)
):
    result = await ReportTemplateService.query_report_template_data(query_db, model)
    return ResponseUtil.success(data=result)