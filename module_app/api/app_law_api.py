import asyncio
import json
from io import BytesIO
from typing import AsyncGenerator

from fastapi import APIRouter, Depends, Body, Query, UploadFile, File, Form
from markitdown import MarkItDown
from requests.models import Response
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.responses import StreamingResponse

from config.get_db import get_db
from module_admin.service.common_service import CommonService
from module_agent.server.chat_request import ClassifyContractModel
from module_agent.utils.documeny_map_util import FRONTED_CONTRACT_TYPES_ARRAY
from module_app.entity.vo.app_law_vo import LawChatModel, AppDocumentModel, AppDocumentUpdateModel, \
    AppDocumentQueryModel, AppHistoryDocumentVersionQueryModel, PromptTemplateModel, PromptTemplateQueryModel, \
    AddPromptTemplateModel, DeletePromptTemplateModel, UpdatePromptTemplateModel, AppDocumentRiskQueryModel, \
    AddAppDocumentRiskModel, AddAppUserDocumentReviewListModel, \
    UpdateUserAppDocumentReviewListModel, DeleteUserAppDocumentReviewListModel, AppUserDocumentVerificationRulesModel, \
    AddUserAppDocumentVerificationRulesModel, UpdateUserAppDocumentVerificationRulesModel, \
    DeleteUserAppDocumentVerificationRulesModel, AppUserDocumentReviewQueryModel, \
    AppDocumentSysUserVerificationRulesQueryByTypeModel, AppUserDocumentVerificationRulesBaseModel
from module_app.entity.vo.app_user_vo import AppUserModel
from module_app.service.app_document_service import AppDocumentService, AppDocumentDao
from module_app.service.app_file_service import AppFileService
from module_app.service.app_user_service import AppUserService
from module_app.service.generate_service import DeerflowService
from module_tool.util.function_business_data_util import native_parse_xlsx, native_parse_docx
from module_tool.util.response_business_model import ParseDocFileResponse
from utils.common_util import AssertUtil, get_uuid
from utils.log_util import logger
from utils.page_util import PageResponseModel
from utils.response_util import ResponseUtil

appLawApi = APIRouter(prefix='/app/law')


@appLawApi.post("/document/update", summary="更新文档,会生成新版本", response_model=AppDocumentModel)
async def update_document(
        user: AppUserModel = Depends(AppUserService.get_current_app_vip_user),
        model: AppDocumentUpdateModel = Body(..., description="文档内容"),
        db: AsyncSession = Depends(get_db),
):
    return ResponseUtil.success(
        data=await AppDocumentService.update(db, user.id, model))


@appLawApi.get("/document/query", summary="查询文档列表", response_model=PageResponseModel)
async def query_document(
        user: AppUserModel = Depends(AppUserService.get_current_app_vip_user),
        db: AsyncSession = Depends(get_db),
        model: AppDocumentQueryModel = Depends(AppDocumentQueryModel.as_query),
):
    return ResponseUtil.success(
        data=await AppDocumentService.query(db, model, user.id, True))


@appLawApi.get("/document/historyDocumentVersionList", summary="根据文档ID查询历史版本文档列表",
               response_model=PageResponseModel)
async def history_document_version_list(
        user: AppUserModel = Depends(AppUserService.get_current_app_vip_user),
        db: AsyncSession = Depends(get_db),
        model: AppHistoryDocumentVersionQueryModel = Depends(AppHistoryDocumentVersionQueryModel.as_query),

):
    return ResponseUtil.success(
        data=await AppDocumentService.history_document_version_list(db, model, user.id, True)
    )


@appLawApi.get("/document/historyNewDocumentVersionList", summary="获取最新的历史版本文档列表",
               response_model=AppDocumentModel)
async def history_document_new_version_list(
        user: AppUserModel = Depends(AppUserService.get_current_app_vip_user),
        document_id: str = Query(..., description="文档ID"),
        db: AsyncSession = Depends(get_db),

):
    return ResponseUtil.success(
        data=await AppDocumentService.history_document_new_version_list(db, document_id, user.id)
    )


@appLawApi.get("/document/getDocumentByVersionId", summary="根据版本号ID查询文档信息", response_model=AppDocumentModel)
async def get_document_model_by_version_id(
        user: AppUserModel = Depends(AppUserService.get_current_app_vip_user),
        db: AsyncSession = Depends(get_db),
        document_version_id: str = Query(..., description="文档版本ID"),
):
    return ResponseUtil.success(
        data=
        await AppDocumentService.get_version_model_by_id(db, document_version_id, user.id))


@appLawApi.get("/document/download", summary="下载文档")
async def download_document(
        user: AppUserModel = Depends(AppUserService.get_current_app_vip_user),
        db: AsyncSession = Depends(get_db),
        document_version_id: str = Query(..., description="文档ID"),
):
    document = await AppDocumentService.get_version_model_by_id(db, document_version_id, user.id)
    AssertUtil.true_service(document, "文档不存在")
    AssertUtil.true_service(document.user_id == user.id, "文档不存在")

    async def download_docx() -> AsyncGenerator:
        nonlocal document
        async for chunk in DeerflowService.download_document(document.content):
            yield chunk

    return StreamingResponse(
        download_docx(),
        media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        headers={
            "Content-Disposition": f"attachment; filename=document.docx"
        }
    )


@appLawApi.post("/document/downloadByContent", summary="下载文档", response_class=StreamingResponse)
async def download_document_by_content(
        model: ClassifyContractModel = Body(..., description="文档内容")
):
    async def download_docx() -> AsyncGenerator:
        nonlocal model
        async for chunk in DeerflowService.download_document(model.content):
            yield chunk

    return StreamingResponse(
        download_docx(),
        media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        headers={
            "Content-Disposition": f"attachment; filename=document.docx"
        }
    )


@appLawApi.get("/document/getPromptList", summary="获取提示词文档列表", response_model=PageResponseModel)
async def review_check_list(
        user: AppUserModel = Depends(AppUserService.get_current_app_vip_user),
        page_num: int = Query(1, description='页码'),
        page_size: int = Query(10, description='每页数量'),
        db: AsyncSession = Depends(get_db)
):
    document = await AppDocumentService.get_prompt_list(db, page_num, page_size, True)
    return ResponseUtil.success(data=document)


@appLawApi.get("/document/queryPrompt", summary="查询提示词模版", response_model=PromptTemplateModel)
async def query_prompt(
        user: AppUserModel = Depends(AppUserService.get_current_app_vip_user),
        model: PromptTemplateQueryModel = Depends(PromptTemplateQueryModel.as_query),
        db: AsyncSession = Depends(get_db)
):
    document = await AppDocumentService.query_prompt(db, model, True)
    return ResponseUtil.success(data=document)


@appLawApi.post("/document/addPromptInfo", summary="添加提示词模版", response_model=PromptTemplateModel)
async def add_prompt_info(
        user: AppUserModel = Depends(AppUserService.get_current_app_vip_user),
        prompt_name: str = Body(..., description='提示词模版名称'),
        prompt_content: str = Body(..., description='提示词模版内容'),
        db: AsyncSession = Depends(get_db)
):
    model = AddPromptTemplateModel(
        prompt_name=prompt_name,
        prompt_content=prompt_content  # 原始文本直接传入
    )

    document = await AppDocumentService.add_prompt_model_info(db, model)
    return ResponseUtil.success(data=document)


@appLawApi.delete("/document/deletePromptInfo", summary="删除提示词模版")
async def delete_prompt_info(
        user: AppUserModel = Depends(AppUserService.get_current_app_vip_user),
        model: DeletePromptTemplateModel = Body(..., description="提示词模版ID"),
        db: AsyncSession = Depends(get_db)
):
    document = await AppDocumentService.delete_prompt_model_by_id(db, model)
    return ResponseUtil.success(data=document)


@appLawApi.post("/document/updatePromptInfo", summary="更新提示词模版信息", response_model=PromptTemplateModel)
async def update_prompt_info(
        user: AppUserModel = Depends(AppUserService.get_current_app_vip_user),
        prompt_id: str = Body(..., description='模板ID'),
        prompt_name: str = Body(None, description='提示词模版名称'),
        prompt_content: str = Body(None, description='提示词模版内容'),
        db: AsyncSession = Depends(get_db)
):
    model = UpdatePromptTemplateModel(
        prompt_id=prompt_id,
        prompt_name=prompt_name,
        prompt_content=prompt_content
    )
    document = await AppDocumentService.update_prompt_model_by_id(db, model)
    return ResponseUtil.success(data=document)


@appLawApi.get("/document/queryRiskList", summary="获取文档审核清单列表", response_model=PageResponseModel)
async def query_review_list(
        user: AppUserModel = Depends(AppUserService.get_current_app_vip_user),
        model: AppDocumentRiskQueryModel = Depends(AppDocumentRiskQueryModel.as_query),
        db: AsyncSession = Depends(get_db)
):
    return ResponseUtil.success(data=await AppDocumentService.query_risk_list(db, model))


@appLawApi.post("/document/addRistList", summary="添加文档审核清单")
async def add_sys_risk_list(
        user: AppUserModel = Depends(AppUserService.get_current_app_vip_user),
        model: AddAppDocumentRiskModel = Body(..., description="添加系统文档审核清单"),
        db: AsyncSession = Depends(get_db)
):
    return ResponseUtil.success(data=await AppDocumentService.add_sys_risk_list(db, model))


@appLawApi.get("/document/contractTypesArray", summary="获取文档枚举数组")
async def get_contract_types(
        user: AppUserModel = Depends(AppUserService.get_current_app_user),

):
    return ResponseUtil.success(data=FRONTED_CONTRACT_TYPES_ARRAY)


@appLawApi.post("/document/addUserReviewList", summary="添加用户审查清单",
                response_model=AddAppUserDocumentReviewListModel)
async def add_user_review_list(
        user: AppUserModel = Depends(AppUserService.get_current_app_user),
        model: AddAppUserDocumentReviewListModel = Body(..., description="用户审查清单"),
        db: AsyncSession = Depends(get_db)
):
    return ResponseUtil.success(data=await AppDocumentService.add_user_document_review_list(db, model, user.id))


@appLawApi.post("/document/updateUserReviewList", summary="更新用户审查清单")
async def update_user_review_list(
        user: AppUserModel = Depends(AppUserService.get_current_app_user),
        model: UpdateUserAppDocumentReviewListModel = Body(..., description="用户审查清单"),
        db: AsyncSession = Depends(get_db)
):
    return ResponseUtil.success(data=await AppDocumentService.update_user_document_review_list(db, model, user.id))


@appLawApi.delete("/document/deleteUserReviewList", summary="删除用户审查清单")
async def delete_user_review_list(
        user: AppUserModel = Depends(AppUserService.get_current_app_user),
        model: DeleteUserAppDocumentReviewListModel = Body(..., description="用户审查清单"),
        db: AsyncSession = Depends(get_db)
):
    return ResponseUtil.success(data=await AppDocumentService.delete_user_document_review_list(db, model, user.id))


@appLawApi.post("/document/queryUserReviewList", summary="查询用户审查清单", response_model=PageResponseModel)
async def query_user_review_list(
        user: AppUserModel = Depends(AppUserService.get_current_app_user),
        model: AppUserDocumentReviewQueryModel = Body(..., description="用户审查清单"),
        db: AsyncSession = Depends(get_db)
):
    return ResponseUtil.success(
        data=await AppDocumentService.query_user_review_list(db, model, user.id, True)
    )


@appLawApi.post("/document/addDocumentVerificationRules", summary="添加用户审核规则分组名/直接新建规则",
                response_model=AppUserDocumentVerificationRulesBaseModel)
async def add_user_verification_rules(
        user: AppUserModel = Depends(AppUserService.get_current_app_user),
        model: AddUserAppDocumentVerificationRulesModel = Body(..., description="用户规则库名称"),
        db: AsyncSession = Depends(get_db)
):
    return ResponseUtil.success(data=await AppDocumentService.add_user_verification_rules(db, model, user.id))


@appLawApi.post("/document/updateDocumentVerificationRules", summary="更新用户审核规则")
async def update_user_verification_rules(
        user: AppUserModel = Depends(AppUserService.get_current_app_user),
        model: UpdateUserAppDocumentVerificationRulesModel = Body(..., description="用户审核规则"),
        db: AsyncSession = Depends(get_db)
):
    return ResponseUtil.success(data=await AppDocumentService.update_user_verification_rules(db, model, user.id))


@appLawApi.delete("/document/deleteDocumentVerificationRules", summary="删除用户审核规则")
async def delete_user_verification_rules(
        user: AppUserModel = Depends(AppUserService.get_current_app_user),
        model: DeleteUserAppDocumentVerificationRulesModel = Body(..., description="用户审核规则"),
        db: AsyncSession = Depends(get_db)
):
    return ResponseUtil.success(data=await AppDocumentService.delete_user_verification_rules(db, model, user.id))


@appLawApi.get("/document/backend/querySysUserRiskList", summary="获取系统/用户审核规则列表",
               response_model=AppUserDocumentVerificationRulesModel)
async def query_review_list(
        user: AppUserModel = Depends(AppUserService.get_current_app_user),
        model: AppDocumentSysUserVerificationRulesQueryByTypeModel = Depends(
            AppDocumentSysUserVerificationRulesQueryByTypeModel.as_query),
        db: AsyncSession = Depends(get_db)
):
    return ResponseUtil.success(data=await AppDocumentService.query_sys_user_risk_list_by_type(db, model, user.id))


@appLawApi.get("/document/rulesNameList", summary="获取用户文档审核规则名称列表")
async def get_user_document_rules_name_list(
        user: AppUserModel = Depends(AppUserService.get_current_app_user),
        db: AsyncSession = Depends(get_db)
):
    return ResponseUtil.success(data=await AppDocumentService.get_user_document_rules_name_list(db, user.id))

