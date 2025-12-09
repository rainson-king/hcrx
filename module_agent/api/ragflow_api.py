import asyncio
import json

from fastapi import APIRouter, Body, Query, BackgroundTasks
from requests import Response
from sqlalchemy.ext.asyncio import AsyncSession

from config.database import AsyncSessionLocal
from config.get_db import get_db
from module_app.entity.do.app_session_do import AppChatSession, AppChatMessage
from module_app.entity.vo.app_chat_vo import AppSessionQueryModel
from module_app.entity.vo.app_user_vo import AppUserModel
from module_app.service.app_chat_service import AppChatService
from module_app.service.app_user_service import AppUserService
from utils.common_util import get_uuid
from utils.log_util import logger
from fastapi import APIRouter, Depends, Query, Body, File, UploadFile, Form, Path, Request
from module_agent.server.ragflow_server import BackendDocumentUtils, RagflowDocumentUtils, RagflowChatUtils, rag_object, \
    BackendDatasetUtils, AppRagflowKnowledgeBaseApi
from utils.response_util import ResponseUtil
from module_app.entity.do.app_ragflow_do import AppRagflowKnowledgeBase
from sqlalchemy import select
from fastapi.responses import StreamingResponse
from datetime import datetime
from module_agent.server.ragflow_server import SessionService

RagflowApi = APIRouter(prefix='/app/agent/rag')


@RagflowApi.post("/documents/upload", summary="知识库上传文件")
async def upload_document(
        user: AppUserModel = Depends(AppUserService.get_current_app_vip_user),
        db: AsyncSession = Depends(get_db),
        file: UploadFile = File(..., description="文件"),
        knowledge_base_id: str = Form(None),
        file_type: str = Form("naive",
                              description="文件类型，用于决定分块方法: naive, book, email, laws, manual, one, paper, picture, presentation, qa,table, tag")
        # 新增file_type参数
):
    # 1. 读取文件内容
    blob = await file.read()

    # 2. 调用上传服务
    document_utils = BackendDocumentUtils()
    try:
        result = await document_utils.bd_upload_document(
            db=db,
            user_id=user.id,
            document_name=file.filename,
            blob=blob,
            knowledge_base_id=knowledge_base_id,
            file_type=file_type  # 传递file_type参数
        )
        file_id = result[0].id
        asyncio.create_task(
            BackendDocumentUtils.handle_file_upload_post_processing(
                db=db,
                file_id=file_id,
                file_name=file.filename,
                content=blob,
                user_id=user.id,
                knowledge_base_id=knowledge_base_id
            )
        )
        response_data = {
            "status": "success",
            "document_id": result[0].id,
            "message": "文件上传成功，正在后台解析文档..."
        }
        return ResponseUtil.success(data=response_data)

    except Exception as e:
        logger.error(f"文件上传失败: {str(e)}")
        return ResponseUtil.rag_error(message=f"文件上传失败: {str(e)}")


@RagflowApi.get("/documents", summary="获取文档列表（解析进度）")
async def get_document_status(
        knowledge_base_id: str = Query(..., description="知识库ID"),
        document_id: str = Query(None, description="文档ID（可选）"),
        user: AppUserModel = Depends(AppUserService.get_current_app_vip_user),
        db: AsyncSession = Depends(get_db),
        page: int = Query(1, ge=1, description="页码"),
        page_size: int = Query(10, ge=1, le=100, description="每页数量"),
):
    try:
        document_utils = BackendDocumentUtils()
        knowledge_api = AppRagflowKnowledgeBaseApi()

        # 验证用户权限
        kb_exists = await knowledge_api.get_knowledge_base_by_user_knowledge_id(db, knowledge_base_id, user.id)
        if not kb_exists:
            return {
                "code": 500,
                "success": False,
                "data": None,
                "message": "无权限访问该知识库"
            }

        # 根据参数类型调用不同的服务
        if document_id:
            # 获取单个文档状态
            status_info = await document_utils.bd_get_document_status(
                db=db,
                knowledge_base_id=knowledge_base_id,
                document_id=document_id
            )
            response_data = {
                "status": "success",
                "data": status_info
            }
            return ResponseUtil.success(data=response_data)
        else:
            # 获取知识库下所有文档状态（分页）
            status_list = await document_utils.bd_get_documents_status(
                db=db,
                knowledge_base_id=knowledge_base_id,
                page=page,
                page_size=page_size,
            )
            response_data = {
                "status": "success",
                "data": status_list
            }
            return ResponseUtil.success(data=response_data)

    except Exception as e:
        logger.error(f"获取文档状态失败: {str(e)}")
        return ResponseUtil.rag_error(message=f"获取文档状态失败: {str(e)}")


@RagflowApi.delete("/documents/{knowledge_base_id}", summary="删除知识库文件")
async def delete_document(
        knowledge_base_id: str = Path(...),
        document_ids: list[str] = Body(..., embed=True),
        db: AsyncSession = Depends(get_db)
):
    document_utils = BackendDocumentUtils()
    result = await document_utils.bd_delete_document(
        db=db,
        knowledge_base_id=knowledge_base_id,
        document_ids=document_ids
    )
    return ResponseUtil.success(data={"deleted_count": len(document_ids)})


@RagflowApi.put("/documents/update", summary="修改文档名称")
async def update_document_name(
        user: AppUserModel = Depends(AppUserService.get_current_app_vip_user),
        db: AsyncSession = Depends(get_db),
        knowledge_base_id: str = Body(..., embed=True, description="知识库ID"),
        document_id: str = Body(..., embed=True, description="文档ID"),
        new_document_name: str = Body(..., embed=True, description="新的文档名称")
):
    try:
        document_utils = BackendDocumentUtils()

        # 1. 验证用户权限
        # 检查知识库是否属于当前用户
        knowledge_api = AppRagflowKnowledgeBaseApi()
        kb_exists = await knowledge_api.get_knowledge_base_by_user_knowledge_id(db, knowledge_base_id, user.id)
        if not kb_exists:
            return ResponseUtil.rag_error(message="无权限修改该知识库中的文档")

        # 2. 调用服务更新文档名称
        result = await document_utils.bd_update_document(
            knowledge_base_id=knowledge_base_id,
            document_id=document_id,
            update_obj={"name": new_document_name}
        )

        response_data = {
            "status": "success",
            "message": "文档名称更新成功"
        }
        return ResponseUtil.success(data=response_data)

    except Exception as e:
        logger.error(f"修改文档名称失败: {str(e)}")
        return ResponseUtil.rag_error(message=f"修改文档名称失败: {str(e)}")


@RagflowApi.get("/knowledge_bases", summary="获取用户知识库列表")
async def get_user_knowledge_bases(
        user: AppUserModel = Depends(AppUserService.get_current_app_vip_user),
        db: AsyncSession = Depends(get_db),
        page: int = Query(1, ge=1, description="页码"),
        page_size: int = Query(10, ge=1, le=100, description="每页数量"),
):
    try:
        # 1. 获取当前用户的知识库列表
        knowledge_api = AppRagflowKnowledgeBaseApi()
        knowledge_bases = await knowledge_api.get_knowledge_base_by_user_id(
            db=db,
            user_id=user.id,
            page=page,
            page_size=page_size
        )
        return ResponseUtil.success(data=knowledge_bases)

    except Exception as e:
        logger.error(f"获取知识库列表失败: {str(e)}")
        return ResponseUtil.rag_error(message=f"获取知识库列表失败: {str(e)}")


@RagflowApi.get("/chats", summary="获取聊天助手列表")
async def get_chats(
        user: AppUserModel = Depends(AppUserService.get_current_app_vip_user),
        knowledge_base_id: str = Query(..., description="知识库ID"),
        db: AsyncSession = Depends(get_db),
):
    """
    获取聊天助手列表
    """
    try:
        chat_utils = RagflowChatUtils()
        result = await chat_utils.query_ragflow_chats(
            user_id=user.id
        )

        return ResponseUtil.success(data=result)

    except Exception as e:
        # if str(e) == "The chat doesn't exist":
        if "The chat doesn't exist" in str(e):
            # 获取文档列表,判断是否有完成解析的文档，若有，判断是否有聊天助理，没有助理则创建
            document_utils = BackendDocumentUtils()
            document_list = await document_utils.bd_get_documents_status(
                db=db,
                knowledge_base_id=knowledge_base_id,
                page=1,
                page_size=100000000,
            )
            progress_list = [doc.get('progress') for doc in document_list.get("status_obj")]
            if any(progress == 1 for progress in progress_list):
                # 创建聊天助理
                chat_name = f"{user.id}_chat"
                chat_obj = await RagflowChatUtils.create_ragflow_chat(dataset_id=knowledge_base_id, chat_name=chat_name)
                await BackendDatasetUtils.bd_update_bd_dataset_chat_id(db,
                                                                       knowledge_base_id,
                                                                       user.id,
                                                                       chat_obj.get('id'))
                return ResponseUtil.success(data=chat_obj)
            else:
                chat_utils = RagflowChatUtils()
                result = await chat_utils.query_ragflow_chats(
                    user_id=user.id
                )
                if not result:
                    return ResponseUtil.rag_error(message="该知识库下没有已解析的文档，请先解析文档")
        else:
            logger.error(f"获取聊天助手列表失败: {str(e)}")
            return ResponseUtil.rag_error(message=f"获取聊天助手列表失败: {str(e)}")


@RagflowApi.post("/sessions", summary="创建会话")
async def create_session(
        user: AppUserModel = Depends(AppUserService.get_current_app_vip_user),
        db: AsyncSession = Depends(get_db),
        chat_id: str = Body(..., description="聊天助手ID"),
        session_name: str = Body(..., description="会话名称"),
        knowledge_base_id: str = Body(..., description="知识库ID"),
        doc_ids: list[str] = Body([], description="文档ID列表")
):
    try:
        # # 判断是否已存在相同文档的会话
        # result = await db.execute(
        #     select(AppChatSession)
        #     .where(
        #         AppChatSession.user_id == user.id, AppChatSession.type == 'READ',
        #         AppChatSession.is_delete == 0
        #     )
        # )
        # local_session = result.scalars().all()
        # for i in local_session:
        #     if i.info.get('doc_ids') == doc_ids:
        #         res = {
        #             "rag_session_id": i.id,
        #             "session_name": i.session_name,
        #             "doc_ids": doc_ids,
        #         }
        #         return ResponseUtil.success(data=res)

        result = await SessionService.create_session(
            db=db,
            user_id=user.id,
            chat_id=chat_id,
            session_name=session_name,
            doc_ids=doc_ids,
            knowledge_base_id=knowledge_base_id
        )
        return ResponseUtil.success(data=result)

    except PermissionError as e:
        logger.warning(f"权限错误: {str(e)}")
        return ResponseUtil.rag_error(message=f"权限错误: {str(e)}")

    except ValueError as e:
        logger.warning(f"参数错误: {str(e)}")
        return ResponseUtil.rag_error(message=f"参数错误: {str(e)}")

    except Exception as e:
        logger.error(f"创建会话失败: {str(e)}")
        return ResponseUtil.rag_error(message=f"创建会话失败: {str(e)}")


@RagflowApi.post("/sessions/converse", summary="流式对话")
async def converse_session(
        user: AppUserModel = Depends(AppUserService.get_current_app_vip_user),
        db: AsyncSession = Depends(get_db),
        session_id: str = Body(..., description="本地会话ID"),
        question: str = Body(..., description="用户问题"),
        doc_ids: list[str] = Body([], description="文档ID列表")
):
    # 1. 获取会话记录
    knowledge_api = AppRagflowKnowledgeBaseApi()
    session = await knowledge_api.get_appchatsession_by_session_user_id(db, session_id, user.id)

    if not session:
        return ResponseUtil.rag_error(message="会话不存在或无权访问")

    # 2. 获取RAGFlow会话ID和聊天ID
    rag_session_id = session.info.get("rag_session_id")
    chat_id = session.info.get("chat_id")

    if not rag_session_id or not chat_id:
        return ResponseUtil.rag_error(message="会话配置错误")

    # 3. 保存用户消息
    user_msg_id = get_uuid()
    user_msg = AppChatMessage(
        id=user_msg_id,
        session_id=session_id,
        user_id=user.id,
        sender="user",
        message={"content": question},
        message_type="text",
        create_time=datetime.now()
    )
    db.add(user_msg)
    await db.commit()

    # 4. 创建流式响应生成器
    async def generate():
        # 创建AI消息记录
        ai_msg_id = get_uuid()
        ai_msg = AppChatMessage(
            id=ai_msg_id,
            session_id=session_id,
            user_id=user.id,
            sender="ai",
            message={"content": ""},  # 初始为空，最后更新
            message_type="text",
            create_time=datetime.now()
        )
        db.add(ai_msg)
        await db.commit()

        full_answer = ""  # 累积完整回答文本
        # 用于存储最后一个非结束块的内容
        last_valid_content = ""
        try:
            # 获取流式响应生成器
            stream_generator = SessionService.converse_with_chat_assistant(
                db=db,
                chat_id=chat_id,
                rag_session_id=rag_session_id,
                question=question,
                doc_ids=doc_ids
            )

            # 直接转发原始响应流
            async for chunk in stream_generator:
                yield chunk
                await asyncio.sleep(0.01)

                # 尝试解析chunk获取answer内容用于本地存储
                try:
                    # 提取data部分并解析JSON
                    chunk_str = chunk.decode('utf-8').strip()
                    if chunk_str.startswith('data: '):
                        json_str = chunk_str[len('data: '):]
                        data = json.loads(json_str)
                        # if data.get("code") == 0 and isinstance(data.get("data"), dict):
                        #     answer_chunk = data["data"].get("answer", "")
                        #     if isinstance(answer_chunk, str):
                        #         full_answer += answer_chunk

                        # 检查是否是结束标志
                        if data.get("code") == 0 and data.get("data") is True:
                            # 结束标志，不处理
                            continue

                        # 检查是否是有效的响应块
                        if data.get("code") == 0 and isinstance(data.get("data"), dict):
                            answer_chunk = data["data"].get("answer", "")
                            if isinstance(answer_chunk, str):
                                # 保存当前块内容（将在下一个块时存储）
                                last_valid_content = answer_chunk
                except (json.JSONDecodeError, KeyError, IndexError):
                    # 忽略解析失败的控制帧（如结束标志）
                    pass

            # 更新AI消息的完整内容
            ai_msg.message = {"content": last_valid_content}
            ai_msg.update_time = datetime.now()
            await db.commit()

        except Exception as e:
            logger.error(f"流式对话异常: {str(e)}")
            error_data = {
                "code": 500,
                "data": {"message": f"对话失败: {str(e)}"}
            }
            yield f"data: {json.dumps(error_data, ensure_ascii=False)}\n\n".encode('utf-8')

            # 更新AI消息为错误状态
            ai_msg.message = {"content": f"对话失败: {str(e)}"}
            ai_msg.update_time = datetime.now()
            await db.commit()

    return StreamingResponse(
        generate(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache"}
    )


@RagflowApi.get("/chats/{chat_id}/sessions", summary="获取聊天助手下的会话详情")
async def get_chat_sessions(
        chat_id: str = Path(..., description="聊天助手ID"),
        user: AppUserModel = Depends(AppUserService.get_current_app_vip_user),
        db: AsyncSession = Depends(get_db),
        page: int = Query(1, ge=1, description="页码"),
        page_size: int = Query(10, ge=1, le=100, description="每页数量"),
        session_id: str = Query(..., description="指定会话ID")
):
    """
    获取聊天助手下的会话列表
    - 返回当前用户有权限访问的会话
    - 支持分页和按ID过滤
    """
    try:
        # 验证用户是否有权限访问该聊天助手
        chat_utils = RagflowChatUtils()
        chat_result = await chat_utils.query_ragflow_chats(
            user_id=user.id
        )

        if not chat_result[0].get("chats"):
            return ResponseUtil.rag_error(message="聊天助手不存在或无权访问")

        # 获取会话列表
        # session_result = await SessionService.query_ragflow_sessions(
        #     db=db,
        #     chat_id=chat_id,
        #     page=page,
        #     page_size=page_size,
        #     session_id=session_id
        # )
        session_result = await SessionService.query_ragflow_sessions_by_api(chat_id, session_id)

        # 处理错误情况
        if "error" in session_result:
            return ResponseUtil.rag_error(message=session_result["error"])

        return ResponseUtil.success(data=session_result)

    except Exception as e:
        logger.error(f"获取会话列表失败: {str(e)}")
        return {
            "code": 500,
            "success": False,
            "data": None,
            "message": f"获取会话列表失败: {str(e)}"
        }


@RagflowApi.put("/documents/{document_id}/chunk_method", summary="更新文档切片方法并重新解析")
async def update_document_chunk_method(
        document_id: str = Path(..., description="文档ID"),
        knowledge_base_id: str = Body(..., description="知识库ID"),
        new_chunk_method: str = Body(..., description="新的切片方法"),
        user: AppUserModel = Depends(AppUserService.get_current_app_vip_user),
        db: AsyncSession = Depends(get_db)
):
    """
    更新文档切片方法并重新解析
    - 修改文档的分块方法
    - 启动异步重新解析
    - 返回操作结果
    """
    try:
        # 调用更新方法
        result = await RagflowDocumentUtils.update_document_chunk_method(
            db=db,
            knowledge_base_id=knowledge_base_id,
            document_id=document_id,
            new_chunk_method=new_chunk_method,
            user_id=user.id
        )

        return ResponseUtil.success(data=result)

    except PermissionError as e:
        logger.warning(f"权限错误: {str(e)}")
        return ResponseUtil.rag_error(message=str(e))
    except ValueError as e:
        return ResponseUtil.rag_error(message=str(e))
    except RuntimeError as e:
        logger.error(f"更新切片方法失败: {str(e)}")
        return ResponseUtil.rag_error(message=str(e))
    except Exception as e:
        return ResponseUtil.rag_error(message=f"更新切片方法时发生错误: {str(e)}")
        logger.error(f"更新切片方法异常: {str(e)}")


# @RagflowApi.delete("/sessions/{session_id}", summary="删除会话")
# async def delete_session(
#         session_id: str = Path(..., description="本地会话ID"),
#         user: AppUserModel = Depends(AppUserService.get_current_app_vip_user),
#         db: AsyncSession = Depends(get_db)
# ):
#     """
#     删除会话（包括RAGFlow会话和本地记录）
#     """
#     try:
#         # 1. 获取本地会话记录
#         session = await db.execute(
#             select(AppChatSession)
#             .where(
#                 AppChatSession.id == session_id,
#                 AppChatSession.user_id == user.id
#             )
#         )
#         session = session.scalars().first()
#         if not session:
#             return {
#                 "code": 500,
#                 "success": False,
#                 "data": None,
#                 "message": "会话不存在或无权访问"
#             }
#
#         # 2. 获取必要参数
#         chat_id = session.info.get("chat_id")
#         rag_session_id = session.info.get("rag_session_id")
#         if not rag_session_id:
#             return {
#                 "code": 500,
#                 "success": False,
#                 "data": None,
#                 "message": "会话配置错误，缺少RAG会话ID"
#             }
#
#         # 3. 调用删除方法
#         await SessionService.delete_ragflow_session(
#             db=db,
#             chat_id=chat_id,
#             rag_session_id=rag_session_id,
#             user_id=user.id
#         )
#
#         return ResponseUtil.success(message="会话删除成功")
#
#     except Exception as e:
#         logger.error(f"删除会话失败: {str(e)}")
#         return {
#             "code": 500,
#             "success": False,
#             "data": None,
#             "message": f"删除会话失败: {str(e)}"
#         }


@RagflowApi.post("/sessions/doc_ids", summary="根据文档ID列表查询READ类型的会话")
async def get_read_sessions_by_doc_ids(
        user: AppUserModel = Depends(AppUserService.get_current_app_vip_user),
        db: AsyncSession = Depends(get_db),
        doc_ids: list[str] = Body([], description="文档ID列表"),
        page: int = Body(1, ge=1, description="页码"),
        page_size: int = Body(10, ge=1, le=100, description="每页数量")
):
    """
    获取指定用户下type='READ'且info中doc_ids与参数完全匹配的会话记录，支持分页
    """
    try:
        knowledge_api = SessionService()
        result = await knowledge_api.get_read_sessions_by_doc_ids(
            db=db,
            user_id=user.id,
            doc_ids=doc_ids,
            page=page,
            page_size=page_size
        )
        return ResponseUtil.success(data=result)
    except Exception as e:
        logger.error(f"获取会话记录失败: {str(e)}")
        return ResponseUtil.rag_error(message=f"获取会话记录失败: {str(e)}")


@RagflowApi.get("/test", summary="test")
async def get_chat_sessions(
        user: AppUserModel = Depends(AppUserService.get_current_app_vip_user),
        db: AsyncSession = Depends(get_db),
        session_id: str = Query(..., description="指定会话ID")
):
    """
    test
    """
    from config.env import RagflowConfig
    import requests
    url = f"{RagflowConfig.BASE_URL}/api/v1/conversation/list"
    headers = {
        "Authorization": f"Bearer {RagflowConfig.API_KEY}",
        "Content-Type": "application/json"
    }
    params = {
        "dialog_id": session_id,
    }

    try:
        session_res = requests.get(url=url, headers=headers, params=params)
        session_res.raise_for_status()
        result = json.loads(session_res.text).get("data")
    except Exception as e:
        raise RuntimeError(f"RAGFlow获取会话失败: {str(e)}") from e
