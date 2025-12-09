from fastapi import APIRouter, Depends, Request, Body, Path
from sqlalchemy.ext.asyncio import AsyncSession

from config.get_db import get_db
from module_admin.entity.vo.user_vo import CurrentUserModel
from module_admin.service.login_service import LoginService
from module_app.entity.vo.app_agent_vo import AppAgentModel, AppAgentQueryModel, AppAgentAddModel, AppAgentUpdateModel
from module_app.service.app_agent_service import AppAgentService
from utils.page_util import PageResponseModel
from utils.response_util import ResponseUtil

sysAgentApi = APIRouter(prefix='/system/app/agent')


@sysAgentApi.get("/query", summary="获取agent列表", response_model=PageResponseModel)
async def query_agent_list(
        request: Request,
        query: AppAgentQueryModel = Depends(AppAgentQueryModel.as_query),
        db: AsyncSession = Depends(get_db)
):
    return await AppAgentService.query(db, query, is_page=True)


@sysAgentApi.post("/add", summary="添加智能体", response_model=AppAgentModel)
async def add(
        request: Request,
        add_agent: AppAgentAddModel = Body(..., description='添加agent'),
        db: AsyncSession = Depends(get_db),
        current_user: CurrentUserModel = Depends(LoginService.get_current_user),
):
    return ResponseUtil.success(data=await AppAgentService.add(db, add_agent, current_user.user.user_name))


@sysAgentApi.post("/update", summary="修改智能体", response_model=AppAgentModel)
async def update(
        request: Request,
        update_agent: AppAgentUpdateModel = Body(..., description='修改agent'),
        db: AsyncSession = Depends(get_db),
        current_user: CurrentUserModel = Depends(LoginService.get_current_user),
):
    return ResponseUtil.success(data=await AppAgentService.update(
        db,
        update_agent,
        current_user.user.user_name
    ))


@sysAgentApi.get("/get/{id}", summary="获取智能体", response_model=AppAgentModel)
async def update(
        request: Request,
        id: str = Path(..., description='agent id'),
        db: AsyncSession = Depends(get_db),
        current_user: CurrentUserModel = Depends(LoginService.get_current_user)
):
    return ResponseUtil.success(data=await AppAgentService.get_model_by_id(db, id))
