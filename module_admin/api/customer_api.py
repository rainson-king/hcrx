from fastapi import APIRouter, Depends, Path
from pydantic_validation_decorator import ValidateFields
from sqlalchemy.ext.asyncio import AsyncSession

from config.enums import BusinessType
from config.get_db import get_db
from module_admin.aspect.data_scope import GetDataScope
from module_admin.aspect.interface_auth import CheckUserInterfaceAuth
from module_admin.entity.vo.user_vo import CustomerInfoModel, CurrentUserModel, AddCustomerModel, EditCustomerModel, \
    DeleteCustomerModel, UserPageQueryModel, CustomerPageQueryModel, BooleanModel
from module_admin.service.login_service import LoginService
from module_admin.annotation.log_annotation import Log
from fastapi import APIRouter, Depends, File, Form, Query, Request, UploadFile

from module_admin.service.user_service import UserService

from module_tool.util.function_business_data_util import logger
from utils.page_util import PageResponseModel
from utils.response_util import ResponseUtil

customerApi = APIRouter(prefix='/system/customer')


@customerApi.post('/addCustomer', summary='新增客服', response_model=AddCustomerModel)
@Log(title='客服管理', business_type=BusinessType.INSERT)
async def add_customer_user(
        request: Request,
        add_customer: AddCustomerModel,
        query_db: AsyncSession = Depends(get_db),
        current_user: CurrentUserModel = Depends(LoginService.get_current_user)
):
    add_customer_result = await UserService.add_customer_services(query_db, add_customer)

    return ResponseUtil.success(msg=add_customer_result.message)


@customerApi.get("/bindCustomer", summary='查询当前用户是否绑定客服')
async def bind_customer_user(
        request: Request,
        query_db: AsyncSession = Depends(get_db),
        current_user: CurrentUserModel = Depends(LoginService.get_current_user)
):
    bind_customer_result = await UserService.check_customer_bound_services(query_db, current_user)
    if bind_customer_result.message == '已绑定客服':
        return ResponseUtil.success(data=True, msg=bind_customer_result.message)
    else:
        return ResponseUtil.success(data=False, msg=bind_customer_result.message)


@customerApi.put('/editCustomer', summary='修改客服', response_model=EditCustomerModel)
@Log(title='客服管理', business_type=BusinessType.UPDATE)
async def edit_customer_user(
        request: Request,
        edit_customer: EditCustomerModel,
        customer_id: int = Query(..., description='客服ID'),
        query_db: AsyncSession = Depends(get_db),
        current_user: CurrentUserModel = Depends(LoginService.get_current_user)
):
    edit_customer_result = await UserService.edit_customer_services(query_db, edit_customer, customer_id)
    logger.info(edit_customer_result.message)

    return ResponseUtil.success(msg=edit_customer_result.message)


@customerApi.delete('/{customer_ids}', summary='删除客服', response_model=DeleteCustomerModel)
@Log(title='客服管理', business_type=BusinessType.DELETE)
async def delete_customer_user(
        request: Request,
        customer_ids: str,
        query_db: AsyncSession = Depends(get_db),
        current_user: CurrentUserModel = Depends(LoginService.get_current_user),
):
    delete_customer = DeleteCustomerModel(customerIds=customer_ids)
    delete_customer_result = await UserService.delete_customer_services(query_db, delete_customer)

    logger.info(delete_customer_result.message)

    return ResponseUtil.success(msg=delete_customer_result.message)


@customerApi.get("/customerInfoList", summary="查询当前客服列表信息", response_model=PageResponseModel)
async def query_customer_service(
        request: Request,
        customer_page_query: CustomerPageQueryModel = Depends(CustomerPageQueryModel.as_query),
        query_db: AsyncSession = Depends(get_db),
):
    customer_page_query_result = await UserService.get_sysCustomer_list(query_db, customer_page_query,
                                                                        is_page=True)

    return ResponseUtil.success(model_content=customer_page_query_result)


@customerApi.get('/{customer_id}', summary="查询当前客服信息", response_model=EditCustomerModel)
async def query_customer_service(
        request: Request,
        query_db: AsyncSession = Depends(get_db),
        current_user: CurrentUserModel = Depends(LoginService.get_current_user),
        customer_id: int = Path(..., description='客服ID'),
):
    customer_info_result = await UserService.get_customer_info_services(query_db, customer_id)

    return ResponseUtil.success(model_content=customer_info_result)
