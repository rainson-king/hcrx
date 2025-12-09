import asyncio
import json
import os
from asyncio import CancelledError
from datetime import datetime
from distutils.cmd import Command
from typing import cast, List, AsyncIterator, Any, Coroutine

from langchain_core.messages import ToolMessage, AIMessageChunk, BaseMessage, HumanMessage
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.responses import StreamingResponse, Response

from module_agent.graph.builder import build_graph_with_postgres
from module_agent.graph.financingagent.financing_builder import build_graph_finalcing_with_postgres
from module_agent.graph.financingagent.tools.reportServer import ReportService, ReportCreateService
from module_agent.graph.nodes import get_prompt
from module_agent.rag.retriever import Resource
from module_agent.server.chat_financing_request import ChatFinancingRequest, CompanyRequest
from module_agent.server.chat_request import ChatMessage
from module_agent.service.law_service import zap_content
from module_app.dao.app_chat_dao import AppChatDao
from module_app.entity.vo.app_chat_vo import AppSessionModel, AppSessionUpdateModel
from module_app.entity.vo.app_financing_vo import AgentSessionInfo
from module_app.entity.vo.app_user_vo import AppUserModel
from module_app.service.app_chat_service import AppChatService
from module_app.service.app_company_service import AppCompanyService
from utils.common_util import AssertUtil, get_uuid, get_redis_config, AsyncCacheResponse
from utils.log_util import logger


class AppFinancingService:
    '''
    融资服务
    '''

    @classmethod
    async def runAgent(cls, query_db: AsyncSession,
                       request: ChatFinancingRequest,
                       user: AppUserModel,
                       token: str) -> StreamingResponse:
        '''
        调用agent
        '''
        logger.info(f"---------- [runAgent 报告日志] 接口请求body[{request}] ----------")
        logger.info(f"---------- [runAgent 报告日志] user ----------[{user}] ----------")
        logger.info(f"---------- [runAgent 报告日志] token ----------[{token}] ----------")

        # 1.获取session信息
        global app_session
        session_id = request.sessionId
        if not session_id:
            app_session = await AppChatService.create_session(
                query_db,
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
            session_id = app_session.id
        else:
            app_session = await AppChatDao.get_session_by_id(query_db, request.sessionId)
            AssertUtil.true_service(app_session, "会话不存在")
            AssertUtil.true_service(app_session.user_id == user.id, "用户不匹配")
            session_id = app_session.id
        logger.info(f"---------- [runAgent 报告日志] sessionId ----------[{session_id}] ----------")

        # 2.处理微风企报告
        # if app_session.info:
        #     agentSessionInfo = AgentSessionInfo.from_dict(app_session.info)
        #     reportlist = await AppCompanyService.get_wfq_report(query_db, agentSessionInfo.user_related.report_id)
        #     if len(reportlist) > 0:
        #         model = AppSessionUpdateModel(id=session_id, info=reportlist)
        #         await AppChatService.update_session(query_db, model)
        #         logger.info(f"runAgent session[${session_id}] 更新微风企报告成功")

        # 3.创建消息
        target_message_id = get_uuid()
        await AppChatService.simple_add_message(
            db=query_db,
            sender=user.user_name,
            id=target_message_id,
            session_id=session_id,
            user_id=user.id,
            message=request.message.model_dump()
        )
        logger.info(f"runAgent 创建消息成功:{target_message_id}")

        # 4.调用大模型
        payload = request.message.payload
        logger.info(f"用户{user.id}发送消息：{request.message.content},message_id:{target_message_id}")
        if request.message.type == "COMMAND" and payload and isinstance(payload, dict) and "origin" in payload:
            origin = payload["origin"]
            return StreamingResponse(
                zap_content(origin, request, session_id, user.id),  # 需要改
                # None,
                media_type="text/event-stream"
            )

        # sysmsg = [
        #     {
        #         "role": "system",
        #         "content": await get_prompt(
        #             "law.user_load_file_prompt",
        #             "获取用户上最新的文件,文件ID:{{files[0].file_id}}, 上传时间: {{data}}",
        #             data=datetime.now(),
        #             files=payload["files"]
        #         )
        #     }] if payload and isinstance(payload, dict) and "files" in payload else []
        # feed_back = payload['interrupt_feedback'] \
        #     if (request.message.type == "COMMAND" and payload and 'interrupt_feedback'
        #         in payload) else None
        # redis_config = await get_redis_config("llm_law_agent_max_step_num")  # 改成金融模型
        a = AsyncCacheResponse(
            cls._astream_workflow_generator(user,
                                            app_session,
                                            token,
                                            request,
                                            # sysmsg + [{"role": "user", "content": request.message.content}],
                                            # session_id,
                                            # feed_back,
                                            # request.resources,
                                            # request.max_plan_iterations,
                                            # request.max_step_num or (int(redis_config) if redis_config else 4),
                                            # request.max_search_results,
                                            # request.auto_accepted_plan,
                                            # request.mcp_settings,
                                            # request.enable_background_investigation,
                                            # request.deep_research,
                                            # user.id, target_message_id,
                                            # request.deep_search,
                                            # True,
                                            ), user_id=user.id + ":" + session_id
        )
        return StreamingResponse(
            a.event_generator(),
            media_type="text/event-stream",
            headers={
                "Cache-Control": "no-cache",
                "Access-Control-Allow-Origin": "*",
                "Access-Control-Allow-Headers": "Cache-Control"
            }
        )

    @classmethod
    async def _astream_workflow_generator(cls,
                                          user: AppUserModel,  # 当前用户
                                          session: AppSessionModel,  # 创建的会话
                                          token: str,  # token
                                          payload: ChatFinancingRequest,  # 入参
                                          # messages: List[ChatMessage],
                                          # thread_id: str,
                                          # interrupt_feedback: str,
                                          # resources: List[Resource],
                                          # max_plan_iterations: int,
                                          # max_step_num: int,
                                          # max_search_results: int,
                                          # auto_accepted_plan: bool,
                                          # mcp_settings: dict,
                                          # enable_background_investigation: bool,
                                          # deep_research: bool,
                                          # user_id: str,
                                          # target_message_id: str,
                                          # deep_search: bool = False,
                                          # network_query: bool = False,
                                          ) -> AsyncIterator[str]:
        thread_id = session.id
        async with (build_graph_finalcing_with_postgres() as graph):
            try:
                input_ = {
                    # "messages": messages,
                    # "plan_iterations": 0,
                    # "final_report": "",
                    # "current_plan": None,
                    # "observations": [],
                    # "auto_accepted_plan": auto_accepted_plan,
                    # "enable_background_investigation": enable_background_investigation,
                    # "deep_research": deep_research,
                    # "deep_search": deep_search,
                    # "network_query": network_query,
                    # "service_error": ""
                }
                if payload.message.type == "MESSAGE":
                    input_ = {
                        "messages": [HumanMessage(payload.message.content)],
                        "input_data": "测试消息传递参数"
                    }
                # if payload.message.type == "COMMAND":
                #     if payload.message.command == "CONTINUE":
                #         input_ = Command(resume={"feedback": {
                #             "args": payload.message.payload,
                #         }}
                #         )

                # if interrupt_feedback:
                #     input_ = Command(
                #         resume={
                #             "feedback": interrupt_feedback,
                #             "content": messages[-1]['content'] if messages else None
                #         }
                #     )
                config = {
                    "thread_id": thread_id,
                    "reportId": session.id,
                    "wfqReports": session.info.userRelated.wfqReports if session.info else {},
                    "uscc": session.info.company.companyCode if session.info else {},
                    "companyName": session.info.company.companyName if session.info else "",
                    "userToken": token,
                    # "customCallbacks": [],
                    "hasInfo": session.info,
                    "userInfo": user,
                }
                async for agent, _, event_data in graph.astream(
                        input_,
                        config=config,
                        stream_mode=["messages", "updates", "custom"],
                        subgraphs=True,
                ):
                    logger.info(f"event_data:{event_data}")
                    if isinstance(event_data, dict):
                        if "__interrupt__" in event_data:
                            state = await graph.aget_state(config)
                            yield await cls.handle_interrupt(event_data, state, config)
                        else:
                            pass
                            if "reporter" in event_data \
                                    and isinstance(event_data["reporter"], dict) and "final_report" in event_data[
                                "reporter"] \
                                    and "document_id" in event_data["reporter"] and "document_version_id" in event_data[
                                "reporter"] and "document_name" in event_data["reporter"]:

                                final_content = event_data['reporter']['final_report']
                                document_id = event_data['reporter']['document_id']
                                document_version_id = event_data['reporter']['document_version_id']
                                document_name = event_data['reporter']['document_name']
                                current_thread_id = config['thread_id']

                                yield cls._make_event(
                                    "interrupt",
                                    {
                                        "thread_id": current_thread_id,
                                        "id": document_id,
                                        "role": "assistant",
                                        "finish_reason": "interrupt",
                                        "options": [
                                            {"text": document_name, "value": final_content,
                                             "document_id": document_id,
                                             "document_version_id": document_version_id,
                                             "document_name": document_name}
                                        ]
                                    }
                                )
                            elif "messages" in event_data:
                                if "service_error" in event_data and event_data["service_error"] == "service_fallback":
                                    asyncio.create_task(
                                        AppChatService.simple_add_message(
                                            session_id=config['thread_id'],
                                            user_id=config['user_id'],
                                            message={
                                                "type": "INTERRUPT",
                                                "content": {
                                                    "type": 'SERVICE_FALLBACK',
                                                    "payload": {
                                                        "message": "未找到相关背景，已改用推理模式解答"
                                                    },
                                                }
                                            }
                                        )
                                    )

                                    yield cls._make_event(
                                        "interrupt",
                                        {
                                            "thread_id": config['thread_id'],
                                            "id": config['user_id'],
                                            "role": "assistant",
                                            "content": '未找到相关背景，已改用推理模式解答',
                                            "finish_reason": "interrupt",
                                            "options": [
                                                {
                                                    "text": '降级策略',
                                                    "value": "SERVICE_FALLBACK",
                                                    "reason": "未找到相关背景，已改用推理模式解答"
                                                }
                                            ],
                                        },
                                    )
                            else:
                                # logger.info(f"event_data.1:{event_data},{type(event_data)}")
                                pass
                        continue
                    message_chunk, message_metadata = cast(
                        tuple[BaseMessage, dict[str, Any]], event_data
                    )
                    # 返回前端的消息
                    event_stream_message: dict[str, Any] = {
                        "thread_id": thread_id,
                        "agent": agent[0].split(":")[0],
                        "id": message_chunk.id,
                        "role": "assistant",
                        "content": message_chunk.content,
                        # "additional_kwargs": message_chunk.additional_kwargs
                    }
                    content = message_chunk.content
                    if content is None or (isinstance(content, str) and content.strip().lower() in ("true", "false")):
                        continue
                    if message_chunk.response_metadata.get("finish_reason"):
                        event_stream_message["finish_reason"] = message_chunk.response_metadata.get(
                            "finish_reason"
                        )
                    if isinstance(message_chunk, ToolMessage):
                        # Tool Message - Return the result of the tool call
                        event_stream_message["tool_call_id"] = message_chunk.tool_call_id
                        yield cls._make_event("tool_call_result", event_stream_message)
                        await asyncio.sleep(0.01)
                    elif isinstance(message_chunk, AIMessageChunk):
                        # AI Message - Raw message tokens
                        if message_chunk.tool_calls:
                            # AI Message - Tool Call
                            event_stream_message["tool_calls"] = message_chunk.tool_calls
                            event_stream_message["tool_call_chunks"] = (
                                message_chunk.tool_call_chunks
                            )
                            yield cls._make_event("tool_calls", event_stream_message)
                        elif message_chunk.tool_call_chunks:
                            # AI Message - Tool Call Chunks
                            event_stream_message["tool_call_chunks"] = (
                                message_chunk.tool_call_chunks
                            )
                            yield cls._make_event("tool_call_chunks", event_stream_message)
                        else:
                            yield cls._make_event("message_chunk", event_stream_message)
                        await asyncio.sleep(0.01)
                yield cls._make_event("done", {"thread_id": thread_id, "agent": ""})
            except CancelledError as ex:
                yield cls._make_event("stop", {"thread_id": thread_id, "agent": ""})
                logger.error(f"生产者被终止,session_id:{thread_id},异常：{ex}")
                raise

    @classmethod
    def _make_event(cls, event_type: str, data: dict[str, Any]):
        if data.get("content") == "":
            data.pop("content")
        return f"event: {event_type}\ndata: {json.dumps(data, ensure_ascii=False)}\n\n"

    @classmethod
    async def handle_interrupt(cls, event_data, state, config: dict):
        val = event_data["__interrupt__"][0].value
        if not isinstance(val, dict):
            return
        if "type" not in val:
            return
        if val["type"] == "document_review":
            doc_id = val['document_id'] if "document_id" in val and "请提供文档" != val['document_id'] else None
            content = await get_prompt(
                "law.docReview.nextStepContent",
                "您好,很高兴为您服务,请选择下面按钮使用文档审查或文档阅读功能",
                doc_id=doc_id
            )
            job_id = get_uuid()
            asyncio.create_task(
                AppChatService.simple_add_message(
                    session_id=config['thread_id'],
                    user_id=config['user_id'],
                    message={
                        "type": "INTERRUPT",
                        "content": {
                            "type": "REVIEW_DOC",
                            "payload": {
                                "message": content,
                            },
                        },
                        "options": [
                            {"text": "文档审查", "value": "document_review", "file_id": doc_id, "job_id": job_id},
                            {"text": "文档阅读", "value": "document_read", "file_id": doc_id, "job_id": job_id}
                        ]
                    }
                )
            )
            return cls._make_event(
                "interrupt",
                {
                    "thread_id": config['thread_id'],
                    "id": event_data["__interrupt__"][0].ns[0],
                    "role": "assistant",
                    "content": content,
                    "finish_reason": "interrupt",
                    "options": [
                        {"text": "文档审查", "value": "document_review", "file_id": doc_id, "job_id": job_id},
                        {"text": "文档阅读", "value": "document_read", "file_id": doc_id, "job_id": job_id}
                    ]
                }
            )
        elif val["type"] == "GENERATE_DOCUMENT":
            if val['args']['contract_type'] == 'not_contract':
                val['args']['contract_type'] = ''
            asyncio.create_task(
                AppChatService.simple_add_message(
                    session_id=config['thread_id'],
                    user_id=config['user_id'],
                    message={
                        "type": "INTERRUPT",
                        "content": {
                            "type": 'GENERATE_DOCUMENT',
                            "payload": {
                                "message":
                                    "您好，很高兴为您服务，请您告诉我更详细的信息，我能更准确的问你服务",
                                "args": val['args']
                            },
                        },
                        "reasoning_content": "",
                    }
                )
            )

            content = await get_prompt(
                "law.docGenerate.nextStepContent",
                "您好,很高兴为您服务,请点击下面按钮跳转至文档生成",
                val=val
            )
            return cls._make_event(
                "interrupt",
                {
                    "thread_id": config['thread_id'],
                    "id": event_data["__interrupt__"][0].ns[0],
                    "role": "assistant",
                    "content": content,
                    "finish_reason": "interrupt",
                    "options": [
                        {
                            "text": await get_prompt("coordinator.generate_contract.text", "文档生成", val=val),
                            "value": await get_prompt("coordinator.generate_contract.value", "document_generate",
                                                      val=val),
                            "args": val['args']
                        }
                    ],
                },
            )
        elif val["type"] == "HUMAN_SERVICE":
            asyncio.create_task(
                AppChatService.simple_add_message(
                    session_id=config['thread_id'],
                    user_id=config['user_id'],
                    message={
                        "type": "INTERRUPT",
                        "content": {
                            "type": 'SHOW_CARD',
                            "payload": {
                                "message":
                                    "您好,我已经获取到您的需求，请稍等进入人工智能客服进行服务",
                                "type": "HUMAN_SERVICE_LIST_CARD"
                            },
                        },
                        "reasoning_content": "",
                    }
                )
            )
            content = await get_prompt(
                "law.docGenerate.human_service",
                "您好,很高兴为您服务,请点击下面按钮跳转至人工服务",
                val=val
            )

            return cls._make_event(
                "interrupt",
                {
                    "thread_id": config['thread_id'],
                    "id": event_data["__interrupt__"][0].ns[0],
                    "role": "assistant",
                    "content": content,
                    "finish_reason": "interrupt",
                    "options": [
                        {
                            "text": '人工服务',
                            "value": "HUMAN_SERVICE_LIST_CARD",
                            "reason": val['reason']
                        }
                    ],
                },
            )
        else:
            return cls._make_event(
                "interrupt",
                {
                    "thread_id": config['thread_id'],
                    "id": event_data["__interrupt__"][0].ns[0],
                    "role": "assistant",
                    "content": event_data["__interrupt__"][0].value['content'],
                    "finish_reason": "interrupt",
                    "options": [
                        {"text": "编辑", "value": "edit_plan"},
                        {"text": "开始", "value": "accepted"},
                    ],
                },
            )

    @classmethod
    async def general_business_report(cls,
                                      query_db: AsyncSession,
                                      request: CompanyRequest,
                                      user: AppUserModel,
                                      token: str) -> Response | None:
        logger.info(
            f"---------- [general_business_report 报告日志] 接口请求body[{request}\n{user}\n{token}] ----------")
        try:
            # 1.获取session信息
            global app_session
            session_id = request.sessionId
            if not session_id:
                app_session = await AppChatService.create_session(
                    query_db,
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
                session_id = app_session.id
            else:
                app_session = await AppChatDao.get_session_by_id(query_db, request.sessionId)
                AssertUtil.true_service(app_session, "会话不存在")
                AssertUtil.true_service(app_session.user_id == user.id, "用户不匹配")
                session_id = app_session.id
            logger.info(f"---------- [runAgent 报告日志] sessionId ----------[{session_id}] ----------")

            # 3.创建消息
            target_message_id = get_uuid()
            await AppChatService.simple_add_message(
                db=query_db,
                sender=user.user_name,
                id=target_message_id,
                session_id=session_id,
                user_id=user.id,
                message=request.message.model_dump()
            )
            logger.info(f"runAgent 创建消息成功:{target_message_id}")

            return await ReportCreateService.generate_business_report_main(session_id,
                                                                           target_message_id,
                                                                           user.id,
                                                                           request.taxName,
                                                                           request.taxNumber,
                                                                           request.category,
                                                                           token)
        except Exception as e:
            logger.error(f"---------- [general_business_report 报告日志] 接口请求失败[{str(e)}] ----------")
            return None
