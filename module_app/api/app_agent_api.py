from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from config.get_db import get_db
from module_app.entity.vo.app_agent_vo import AppAgentModel, AppAgentQueryModel
from module_app.service.app_agent_service import AppAgentService
from module_app.service.app_user_service import AppUserService
from utils.response_util import ResponseUtil

appAgentApi = APIRouter(prefix='/app/agent')


@appAgentApi.get("", summary="获取agent列表", response_model=list[AppAgentModel])
async def get_agent_list(query_db: AsyncSession = Depends(get_db)):
    return ResponseUtil.success(
        data=await AppAgentService.query(
            query_db,
            query=AppAgentQueryModel(status=1),
            is_page=False
        ),
        msg="success"
    )
