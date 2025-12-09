from typing import List
from fastapi import APIRouter, Body, Depends, Path, Request
from sqlalchemy.ext.asyncio import AsyncSession

from config.get_db import get_db
from module_admin.aspect.interface_auth import CheckUserInterfaceAuth
from module_admin.entity.vo.data_manage_vo import TycInterfaceFieldReqModel, TycInterfaceInfoReqModel, TycInterfaceInfoResModel, TycInterfaceListReqModel, TycInterfaceListResModel, TycInterfaceReqModel, TycReturnFieldResModel, WfqInterfaceFieldReqModel, WfqInterfaceInfoReqModel, WfqInterfaceInfoResModel, WfqInterfaceListReqModel, WfqInterfaceListResModel, WfqInterfaceReqModel, WfqReturnFieldResModel
from module_admin.entity.vo.user_vo import CurrentUserModel
from module_admin.service.data_manage_service import DataManageService
from module_admin.service.login_service import LoginService
from module_app.entity.vo.app_common_vo import SysDictResModel, ValueLabelResModel
from utils.page_util import PageRespModel
from utils.response_util import ResponseUtil

dataManageApi = APIRouter(prefix='/dataCenter/manage')

# 天眼查接口

@dataManageApi.get("/queryTycErrorCodeList", summary="查询天眼查错误代码列表", response_model=List[SysDictResModel], 
                   dependencies=[Depends(CheckUserInterfaceAuth('dataCenter:golden:details'))])
async def query_tyc_error_code_list(
    _: CurrentUserModel = Depends(LoginService.get_current_user),
    query_db: AsyncSession = Depends(get_db)
):
    errorCodeList = await DataManageService.queryTycErrorCodeList(query_db)
    return ResponseUtil.success(data=errorCodeList)

@dataManageApi.get("/getTycSpecialTypeList/{showId}", summary="查询天眼查类型列表", response_model=List[ValueLabelResModel], 
                   dependencies=[Depends(CheckUserInterfaceAuth('dataCenter:golden:details'))])
async def query_tyc_special_type_list(
    showId: str = Path(..., description='数据接口编号'),
    _: CurrentUserModel = Depends(LoginService.get_current_user),
    query_db: AsyncSession = Depends(get_db)
):
    typeList = await DataManageService.queryTycDictList(query_db, showId)
    return ResponseUtil.success(data=typeList)

@dataManageApi.get("/queryTycInterfaceList", summary="查询天眼查接口列表", response_model=PageRespModel[TycInterfaceListResModel], 
                   dependencies=[Depends(CheckUserInterfaceAuth('dataCenter:golden:list'))])
async def query_tyc_interface_list(
    model: TycInterfaceListReqModel = Depends(TycInterfaceListReqModel.as_query),
    _: CurrentUserModel = Depends(LoginService.get_current_user),
    query_db: AsyncSession = Depends(get_db)
):
    list = await DataManageService.queryTycInterfaceList(query_db, model)
    return ResponseUtil.success(data=list)

@dataManageApi.get("/queryTycInterfaceInfo/{showId}/{selType}", summary="查询天眼查接口详情", response_model=TycInterfaceInfoResModel, 
                   dependencies=[Depends(CheckUserInterfaceAuth('dataCenter:golden:details'))])
async def query_tyc_interface_Info(
    showId: str = Path(..., description='数据接口编号'),
    selType: str = Path(..., description='查询分类（初始化为0，从列表中选择）'),
    _: CurrentUserModel = Depends(LoginService.get_current_user),
    query_db: AsyncSession = Depends(get_db)
):
    tycInterfaceInfo = await DataManageService.queryTycInterfaceInfo(query_db, showId, selType)
    return ResponseUtil.success(data=tycInterfaceInfo)

@dataManageApi.get("/getTycSpecialReturnFieldList/{showId}/{selType}", summary="查询天眼查特殊接口返回字段", response_model=List[TycReturnFieldResModel], 
                   dependencies=[Depends(CheckUserInterfaceAuth('dataCenter:golden:details'))])
async def query_tyc_interface_Info(
    showId: str = Path(..., description='数据接口编号'),
    selType: str = Path(..., description='查询分类（初始化为0，从列表中选择）'),
    _: CurrentUserModel = Depends(LoginService.get_current_user),
    query_db: AsyncSession = Depends(get_db)
):
    returnList = await DataManageService.getTycSpecialReturnFieldList(query_db, showId, selType)
    return ResponseUtil.success(data=returnList)

@dataManageApi.post("/updTycStatus", summary="天眼查接口开启关闭", 
                   dependencies=[Depends(CheckUserInterfaceAuth('dataCenter:golden:list'))])
async def upd_tyc_status(
    model: TycInterfaceInfoReqModel = Body(..., description='接口开启关闭对象'),
    query_db: AsyncSession = Depends(get_db),
    current_user: CurrentUserModel = Depends(LoginService.get_current_user)
):
    await DataManageService.updTycStatus(query_db, model, current_user.user.user_name)
    return ResponseUtil.success()

@dataManageApi.get("/queryTycReturnFieldList/{showId}", summary="查询天眼查返回字段列表", response_model=List[TycReturnFieldResModel], 
                   dependencies=[Depends(CheckUserInterfaceAuth('dataCenter:golden:details'))])
async def query_tyc_return_field_list(
    showId: str = Path(..., description='数据接口编号'),
    _: CurrentUserModel = Depends(LoginService.get_current_user),
    query_db: AsyncSession = Depends(get_db)
):
    returnList = await DataManageService.queryTycReturnFieldList(query_db, showId)
    return ResponseUtil.success(data=returnList)

@dataManageApi.post("/updTycFieldStatus", summary="天眼查接口字段开启关闭", 
                   dependencies=[Depends(CheckUserInterfaceAuth('dataCenter:golden:details'))])
async def upd_tyc_field_status(
    model: TycInterfaceFieldReqModel = Body(..., description='接口字段开启关闭对象'),
    query_db: AsyncSession = Depends(get_db),
    current_user: CurrentUserModel = Depends(LoginService.get_current_user)
):
    await DataManageService.updTycFieldStatus(query_db, model, current_user.user.user_name)
    return ResponseUtil.success()

@dataManageApi.post("/tycInterfaceReq", summary="天眼查接口请求", 
                   dependencies=[Depends(CheckUserInterfaceAuth('dataCenter:golden:invoke'))])
async def tyc_interface_req(
    model: TycInterfaceReqModel = Body(..., description='接口参数对象'),
    query_db: AsyncSession = Depends(get_db),
    current_user: CurrentUserModel = Depends(LoginService.get_current_user)
):
    result = await DataManageService.tycInterfaceReq(query_db, model, current_user.user)
    return ResponseUtil.success(data=result)

# 微风企接口

@dataManageApi.get("/queryWfqInterfaceList", summary="查询微风企接口列表", response_model=PageRespModel[WfqInterfaceListResModel], 
                   dependencies=[Depends(CheckUserInterfaceAuth('dataCenter:wfq:list'))])
async def query_Wfq_interface_list(
    model: WfqInterfaceListReqModel = Depends(WfqInterfaceListReqModel.as_query),
    _: CurrentUserModel = Depends(LoginService.get_current_user),
    query_db: AsyncSession = Depends(get_db)
):
    list = await DataManageService.queryWfqInterfaceList(query_db, model)
    return ResponseUtil.success(data=list)

@dataManageApi.get("/queryWfqInterfaceInfo/{showId}", summary="查询微风企接口详情", response_model=WfqInterfaceInfoResModel, 
                   dependencies=[Depends(CheckUserInterfaceAuth('dataCenter:wfq:details'))])
async def query_Wfq_interface_Info(
    showId: str = Path(..., description='数据接口编号'),
    _: CurrentUserModel = Depends(LoginService.get_current_user),
    query_db: AsyncSession = Depends(get_db)
):
    wfqInterfaceInfo = await DataManageService.queryWfqInterfaceInfo(query_db, showId)
    return ResponseUtil.success(data=wfqInterfaceInfo)

@dataManageApi.post("/updWfqStatus", summary="微风企接口开启关闭", 
                   dependencies=[Depends(CheckUserInterfaceAuth('dataCenter:wfq:list'))])
async def upd_Wfq_status(
    model: WfqInterfaceInfoReqModel = Body(..., description='接口开启关闭对象'),
    query_db: AsyncSession = Depends(get_db),
    current_user: CurrentUserModel = Depends(LoginService.get_current_user)
):
    await DataManageService.updWfqStatus(query_db, model, current_user.user.user_name)
    return ResponseUtil.success()

@dataManageApi.get("/queryWfqReturnFieldList/{showId}/{specialSign}", summary="查询微风企返回字段列表", response_model=List[WfqReturnFieldResModel], 
                   dependencies=[Depends(CheckUserInterfaceAuth('dataCenter:wfq:details'))])
async def query_Wfq_return_field_list(
    showId: str = Path(..., description='数据接口编号'),
    specialSign: str = Path(..., description='特殊标记（true：特殊标签接口；false：普通接口）'),
    _: CurrentUserModel = Depends(LoginService.get_current_user),
    query_db: AsyncSession = Depends(get_db)
):
    returnList = await DataManageService.queryWfqReturnFieldList(query_db, showId, specialSign)
    return ResponseUtil.success(data=returnList)

@dataManageApi.post("/updWfqFieldStatus", summary="微风企接口字段开启关闭", 
                   dependencies=[Depends(CheckUserInterfaceAuth('dataCenter:wfq:details'))])
async def upd_Wfq_field_status(
    model: WfqInterfaceFieldReqModel = Body(..., description='接口字段开启关闭对象'),
    query_db: AsyncSession = Depends(get_db),
    current_user: CurrentUserModel = Depends(LoginService.get_current_user)
):
    await DataManageService.updWfqFieldStatus(query_db, model, current_user.user.user_name)
    return ResponseUtil.success()

@dataManageApi.post("/wfqInterfaceReq", summary="微风企接口请求", 
                   dependencies=[Depends(CheckUserInterfaceAuth('dataCenter:wfq:invoke'))])
async def tyc_interface_req(
    model: WfqInterfaceReqModel = Body(..., description='接口参数对象'),
    query_db: AsyncSession = Depends(get_db),
    current_user: CurrentUserModel = Depends(LoginService.get_current_user)
):
    result = await DataManageService.wfqInterfaceReq(query_db, model, current_user.user)
    return ResponseUtil.success(data=result)
