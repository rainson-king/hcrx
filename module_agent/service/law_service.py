import asyncio
import json
from asyncio import CancelledError
from typing import List, cast, AsyncIterator

from langchain_core.messages import AIMessageChunk, ToolMessage, BaseMessage, SystemMessage
from langgraph.types import Command

from module_agent.graph.builder import build_graph_with_postgres
from module_agent.graph.nodes import get_prompt
from module_agent.llms.llm import get_llm_by_type
from module_agent.rag.retriever import Resource
from module_agent.server.chat_request import (
    ChatMessage, ChatRequest, DifferentResponse
)
from module_app.service.app_chat_service import AppChatService
from utils.common_util import get_uuid
from utils.log_util import logger


async def handle_interrupt(event_data, state, config: dict):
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
        return _make_event(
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
        if val['args']['contract_type']=='not_contract':
            val['args']['contract_type']=''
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
        return _make_event(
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
                        "value": await get_prompt("coordinator.generate_contract.value", "document_generate", val=val),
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

        return _make_event(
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
        return _make_event(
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


async def zap_content(origin, request: ChatRequest, session_id, user_id):
    from module_agent.prose.graph.builder import build_graph as build_prose_graph
    async with build_prose_graph() as workflow:
        config = {"configurable": {"thread_id": session_id}}
        events = workflow.astream(
            {
                "content": origin,
                "command": request.message.content,
                "option": "zap"
            },
            stream_mode="values", subgraphs=True, config=config
        )
        async for _, event in events:
            pass
        state = await workflow.aget_state(config)
        yield _make_event(
            "interrupt",
            {
                "thread_id": session_id,
                "id": session_id,
                "role": "assistant",
                "finish_reason": "interrupt",
                "origin": origin,
                "zap": state.values['output'],
                "options": [
                    {"text": "修改", "value": "edit"},
                    {"text": "插入内容", "value": "insert"},
                ]
            }
        )

        asyncio.create_task(
            AppChatService.simple_add_message(
                session_id=session_id,
                user_id=user_id,
                message={
                    "type": "INTERRUPT",
                    "content": {
                        "type": 'ZAP',
                        "origin": origin,
                        "zap": state.values['output'],
                        "options": [
                            {"text": "修改", "value": "edit"},
                            {"text": "插入内容", "value": "insert"},
                        ]
                    },
                }
            ))


async def _astream_workflow_generator(
        messages: List[ChatMessage],
        thread_id: str,
        resources: List[Resource],
        max_plan_iterations: int,
        max_step_num: int,
        max_search_results: int,
        auto_accepted_plan: bool,
        interrupt_feedback: str,
        mcp_settings: dict,
        enable_background_investigation: bool,
        deep_research: bool,
        user_id: str,
        target_message_id: str,
        deep_search: bool = False,
        network_query: bool = False
) -> AsyncIterator['str']:
    async with (build_graph_with_postgres() as graph):
        try:
            input_ = {
                "messages": messages,
                "plan_iterations": 0,
                "final_report": "",
                "current_plan": None,
                "observations": [],
                "auto_accepted_plan": auto_accepted_plan,
                "enable_background_investigation": enable_background_investigation,
                "deep_research": deep_research,
                "deep_search": deep_search,
                "network_query": network_query,
                "service_error": ""
            }
            if interrupt_feedback:
                input_ = Command(
                    resume={
                        "feedback": interrupt_feedback,
                        "content": messages[-1]['content'] if messages else None
                    }
                )
            config = {
                "thread_id": thread_id,
                "resources": resources,
                "max_plan_iterations": max_plan_iterations,
                "max_step_num": max_step_num,
                "max_search_results": max_search_results,
                "mcp_settings": mcp_settings,
                "user_id": user_id,
                "message_id": target_message_id,
                "configurable": {"thread_id": thread_id},
                "deep_research": deep_research
            }
            async for agent, _, event_data in graph.astream(
                    input_,
                    config=config,
                    stream_mode=["messages", "updates", "values"],
                    subgraphs=True,
            ):
                # if isinstance(event_data, tuple):
                #     if not isinstance(event_data[0], AIMessageChunk):
                #         logger.info(f"event_data.0:{event_data},{type(event_data)}")

                if isinstance(event_data, dict):
                    if "__interrupt__" in event_data:
                        state = await graph.aget_state(config)
                        yield await handle_interrupt(event_data, state, config)
                    else:
                        if "reporter" in event_data \
                                and isinstance(event_data["reporter"], dict) and "final_report" in event_data["reporter"] \
                                and "document_id" in event_data["reporter"] and "document_version_id" in event_data[
                            "reporter"] and "document_name" in event_data["reporter"]:

                            final_content = event_data['reporter']['final_report']
                            document_id = event_data['reporter']['document_id']
                            document_version_id = event_data['reporter']['document_version_id']
                            document_name = event_data['reporter']['document_name']
                            current_thread_id = config['thread_id']

                            yield _make_event(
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

                                yield _make_event(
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
                    tuple[BaseMessage, dict[str, any]], event_data
                )
                event_stream_message: dict[str, any] = {
                    "thread_id": thread_id,
                    "agent": agent[0].split(":")[0],
                    "id": message_chunk.id,
                    "role": "assistant",
                    "content": message_chunk.content,
                    "additional_kwargs": message_chunk.additional_kwargs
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
                    yield _make_event("tool_call_result", event_stream_message)
                    await asyncio.sleep(0.01)
                elif isinstance(message_chunk, AIMessageChunk):
                    # AI Message - Raw message tokens
                    if message_chunk.tool_calls:
                        # AI Message - Tool Call
                        event_stream_message["tool_calls"] = message_chunk.tool_calls
                        event_stream_message["tool_call_chunks"] = (
                            message_chunk.tool_call_chunks
                        )
                        yield _make_event("tool_calls", event_stream_message)
                    elif message_chunk.tool_call_chunks:
                        # AI Message - Tool Call Chunks
                        event_stream_message["tool_call_chunks"] = (
                            message_chunk.tool_call_chunks
                        )
                        yield _make_event("tool_call_chunks", event_stream_message)
                    else:
                        # AI Message - Raw message tokens
                        yield _make_event("message_chunk", event_stream_message)
                    await asyncio.sleep(0.01)
            yield _make_event("done", {"thread_id": thread_id,"agent":""})
        except CancelledError:
            yield _make_event("stop", {"thread_id": thread_id, "agent": ""})
            logger.error(f"生产者被终止,session_id:{thread_id},message:{messages}")
            raise
def _make_event(event_type: str, data: dict[str, any]):
    if data.get("content") == "":
        data.pop("content")
    return f"event: {event_type}\ndata: {json.dumps(data, ensure_ascii=False)}\n\n"


async def llm_compare(diff_result:str)->DifferentResponse:
    llm = await get_llm_by_type("contract_compare")
    prompt = await get_prompt("prose_contract_compare","", diff_result=diff_result)
    logger.info(f"contract_compare_prompt: {prompt}")
    diff_content = await llm.with_structured_output(
        DifferentResponse, method='json_mode'
    ).ainvoke(
        [SystemMessage(content=prompt)]
    )
    logger.info(f"contract_compare_result: {diff_content.differences}")
    return diff_content