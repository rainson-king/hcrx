from fastapi import APIRouter
from module_muti_agent.entity.app_toolsfun_do import FinancingAmountParams, TagsInfo
from module_muti_agent.service.tool_fun_service import ToolFunService
from utils.response_util import ResponseUtil

toolApi = APIRouter(prefix='/tool')


@toolApi.post("/base_financing_calculations", summary="基础融资额度计算")
async def toolApi_base_financing_calculations(
        options: TagsInfo,
):
    try:
        return ResponseUtil.success(data=ToolFunService.base_financing_calculations(options))
    except Exception as e:
        return ResponseUtil.failure(msg=str(e))


@toolApi.post("/detailed_financing_calculations", summary="授权融资额度计算")
async def toolApi_detailed_financing_calculations(
        options: FinancingAmountParams,
):
    try:
        return ResponseUtil.success(data=ToolFunService.detailed_financing_calculationsNew(options))
    except Exception as e:
        return ResponseUtil.failure(msg=str(e))

