import asyncio
import json
import os
from datetime import datetime
from functools import partial
from io import BytesIO
from typing import AsyncGenerator

from fastapi import APIRouter, Body, Query, BackgroundTasks, Path
from fastapi import Depends
from fastapi.responses import StreamingResponse
from markitdown import MarkItDown
from requests import Response
from sqlalchemy.ext.asyncio import AsyncSession

from config.database import AsyncSessionLocal
from config.get_db import get_db
from module_admin.service.common_service import CommonService
from module_admin.service.redis_stream_service import read_from_stream
from module_agent.graph.nodes import get_prompt
from module_agent.server.chat_request import (
    ChatRequest, ReviewCreateModel, ReviewUpdateModel, ReviewStartModel, ReviewGenerateModel, ClassifyContractModel,
    ReviewQueryModel, DocumentRiskListMacthModel
)
from module_agent.service.law_service import _astream_workflow_generator, zap_content
from module_agent.utils.file_utils import emit_progress, read_queue
from module_app.dao.app_chat_dao import AppChatDao
from module_app.entity.vo.app_chat_vo import AppSessionModel
from module_app.entity.vo.app_company_vo import AppDocumentCompareQueryModel
from module_app.entity.vo.app_user_vo import AppUserModel
from module_app.service.app_chat_service import AppChatService
from module_app.service.app_document_service import AppDocumentService, AppDocumentCompareService
from module_app.service.app_file_service import AppFileService
from module_app.service.app_user_service import AppUserService
from module_app.service.generate_service import DeerflowService
from utils.common_util import AssertUtil, get_uuid, url_to_markdown, get_redis_config, AsyncCacheResponse
from utils.lock_util import lock
from utils.log_util import logger
from utils.response_util import ResponseUtil
from utils.websokct_utils import datetime_serializer

lawApi = APIRouter(prefix='/app/agent/law')


@lawApi.post("/chat/stream", summary="法咨询聊天接口")
@lock("law:chat:stream", template="{{kwargs['request'].session_id}}", retry_times=1)
async def chat_stream(
        request: ChatRequest,
        user: AppUserModel = Depends(AppUserService.get_current_app_vip_user)
):
    session_id = request.session_id
    async with AsyncSessionLocal() as db:
        if not session_id:
            app_session_model = await AppChatService.create_session(
                db,
                AppSessionModel.model_construct(
                    agent_id=os.getenv("AGENT_FAWU_ID", ""),
                    user_id=user.id,
                    company_id=None,
                    create_time=datetime.now(),
                    session_name=request.message.content if len(
                        request.message.content) < 64 else request.message.content[:64],
                    info={},
                    type='NORMAL'
                )
            )
            session_id = app_session_model.id
        else:
            app_session = await AppChatDao.get_session_by_id(db, request.session_id)
            AssertUtil.true_service(app_session, "会话不存在")
            AssertUtil.true_service(app_session.user_id == user.id, "用户不匹配")
    target_message_id = get_uuid()
    asyncio.create_task(
        AppChatService.simple_add_message(
            db=db, sender='user', id=target_message_id,
            session_id=session_id, user_id=user.id,
            message=request.message.model_dump()
        )
    )
    payload = request.message.payload
    logger.info(f"用户{user.id}发送消息：{request.message.content},message_id:{target_message_id}")
    if request.message.type == "COMMAND" and payload and isinstance(payload, dict) and "origin" in payload:
        origin = payload["origin"]
        return StreamingResponse(
            zap_content(origin, request, session_id, user.id),
            media_type="text/event-stream"
        )

    sysmsg = [
        {
            "role": "system",
            "content": await get_prompt(
                "law.user_load_file_prompt",
                "获取用户上最新的文件,文件ID:{{files[0].file_id}}, 上传时间: {{data}}",
                data=datetime.now(),
                files=payload["files"]
            )
        }] if payload and isinstance(payload, dict) and "files" in payload else []
    feed_back = payload[
        'interrupt_feedback'] if request.message.type == "COMMAND" and payload and 'interrupt_feedback' in payload else None
    redis_config = await get_redis_config("llm_law_agent_max_step_num")
    a = AsyncCacheResponse(
        _astream_workflow_generator(
            sysmsg + [{"role": "user", "content": request.message.content}],
            session_id,
            request.resources,
            request.max_plan_iterations,
            request.max_step_num or (int(redis_config) if redis_config else 4),
            request.max_search_results,
            request.auto_accepted_plan,
            feed_back,
            request.mcp_settings,
            request.enable_background_investigation,
            request.deep_research,
            user.id, target_message_id, request.deep_search, True
        ), user_id=user.id + ":" + session_id
    )
    return StreamingResponse(
        a.event_generator(),
        media_type="text/event-stream"
    )


@lawApi.post("/review/create", summary="合同审查-创建审查任务,返回sse的内容")
async def create_review(
        model: ReviewCreateModel = Body(..., description="要创建的请求"),
        user: AppUserModel = Depends(AppUserService.get_current_app_user),
):
    AssertUtil.true_service(model.document_version_id or model.file_id, "请选择文档")
    if model.job_id:
        async with AsyncSessionLocal() as db:
            history_job = await AppDocumentService.get_review_by_id(db, model.job_id)
            AssertUtil.true_service(history_job is None, "job exist")
    if model.document_version_id:
        # 为了避免长期占用
        async with AsyncSessionLocal() as db:
            # 如果是从生成的文档进行审查
            review = await AppDocumentService.create_review_by_document_version_id(db, model.document_version_id,
                                                                                   user.id)

            async def g():
                # yield f"data: {json.dumps(review)}\n\n"
                yield f"data: {json.dumps({'progress': 100, 'result': (await AppDocumentService.to_review_mode(review)).model_dump()}, default=datetime_serializer)}\n\n"

            return StreamingResponse(g(), media_type="text/event-stream")
    else:
        async with AsyncSessionLocal() as db:
            file = await AppFileService.get_by_userId_fileId(db, model.file_id, user.id)
            AssertUtil.true_service(file, "文件不存在")
            file_name = file.file_name
            AssertUtil.true_service(
                file_name.endswith(".doc") or file_name.endswith(".docx") or file_name.endswith(".pdf"),
                "文件只支持doc,docx,pdf")
            content = await CommonService.download_oss(file.file_path)
            file_id = file.id

        file_size = len(content)

        async def event_generator():
            try:
                # 关键修改2：使用已读取的 content，不再从 file 对象读取
                base_duration = max(0.5, min(file_size / (1024 * 1024) * 0.3, 4))

                async def emit_progress(current, total, message):
                    progress = int(current / total * 100)
                    yield f"data: {json.dumps({'progress': progress, 'message': message})}\n\n"
                    await asyncio.sleep(base_duration * 0.05 * (1 + file_size / (5 * 1024 * 1024)))

                async for chunk in emit_progress(0, 20, "开始解析文件"):
                    yield chunk

                async for chunk in emit_progress(
                        20, 40, f"检测到{'Excel' if file_name.endswith('.xlsx') else '文档'}格式"):
                    yield chunk

                if file_name.endswith('.txt'):
                    async for chunk in emit_progress(40, 90, "解析Excel数据"):
                        yield chunk
                    parsed_text = content
                else:
                    async for chunk in emit_progress(40, 70, "解析文档内容"):
                        yield chunk
                    if file_name.endswith('.docx') or file_name.endswith('.doc'):
                        parsed_text = await url_to_markdown(content, file_name)
                    else:
                        md = MarkItDown()
                        response = Response()
                        response._content = content
                        response.raw = BytesIO(content)
                        parsed_text = md.convert(response).text_content
                    if file_name.endswith('.docx'):
                        async for chunk in emit_progress(70, 90, "深度解析DOCX格式"):
                            yield chunk
                    else:
                        async for chunk in emit_progress(70, 90, "格式化文本内容"):
                            yield chunk

                async for chunk in emit_progress(90, 100, "完成最终处理"):
                    yield chunk
                async with AsyncSessionLocal() as db:
                    review = await AppDocumentService.create_review(
                        db, user_id=user.id, content=parsed_text, session_id=model.session_id, file_id=file_id,
                        name=file_name, id=model.job_id, stage='overview'
                    )
                    yield f"data: {json.dumps({'progress': 100, 'result': (await AppDocumentService.to_review_mode(review)).model_dump()}, default=datetime_serializer)}\n\n"

            except Exception as e:
                logger.exception(f"文件解析失败: {str(e)}")
                yield f"data: {json.dumps({'error': str(e), 'progress': 100})}\n\n"

        return StreamingResponse(event_generator(), media_type="text/event-stream",
                                 headers={'Cache-Control': 'no-cache'})


@lawApi.post("/review/generate", summary="合同审查-生成审查清单")
async def start_review(
        user: AppUserModel = Depends(AppUserService.get_current_app_user),
        model: ReviewGenerateModel = Body(..., description="文档审核清单信息"),
        db: AsyncSession = Depends(get_db)
):
    return ResponseUtil.success(data=await AppDocumentService.generate_review(db, user.id, model))


@lawApi.post("/review/start", summary="合同审查-发起审查")
async def start_review(
        user: AppUserModel = Depends(AppUserService.get_current_app_user),
        model: ReviewStartModel = Body(..., description="文档审核清单信息"),
        db: AsyncSession = Depends(get_db)
):
    return ResponseUtil.success(data=await AppDocumentService.start_review(db, user.id, model))


@lawApi.post("/review/update", summary="合同审查-更新审查任务")
async def update_review(
        model: ReviewUpdateModel = Body(..., description="更新内容"),
        user: AppUserModel = Depends(AppUserService.get_current_app_user),
        db: AsyncSession = Depends(get_db)
):
    return ResponseUtil.success(data=await AppDocumentService.update_review(db, user.id, model))


@lawApi.post("/review/contract/classify", summary="合同审查-合同分类调试接口")
async def classify_contract(
        model: ClassifyContractModel = Body(..., description="生成内容"),
        user: AppUserModel = Depends(AppUserService.get_current_app_user),
        db: AsyncSession = Depends(get_db)
):
    return ResponseUtil.success(data=await AppDocumentService.classify_contract(db, model.content, user.id))


@lawApi.get("/review/get/{review_id}", summary="获取审查任务详情")
async def get_review(
        review_id: str,
        user: AppUserModel = Depends(AppUserService.get_current_app_user),
        db: AsyncSession = Depends(get_db)
):
    view = await AppDocumentService.get_review_by_id(db, review_id)
    if view is not None:
        AssertUtil.true_service(view.user_id == user.id, "文档不存在")
    return ResponseUtil.success(data=view)


@lawApi.get("/review/query", summary="合同审查-分页查询")
async def query_review(
        model: ReviewQueryModel = Depends(ReviewQueryModel.as_query),
        user: AppUserModel = Depends(AppUserService.get_current_app_user),
        db: AsyncSession = Depends(get_db)
):
    return ResponseUtil.success(data=await AppDocumentService.query_review(db, model, user.id, True))


@lawApi.post("/review/download/{review_id}", summary="合同审查-下载审核合同")
async def download_review_contract(
        review_id: str,
        user: AppUserModel = Depends(AppUserService.get_current_app_user),
        db: AsyncSession = Depends(get_db)
):
    document = await AppDocumentService.get_review_by_id(db, review_id)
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


@lawApi.get("/sse/read")
async def sse_read(
        background_task: BackgroundTasks,
        user: AppUserModel = Depends(AppUserService.get_current_app_user),
        session_id: str = Query(..., description="会话ID"),
):
    async def r():
        async for event in read_from_stream(stream_name=AsyncCacheResponse.prefix + user.id + ":" + session_id):
            yield event['data']

    async def d():
        from module_admin.service.redis_stream_service import force_delete_stream
        stream_name = AsyncCacheResponse.prefix + user.id + ":" + session_id
        await force_delete_stream(stream_name)

    background_task.add_task(d)
    return StreamingResponse(r(), media_type="text/event-stream", background=background_task)


@lawApi.get("/sse/list")
async def sse_list(
        user: AppUserModel = Depends(AppUserService.get_current_app_user),
):
    from server import redis_instance
    keys = await redis_instance.keys(AsyncCacheResponse.prefix + user.id + ":*")
    return ResponseUtil.success(
        data=[x.replace(AsyncCacheResponse.prefix + user.id + ":", "") for x in keys] if keys else [])


@lawApi.get("/sse/stop", summary="停止进行中的会话")
async def stop_sse(
        user: AppUserModel = Depends(AppUserService.get_current_app_user),
        session_id: str = Query(..., description="会话ID")
):
    from server import redis_instance
    await redis_instance.publish(
        AsyncCacheResponse.prefix + user.id + ":" + session_id,
        json.dumps({
            "type": "stop",
        }))
    await AppChatService.simple_add_message(
        id=get_uuid(),
        session_id=session_id,
        user_id=user.id,
        message={
            "type": "MESSAGE",
            "content": "已停止"
        }
    )
    return ResponseUtil.success(data=None)


@lawApi.post("/document/summary", summary="解析文档内容并生成总结摘要")
async def generate_document_summary(
        user: AppUserModel = Depends(AppUserService.get_current_app_user),
        model: ClassifyContractModel = Body(..., description="输入内容"),
):
    return ResponseUtil.success(data=await AppDocumentService.generate_document_summary(model.content))


@lawApi.post("/document/risks/match", summary="根据文档简介，和审查清单(id)里面的列表判断是否匹配接口")
async def get_document_risk_list_macth(
        user: AppUserModel = Depends(AppUserService.get_current_app_user),
        db: AsyncSession = Depends(get_db),
        model: DocumentRiskListMacthModel = Body(..., description="输入内容"),
):
    datas = await AppDocumentService.get_document_risk_list_macth(db, user.id, model)
    if datas == '当前选择的审查清单与合同类型不匹配':
        return ResponseUtil.failure(data=datas)
    return ResponseUtil.success(data=datas)


@lawApi.post("/document/cess", summary="测试获取风险提示")
async def get_document_risk_point(
        user: AppUserModel = Depends(AppUserService.get_current_app_user),
        document_type: str = Body(..., description="输入内容"),
):
    return ResponseUtil.success(data=await AppDocumentService.simple_get_risk_list_by_type(document_type))


@lawApi.get("/document/compare/query", summary="获取文档对比记录列表")
async def list_document_compare(
        model: AppDocumentCompareQueryModel = Depends(AppDocumentCompareQueryModel.as_query),
        user: AppUserModel = Depends(AppUserService.get_current_app_user),
        db: AsyncSession = Depends(get_db)
):
    """
    获取文档对比记录列表
    """
    model.user_id = user.id
    result = await AppDocumentCompareService.query(db, model, True)
    return ResponseUtil.success(data=result)


@lawApi.get("/document/compare/{compare_id}", summary="获取文档对比记录详情")
async def get_document_compare(
        compare_id: str = Path(..., description="文档对比记录ID"),
        user: AppUserModel = Depends(AppUserService.get_current_app_vip_user),
        db: AsyncSession = Depends(get_db)
):
    """
    根据ID获取文档对比记录详情
    """
    result = await AppDocumentCompareService.get_model_by_id(db, compare_id)
    if not result:
        return ResponseUtil.error(msg="文档对比记录不存在")

    # 检查用户权限
    if result.user_id != user.id:
        return ResponseUtil.error(msg="无权限访问该记录")

    return ResponseUtil.success(data=result)


@lawApi.delete("/document/compare/{compare_id}", summary="删除文档对比记录")
async def delete_document_compare(
        compare_id: str = Path(..., description="文档对比记录ID"),
        user: AppUserModel = Depends(AppUserService.get_current_app_vip_user),
        db: AsyncSession = Depends(get_db)
):
    """
    删除文档对比记录
    """
    # 检查记录是否存在
    existing_record = await AppDocumentCompareService.get_by_id(db, compare_id)
    if not existing_record:
        return ResponseUtil.error(msg="文档对比记录不存在")

    # 检查用户权限
    if existing_record.user_id != user.id:
        return ResponseUtil.error(msg="无权限删除该记录")

    # 删除记录
    await AppDocumentCompareService.delete(db, compare_id)
    return ResponseUtil.success(msg="删除成功")


@lawApi.post("/document/compare", summary="文档对比接口")
async def compare_documents(
        file_id1: str = Query(..., description="文档ID1"),
        file_id2: str = Query(..., description="文档ID2"),
        user: AppUserModel = Depends(AppUserService.get_current_app_vip_user),
):
    queue = asyncio.Queue()
    # 为后台任务创建独立的数据库会话，避免使用接口传递的会话
    asyncio.create_task(
        AppDocumentCompareService.compare_task(
            partial(emit_progress, queue=queue),
            file_id1,
            file_id2,
            user.id
        )
    )
    return StreamingResponse(read_queue(queue), media_type="text/event-stream")
