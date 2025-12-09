import asyncio
import inspect
import json
import os
import random
from datetime import datetime
from typing import Annotated, Literal, Optional, Union, Any, Dict

from jinja2 import Template
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage
from langchain_core.runnables import RunnableConfig
from langchain_core.tools import tool
from langchain_mcp_adapters.client import MultiServerMCPClient
from langgraph.types import Command, interrupt
from langfuse import Langfuse, get_client
from langfuse.langchain import CallbackHandler
from config.database import AsyncSessionLocal
from config.env import LangfuseConfig
from module_admin.dao.user_dao import UserDao
from module_agent.agents.agents import create_agent
from module_agent.config.configuration import Configuration
from module_agent.config.tools import SELECTED_SEARCH_ENGINE, SearchEngine
from module_agent.constants.contract_chrecklist import ContractTypeEnum
from module_agent.graph.types import State
from module_agent.llms.llm import get_llm_by_config
from module_agent.prompts.planner_model import Plan, StepType
from module_agent.prompts.template import apply_template_from_redis
from module_agent.tools.crawl import crawl_tool
from module_agent.tools.python_repl import python_repl_tool
from module_agent.tools.retriever import get_retriever_tool
from module_agent.tools.search import LoggedTavilySearch
from module_agent.tools.search import get_web_search_tool
from module_agent.utils.documeny_map_util import DEFAULT_CONTRACT_TYPE, CONTRACT_TYPE_MAPPING, DEFAULT_CONTRACT_NAME
from module_agent.utils.json_utils import repair_json_output
from module_app.service.app_chat_service import AppChatService
from utils.common_util import get_uuid, get_redis_config
from utils.log_util import logger
from requests.exceptions import ConnectTimeout, ReadTimeout, ConnectionError

LOCALE = "zh-CN"


# langfuse = Langfuse(
#     secret_key=LangfuseConfig.LANGFUSE_SECRET_KEY,
#     public_key=LangfuseConfig.LANGFUSE_PUBLIC_KEY,
#     host=LangfuseConfig.LANGFUSE_BASE_URL
# )
#
# langfuse_handler = CallbackHandler()


async def background_investigation_node(
        state: State, config: RunnableConfig
) -> Command[Literal["planner"]]:
    logger.info(f"{config['metadata']['message_id']},background investigation node is running.")
    configurable = Configuration.from_runnable_config(config)
    query = state["messages"][-1].content
    if SELECTED_SEARCH_ENGINE == SearchEngine.TAVILY.value:
        searched_content = LoggedTavilySearch(
            max_results=configurable.max_search_results
        ).invoke(query)
        background_investigation_results = None
        if isinstance(searched_content, list):
            background_investigation_results = [
                {"title": elem["title"], "content": elem["content"]}
                for elem in searched_content
            ]
        else:
            logger.error(
                f"{config['metadata']['message_id']},web search returned malformed response: {searched_content}")
    else:
        background_investigation_results = get_web_search_tool(
            configurable.max_search_results
        ).invoke(query)
    return Command(
        update={
            "background_investigation_results": json.dumps(
                background_investigation_results, ensure_ascii=False
            )
        },
        goto="planner",
    )


async def planner_node(
        state: State, config: RunnableConfig
) -> Command[Literal["human_feedback", "reporter"]]:
    """Planner node that generate the full plan."""
    logger.info(f"{config['metadata']['message_id']},Planner generating full plan")
    configurable = Configuration.from_runnable_config(config)
    plan_iterations = state["plan_iterations"] if state.get("plan_iterations", 0) else 0
    messages = await apply_template_from_redis("planner", state, configurable)

    if (
            plan_iterations == 0
            and state.get("enable_background_investigation")
            and state.get("background_investigation_results")
    ):
        messages += [
            {
                "role": "user",
                "content": (
                        "background investigation results of user query:\n"
                        + state["background_investigation_results"]
                        + "\n"
                ),
            }
        ]

    llm = (await get_llm_by_config(False, True)).with_structured_output(
        Plan, method="json_mode"
    )
    # if the plan iterations is greater than the max plan iterations, return the reporter node
    if plan_iterations >= configurable.max_plan_iterations:
        return Command(goto="reporter")
    logger.debug(f"{config['metadata']['message_id']},Current state messages: {state['messages']}")
    response = await llm.ainvoke(messages)
    logger.info(f"{config['metadata']['message_id']},Planner response: {response}")
    full_response = response.model_dump_json(indent=4, exclude_none=True)
    logger.info(f"{config['metadata']['message_id']},Planner response structured: {full_response}")

    try:
        curr_plan = json.loads(repair_json_output(full_response))
    except json.JSONDecodeError:
        logger.info(f"{config['metadata']['message_id']},Planner response is not a valid JSON")
        if plan_iterations > 0:
            return Command(goto="reporter")
        else:
            return Command(goto="__end__")

    thread_id = config['metadata']['thread_id']
    user_id = config['metadata']['user_id']
    plan_json_str = json.dumps(curr_plan, ensure_ascii=False)
    asyncio.create_task(
        AppChatService.simple_add_message(
            session_id=thread_id,
            user_id=user_id,
            message={
                "type": "PLAN",
                "content": plan_json_str
            }
        )
    )
    # if curr_plan.get("has_enough_context"):
    #     logger.info(f"{config['metadata']['message_id']},Planner response has enough context")
    #     new_plan = Plan.model_validate(curr_plan)
    #     return Command(
    #         update={
    #             "messages": [AIMessage(content=full_response, name="planner")],
    #             "current_plan": new_plan
    #         },
    #         goto="reporter",
    #     )
    return Command(
        update={
            "messages": [AIMessage(content=full_response, name="planner")],
            "current_plan": full_response
        },
        goto="human_feedback",
    )


async def human_feedback_node(
        state, config: RunnableConfig
) -> Command[Literal["planner", "research_team", "reporter", "__end__"]]:
    current_plan = state.get("current_plan", "")
    # check if the plan is auto accepted
    auto_accepted_plan = state.get("auto_accepted_plan", False)
    if not auto_accepted_plan:
        feedback = interrupt({"type": "plan_review", "content": "Please Review the Plan."})
        # if the feedback is not accepted, return the planner node
        if feedback and isinstance(feedback, dict) and "feedback" in feedback:
            if feedback['feedback'].upper().startswith("EDIT_PLAN"):
                return Command(
                    update={
                        "messages": [
                            HumanMessage(content=f"{feedback['feedback']}{feedback['content']}", name="feedback"),
                        ],
                    },
                    goto="planner",
                )
            elif feedback['feedback'].upper().startswith("ACCEPTED"):
                logger.info(f"{config['metadata']['message_id']},Plan is accepted by user.")
            else:
                raise TypeError(f"{config['metadata']['message_id']},Interrupt value of {feedback} is not supported.")

    # if the plan is accepted, run the following node
    plan_iterations = state["plan_iterations"] if state.get("plan_iterations", 0) else 0
    goto = "research_team"
    try:
        current_plan = repair_json_output(current_plan)
        # increment the plan iterations
        plan_iterations += 1
        # parse the plan
        new_plan = json.loads(current_plan)
        if new_plan["has_enough_context"]:
            goto = "reporter"
    except json.JSONDecodeError:
        logger.warning(f"{config['metadata']['message_id']},Planner response is not a valid JSON")
        if plan_iterations > 0:
            return Command(goto="reporter")
        else:
            return Command(goto="__end__")

    return Command(
        update={
            "current_plan": Plan.model_validate(new_plan),
            "plan_iterations": plan_iterations,
            "locale": new_plan["locale"],
        },
        goto=goto,
    )


async def get_prompt(name: str, default: str = None, **kwargs):
    from module_app.service.app_document_service import AppDocumentService
    prompt = await AppDocumentService.simple_get_prompt_by_name(name)
    if not prompt and not default:
        raise ValueError(f"Redis 中未找到键为 {name} 的模板")
    if prompt:
        c = prompt.prompt_content
    else:
        c = default
    template = Template(c)
    return template.render(**kwargs)


async def handle_handoff_tool_call(tool_call, update_dic: dict):
    from module_app.service.app_document_service import AppDocumentService
    # 提取 missing_info_prompt 和 is_missing_key_info
    is_missing_key_info = tool_call.get("args", {}).get("is_missing_key_info")
    missing_info_prompt = tool_call.get("args", {}).get("missing_info_prompt")
    user_requirement = tool_call.get("args", {}).get("user_requirement")
    document_type = tool_call.get("args", {}).get("document_type")
    if document_type:
        contents = await AppDocumentService.simple_get_risk_list_by_type(document_type)
        document_requirements = contents
        review_degree = "均势"
        review_stance = "中立"
    else:
        document_requirements = ""
        review_degree = "均势"
        review_stance = "中立"
    content = await get_prompt(
        "coordinator.handoff_too_call",
        "当前上下文缺失关键信息，请不要继续调用任何工具。1、直接回复文本让用户补充相关信息：{{missing_info_prompt}}；2、相关要求和风险：{{document_requirements}}",
        user_requirement=user_requirement,
        document_requirements=document_requirements,
        review_stance=review_stance,
        review_degree=review_degree,
        missing_info_prompt=missing_info_prompt,
        document_type=document_type
    )
    # 如果两个条件都满足，则跳转到 root
    if is_missing_key_info and missing_info_prompt:
        return Command(
            goto="coordinator",
            update={
                "user_requirement": user_requirement,
                "document_type": document_type,
                "document_requirements": document_requirements,
                "review_stance": review_stance,
                "review_degree": review_degree,
                "messages": [
                    AIMessage(
                        content=content,
                        name="pre_planner"
                    )
                ]
            }
        )
    update_dic['user_requirement'] = user_requirement
    update_dic['document_requirements'] = document_requirements
    update_dic['review_degree'] = review_degree
    update_dic['review_stance'] = review_stance

    update_dic['document_type'] = document_type
    if tool_locale := tool_call.get("args", {}).get("locale"):
        update_dic['locale'] = tool_locale
    return None


async def handle_document_review(tool_call, update_dict: dict):
    # 返回一个中断命令，等待用户提供最新的文档ID
    interrupt(
        {"type": "document_review", "document_id": tool_call.get("args", {}).get("document_id")}
    )


async def handle_generate_contract(tool_call, update_dic: dict):
    from module_app.service.app_document_service import AppDocumentService
    user_form = interrupt({
        "type": "GENERATE_DOCUMENT", "args": tool_call.get("args", {}),
    })
    content = await get_prompt(
        "coordinator.handle_generate_contract",
        "",
        args=tool_call.get("args", {}),
        form=user_form,

    )
    update_dic['messages'] = [SystemMessage(content=content)]
    update_dic['user_requirement'] = content
    update_dic['document_type'] = tool_call.get("args", {}).get("contract_type")
    if tool_call.get("args", {}).get("contract_type"):
        document_requirements = await AppDocumentService.simple_get_risk_list_by_type(
            tool_call.get("args", {}).get("contract_type"))
        if document_requirements:
            update_dic['document_requirements'] = document_requirements
            update_dic['review_degree'] = "均势"
            update_dic['review_stance'] = "中立"


async def handle_human_service(tool_call, update_dic: dict):
    """处理人工服务请求"""
    interrupt({
        "type": "HUMAN_SERVICE",
        "reason": tool_call.get("reason", "客户请求人工服务")
    })

    content = await get_prompt(
        "human.service",
        "正在为您转接人工客服，请稍候..",
        reason=tool_call.get("reason", {})
    )
    # 可选：更新系统消息
    update_dic['messages'] = [SystemMessage(content=content)]


handle_tool_call_map = {
    "handoff_to_planner": handle_handoff_tool_call,
    "document_review": handle_document_review,
    "document_read": handle_document_review,
    "generate_contract": handle_generate_contract,
    "human_service": handle_human_service
}


async def tool_call_check(tool_call, update_dic: dict):
    callfunc = handle_tool_call_map.get(tool_call.get("name", ""))
    if callfunc:
        if inspect.iscoroutinefunction(callfunc):
            com = await callfunc(tool_call, update_dic)
        else:
            com = callfunc(tool_call, update_dic)
        if com is not None:
            return com


@tool
def document_review(
        document_id: Annotated[str, "要审查的最新的文档ID"]
):
    """此工具可以文档审查,合同审查等操作"""
    # 此工具不返回任何内容：仅用于让 LLM 发出需要转交 文档审查的 的信号
    return


@tool
def document_read(
        document_id: Annotated[str, "要阅读的最新的文档ID"]
):
    """此工具用于触发文档阅读流程，仅用于发送中断信号"""
    return


@tool
def generate_contract(
        contract_type: Annotated[ContractTypeEnum, "用户想生成的合同类型"],
        format_requirements: Annotated[Literal["默认"], "用户想生成的合同格式"],
        party_a: Annotated[str, "甲方名称"],
        party_b: Annotated[str, "乙方名称"],
        contract_content: Annotated[str, "用户想生成的合同内容"],
        special_terms: Annotated[str, "特殊条款"],
        document_reviews: Annotated[bool, "用户是否开启合同审查默认是false"],
):
    """此工具发出中断,让用户输入表单内容"""
    return


@tool
def human_service(
        reason: Annotated[str, "转人工服务的原因描述"]
):
    """此工具用于触发中断流程，用户明确提出转人工客户或询问客服时进行调用

        注意：此工具不返回任何内容，仅用于发送中断信号
    """
    return


async def check_contract_info_completeness(state: State) -> bool:
    """使用大模型检查 content 是否包含所有必要信息"""
    try:
        # 1. 安全获取消息内容
        if not state or not isinstance(state.get("messages"), list) or len(state["messages"]) == 0:
            logger.warning("Invalid state or empty messages")
            return False

        last_message = state["messages"][-1]
        if not hasattr(last_message, "content") or not last_message.content:
            logger.warning("Last message has no content")
            return False

        # 2. 安全获取提示模板
        prompt = await get_prompt(
            "content.if.complete",
            "",
            content=last_message.content
        )
        llm_response = (
            await get_llm_by_config(state.get("deep_search", False), state.get("network_query", False))).invoke(
            input=prompt)

        # 4. 严格的响应验证
        response_content = getattr(llm_response, "content", "").strip().lower()
        if response_content not in ("true", "false"):
            logger.warning(f"Unexpected LLM response: {response_content}")
            return False

        return response_content == "true"

    except asyncio.TimeoutError:
        logger.error("LLM response timeout")
        return False
    except Exception as e:
        logger.exception(f"Error checking contract completeness")
        return False


async def coordinator_node(
        state: State, config: RunnableConfig
) -> Union[Command[Literal["planner", "background_investigator", "__end__"]], dict]:
    deep_research = config.get("metadata", {}).get("deep_research", True)
    is_missing_key_info_annotated = await get_prompt(
        "coordinator.annotated.is_missing_key_info",
        "当前上下文是否缺失关键信息需要用户提供"
    )
    missing_info_prompt_annotated = await get_prompt(
        "coordinator.annotated.missing_info_prompt",
        "如果当前上下文缺失关键信息，需要用户提供的内容"
    )

    @tool
    def handoff_to_planner(
            task_title: Annotated[str, "待交接任务的标题"],
            user_requirement: Annotated[str, "用户最终的需求"],
            is_missing_key_info: Annotated[bool, is_missing_key_info_annotated],
            missing_info_prompt: Annotated[Optional[str], missing_info_prompt_annotated],
            locale: Annotated[str, "用户检测到的语言区域（zh-CN）"],
            document_type: Annotated[ContractTypeEnum, "用户要求生成的文档类型枚举"],
    ):
        """将任务交接给 planner agent 进行规划"""
        # 此工具不返回任何内容：仅用于
        # 让 LLM 发出需要转交 planner agent 的信号
        return

    """Coordinator node that communicate with customers."""
    logger.info(f"{config['metadata']['message_id']},Coordinator talking")
    configurable = Configuration.from_runnable_config(config)
    content_is_complete = await check_contract_info_completeness(state)
    state = {
        "content_is_complete": content_is_complete,
        **state
    }

    if content_is_complete:
        tools = [handoff_to_planner, document_review, document_read, human_service] if deep_research else [
            human_service, document_review, document_read]
    else:
        tools = [handoff_to_planner, document_review, document_read, generate_contract,
                 human_service] if deep_research else [
            human_service, document_review, document_read]

    messages = await apply_template_from_redis("coordinator", state)
    response = await (
        await get_llm_by_config(state.get("deep_search", False), state.get("network_query", False))
    ).bind_tools(
        tools
    ).ainvoke(messages)
    logger.debug(f"{config['metadata']['message_id']},Current state messages: {state['messages']}")

    goto = "__end__"
    locale = LOCALE
    update_dict = {"locale": locale, "resources": configurable.resources}
    if len(response.tool_calls) > 0:
        goto = "planner" if deep_research else goto
        if state.get("enable_background_investigation") and deep_research:
            # if the search_before_planning is True, add the web search tool to the planner agent
            goto = "background_investigator"
        for tool_call in response.tool_calls:
            if not deep_research and tool_call['name'] not in ["human_service", "document_review", "document_read"]:
                continue
            cmd = await tool_call_check(tool_call, update_dict)
            if not cmd:
                continue
            return cmd
    else:
        logger.warning(
            f"{config['metadata']['message_id']},Coordinator response contains no tool calls. Terminating workflow execution."
        )
        logger.debug(f"{config['metadata']['message_id']},Coordinator response: {response}")
    if response.content:
        m = {"content": response.content, "type": "MESSAGE"}
        if response.additional_kwargs and "reasoning_content" in response.additional_kwargs:
            m["reasoning_content"] = response.additional_kwargs["reasoning_content"]
        asyncio.create_task(
            AppChatService.simple_add_message(
                session_id=config['metadata']['thread_id'], user_id=config['metadata']['user_id'], message=m
            )
        )

    if goto == "planner":
        update_dict = {
            **update_dict,
            "observations": [],
            # "prompt_report": "",
            "document_all_contract": "",
            # "document_requirements": ""
        }

    return Command(update=update_dict, goto=goto)


async def document_all_contract_node(state: State, config: RunnableConfig):
    logger.info(f"{config['metadata']['message_id']},根据通用结构，定义当前文档的最终文档大纲")
    invoke_messages = await apply_template_from_redis("planner.new", None)
    user_requirement = state.get("user_requirement", '')
    invoke_messages.append(
        HumanMessage(content=f"用户的的最终要求是：{user_requirement}", name="user")
    )

    logger.info(f"{config['metadata']['message_id']},document_all_contract_node invoke: {invoke_messages}")
    response = await (
        await get_llm_by_config(state.get("deep_search", False), state.get("network_query", False),
                                "document_all_contract_node")
    ).ainvoke(invoke_messages)
    logger.info(f"{config['metadata']['message_id']},document_all_contract_node response: {response.content}")
    return Command(update={"document_all_contract": response.content}, goto="reporter")


# async def prompt_reporter_node(state: State, config: RunnableConfig):
#     """Prompt reporter node that write a final document prompt"""
#     logger.info(f"{config['metadata']['message_id']},Prompt reporter write document prompt")
#
#     invoke_messages = await apply_template_from_redis("prompt_reporter", None)
#     user_requirement = state.get("user_requirement", '')
#     invoke_messages.append(
#         HumanMessage(content=f"用户的的最终要求是：{user_requirement}", name="user")
#     )
#     logger.info(f"{config['metadata']['message_id']},Prompt reporter invoke: {invoke_messages}")
#     response = await (
#         await get_llm_by_config(state.get("deep_search", False), state.get("network_query", False), "prompt_reporter")
#     ).ainvoke(input=invoke_messages)
#     logger.info(f"{config['metadata']['message_id']},Prompt reporter response: {response.content}")
#     return Command(update={"prompt_report": response.content}, goto="reporter")


async def save_report(state, config, current_plan, response_content):
    if all(step.execution_res for step in current_plan.steps):
        # 持久化
        all_steps = [
            {
                "title": step.title,
                "type": step.step_type.value if step.step_type else "research",
                "content": step.execution_res,
                "done": True
            }
            for step in current_plan.steps
        ]

        from module_app.service.app_document_service import AppDocumentService
        async with AsyncSessionLocal() as db:
            # 创建文档
            user_requirement = ""
            document_type = ""

            if isinstance(state, dict):
                user_requirement = state.get("user_requirement", "")
                document_type = state.get("document_type", "")
            if not document_type and user_requirement:
                try:
                    document_type = await AppDocumentService.classify_contract(db, user_requirement,
                                                                               config['metadata']['user_id'])
                except Exception as e:
                    logger.error(f"Contract classification failed: {str(e)}")
                    document_type = DEFAULT_CONTRACT_TYPE  # 使用默认值

            # 获取中文名称
            chinese_name = CONTRACT_TYPE_MAPPING.get(document_type, DEFAULT_CONTRACT_NAME)
            version_number = datetime.now().strftime("%Y%m%d%H%M%S") + f"{random.randint(0, 99):02d}"
            docName = chinese_name + version_number
            doc = await AppDocumentService.create(db, config['metadata']['user_id'], config['metadata']['thread_id'],
                                                  response_content, docName)
            message_data = {
                "type": "RESEARCH",
                "content": {
                    "report": {
                        "generating": False,
                        "content": response_content,
                        "done": True,
                        "document_id": doc.id,
                        "document_version_id": doc.document_version_id,
                        "document_name": doc.name
                    },
                    "steps": all_steps
                }
            }
            await AppChatService.simple_add_message(
                db=db,
                id=get_uuid(),
                session_id=config['metadata']['thread_id'],
                user_id=config['metadata']['user_id'],
                message=message_data
            )
        return doc


async def reporter_node(state: State, config: RunnableConfig):
    """Reporter node that write a final report."""

    document_all_contract = state.get("document_all_contract")
    if not document_all_contract:
        return Command(goto="document_contract")

    logger.info(f"{config['metadata']['message_id']},Reporter write final report")

    document_all_contract = state.get("document_all_contract")
    contents = await get_prompt(
        "prompt.new",
        "重要提示：根据用户提供的大纲进行详细内容扩充：{{document_all_contract}}",
        document_all_contract=document_all_contract
    )
    invoke_messages: list[Any] = [SystemMessage(content=contents)]
    observations = state.get("observations", [])

    # Add a reminder about the new report format, citation style, and table usage
    document_requirements = state.get("document_requirements", "")
    logger.info(f'用户需求 风险提示：{document_requirements}')
    content = await get_prompt(
        "planner.risk",
        "重要提示：请严格按照提示中的格式撰写对应格式的文档，并规避和完善以下风险项：{{document_requirements}}",
        document_requirements=document_requirements
    )
    invoke_messages.append(SystemMessage(content=content, name="system"))

    for observation in observations:
        invoke_messages.append(
            SystemMessage(
                content=f"Below are some observations for the research task:\n\n{observation}",
                name="observation",
            )
        )

    logger.debug(f"{config['metadata']['message_id']},Current invoke messages: {invoke_messages}")
    llm = await get_llm_by_config(state.get("deep_search", False), state.get("network_query", True), "reporter")
    response = await llm.ainvoke(input=invoke_messages)
    logger.info(f"{config['metadata']['message_id']},reporter response: {response.content}")
    # if state.get("document_type", DEFAULT_CONTRACT_TYPE) == DEFAULT_CONTRACT_TYPE:
    #     doc = await save_report(state, config, state.get("current_plan"), response.content)
    #     return Command(goto="__end__", update={
    #         "final_report": response.content, "document_id": doc.id, "document_version_id": doc.document_version_id,
    #         "document_name": doc.name
    #     })
    # return Command(
    #     update={
    #         "reflection_message": invoke_messages + [HumanMessage(response.content)],
    #         "reflection_report": response.content
    #     },
    #     goto="reflection"
    # )
    # if state.get("document_type") is None or state.get("document_type") == ContractTypeEnum.not_contract.name:
    doc = await save_report(state, config, state.get("current_plan"), response.content)
    return {
        "final_report": response.content, "document_id": doc.id, "document_version_id": doc.document_version_id,
        "document_name": doc.name
    }
    # else:
    #     invoke_messages += [HumanMessage(response.content)]
    #     invoke_messages = invoke_messages[1:]
    #     content = await get_prompt("reflection.step.one", "这个内容太少了你看下有什么可以补充的")
    #     # 获取反思的大模型
    #     llm = await get_llm_by_config(state.get("deep_search", False), state.get("network_query", True), "reflection")
    #     invoke_messages.append(HumanMessage(content))
    #
    #     logger.debug(f"{config['metadata']['message_id']},反思节点执行反思消息: {invoke_messages}")
    #     response = await llm.ainvoke(input=invoke_messages)
    #     logger.info(f"{config['metadata']['message_id']},反思节点反思回复response:{response.content}")
    #     invoke_messages.append(AIMessage(content=response.content))
    #     step_two_content = await get_prompt(
    #         "reflection.step.two",
    #         '那按照这个补充下,给我markdown格式的原文,不带"```markdown"或"```"标记'
    #     )
    #     invoke_messages.append(HumanMessage(content=step_two_content))
    #     logger.debug(f"{config['metadata']['message_id']},反思节点执行重生成消息: {invoke_messages}")
    #     response = await llm.ainvoke(input=invoke_messages)
    #     logger.info(f"{config['metadata']['message_id']},反思节点重新生成response:{response.content}")
    #     doc = await save_report(state, config, state.get("current_plan"), response.content)
    #     return {
    #         "final_report": response.content, "document_id": doc.id, "document_version_id": doc.document_version_id,
    #         "document_name": doc.name
    #     }


async def reflection_node(state: State, config: RunnableConfig):
    logger.info(f"{config['metadata']['message_id']},自我审查节点")
    invoke_messages = state.get("reflection_message")
    # 删除第一条 system提示词
    invoke_messages = invoke_messages[1:]
    content = await get_prompt("reflection.step.one", "这个内容太少了你看下有什么可以补充的")
    # 获取反思的大模型
    llm = await get_llm_by_config(state.get("deep_search", False), state.get("network_query", True), "reflection")
    invoke_messages.append(HumanMessage(content))

    logger.debug(f"{config['metadata']['message_id']},反思节点执行反思消息: {invoke_messages}")
    response = await llm.ainvoke(input=invoke_messages)
    invoke_messages.append(AIMessage(content=response.content))
    step_two_content = await get_prompt(
        "reflection.step.two",
        '那按照这个补充下,给我markdown格式的原文,不带"```markdown"或"```"标记'
    )
    invoke_messages.append(HumanMessage(content=step_two_content))
    logger.debug(f"{config['metadata']['message_id']},反思节点执行重生成消息: {invoke_messages}")
    response = await llm.ainvoke(input=invoke_messages)
    doc = await save_report(state, config, state.get("current_plan"), response.content)
    return {
        "final_report": response.content, "document_id": doc.id, "document_version_id": doc.document_version_id,
        "document_name": doc.name
    }


async def research_team_node(
        state: State, config: RunnableConfig
) -> Command[Literal["planner", "researcher", "coder"]]:
    """Research team node that collaborates on tasks."""
    logger.info(f"{config['metadata']['message_id']},Research team is collaborating on tasks.")
    current_plan = state.get("current_plan")
    if not current_plan or not current_plan.steps:
        return Command(goto="planner")
    if all(step.execution_res for step in current_plan.steps):
        return Command(goto="planner")
    for step in current_plan.steps:
        if not step.execution_res:
            break
    if step.step_type and step.step_type == StepType.RESEARCH:
        return Command(goto="researcher")
    if step.step_type and step.step_type == StepType.PROCESSING:
        return Command(goto="coder")
    return Command(goto="planner")


async def _execute_agent_step(
        state: State, agent, agent_name: str, config: RunnableConfig,
) -> Command[Literal["research_team"]]:
    """Helper function to execute a step using the specified agent."""
    current_plan = state.get("current_plan")
    observations = state.get("observations", [])

    # Find the first unexecuted step
    current_step = None
    completed_steps = []
    for step in current_plan.steps:
        if not step.execution_res:
            current_step = step
            break
        else:
            completed_steps.append(step)

    if not current_step:
        logger.warning("No unexecuted step found")
        return Command(goto="research_team")

    logger.info(f"{config['metadata']['message_id']},Executing step: {current_step.title}, agent: {agent_name}")

    # Format completed steps information
    completed_steps_info = ""
    if completed_steps:
        completed_steps_info = "# Existing Research Findings\n\n"
        for i, step in enumerate(completed_steps):
            completed_steps_info += f"## Existing Finding {i + 1}: {step.title}\n\n"
            completed_steps_info += f"<finding>\n{step.execution_res}\n</finding>\n\n"

    # Prepare the input for the agent with completed steps info
    agent_input = {
        "messages": [
            HumanMessage(
                content=f"{completed_steps_info}# Current Task\n\n## Title\n\n{current_step.title}\n\n## Description\n\n{current_step.description}\n\n## 中文回复\n\n"
            )
        ]
    }

    # Add citation reminder for researcher agent
    if agent_name == "researcher":
        if state.get("resources"):
            resources_info = "**The user mentioned the following resource files:**\n\n"
            for resource in state.get("resources"):
                resources_info += f"- {resource.title} ({resource.description})\n"

            agent_input["messages"].append(
                HumanMessage(
                    content=resources_info
                            + "\n\n"
                            + "You MUST use the **local_search_tool** to retrieve the information from the resource files.",
                )
            )

        agent_input["messages"].append(
            HumanMessage(
                content="IMPORTANT: DO NOT include inline citations in the text. Instead, track all sources and include a References section at the end using link reference format. Include an empty line between each citation for better readability. Use this format for each reference:\n- [Source Title](URL)\n\n- [Another Source](URL)",
                name="system",
            )
        )

    # Invoke the agent
    default_recursion_limit = 25
    try:
        env_value_str = os.getenv("AGENT_RECURSION_LIMIT", str(default_recursion_limit))
        parsed_limit = int(env_value_str)

        if parsed_limit > 0:
            recursion_limit = parsed_limit
            logger.info(f"{config['metadata']['message_id']},Recursion limit set to: {recursion_limit}")
        else:
            logger.warning(
                f"{config['metadata']['message_id']},AGENT_RECURSION_LIMIT value '{env_value_str}' (parsed as {parsed_limit}) is not positive. "
                f"Using default value {default_recursion_limit}."
            )
            recursion_limit = default_recursion_limit
    except ValueError:
        raw_env_value = os.getenv("AGENT_RECURSION_LIMIT")
        logger.warning(
            f"{config['metadata']['message_id']},Invalid AGENT_RECURSION_LIMIT value: '{raw_env_value}'. "
            f"Using default value {default_recursion_limit}."
        )
        recursion_limit = default_recursion_limit

    logger.info(f"{config['metadata']['message_id']},Agent input: {agent_input}")
    if state.get("deep_search", False):
        result = await agent.ainvoke(
            input=agent_input, config={"recursion_limit": recursion_limit}
        )
    else:
        try:
            result = await agent.ainvoke(
                input=agent_input, config={"recursion_limit": recursion_limit}
            )
        except (ReadTimeout, ConnectTimeout, ConnectionError) as e:
            return Command(
                goto="__end__",
                update={
                    "messages": [
                        AIMessage(
                            content="未找到相关背景，已改用推理模式解答",
                            name="service_fallback"
                        )
                    ],
                    "service_error": "service_fallback"
                }
            )

    # Process the result
    response_content = result["messages"][-1].content
    logger.debug(f"{config['metadata']['message_id']},{agent_name.capitalize()} full response: {response_content}")

    # Update the step with the execution result
    current_step.execution_res = response_content
    logger.info(f"{config['metadata']['message_id']},Step '{current_step.title}' execution completed by {agent_name}")

    return Command(
        update={
            "messages": [
                HumanMessage(
                    content=response_content,
                    name=agent_name,
                )
            ],
            "observations": observations + [response_content],
        },
        goto="research_team",
    )


async def _setup_and_execute_agent_step(
        state: State,
        config: RunnableConfig,
        agent_type: str,
        default_tools: list,
) -> Command[Literal["research_team"]]:
    """Helper function to set up an agent with appropriate tools and execute a step.

    This function handles the common logic for both researcher_node and coder_node:
    1. Configures MCP servers and tools based on agent type
    2. Creates an agent with the appropriate tools or uses the default agent
    3. Executes the agent on the current step

    Args:
        state: The current state
        config: The runnable config
        agent_type: The type of agent ("researcher" or "coder")
        default_tools: The default tools to add to the agent

    Returns:
        Command to update state and go to research_team
    """
    configurable = Configuration.from_runnable_config(config)
    mcp_servers = {}
    enabled_tools = {}

    mcp_redis_config = await get_redis_config("mcp:settings")
    mcp_settings = json.loads(mcp_redis_config) if mcp_redis_config else None
    # Extract MCP server configuration for this agent type

    # Extract MCP server configuration for this agent type
    user_id = config['metadata']['user_id']  # 获取当前的用户id,作为后续扩展逻辑,获取当前用户下的所有的知识库,系统默认的知识库
    if mcp_settings:
        for server_name, server_config in mcp_settings["servers"].items():
            if (
                    server_config["enabled_tools"]
                    and agent_type in server_config["add_to_agents"]
            ):
                mcp_servers[server_name] = {
                    k: v
                    for k, v in server_config.items()
                    if k in ("transport", "command", "args", "url", "env")
                }
                for tool_name in server_config["enabled_tools"]:
                    enabled_tools[tool_name] = server_name
    llm = await get_llm_by_config(state.get("deep_search", False), state.get("network_query", False), "agent_")

    async with AsyncSessionLocal() as db:
        try:
            database_id_list = await UserDao.get_database_ids(db, user_id)
            database_ids = [database_id.knowledge_base_id for database_id in database_id_list]
        except:
            database_ids = []

    # Create and execute agent with MCP tools if available
    if mcp_servers:
        try:
            client = MultiServerMCPClient(mcp_servers)
            logger.info("MCP client initialized")

            # 根据新API要求，先获取工具列表
            tools = await client.get_tools()
            loaded_tools = default_tools[:]

            for tool in tools:
                if tool.name in enabled_tools:
                    tool.description = (
                        f"Powered by '{enabled_tools[tool.name]}'.\n{tool.description}"
                    )
                    loaded_tools.append(tool)

            logger.info(f"Loaded tools: {loaded_tools}")
            agent = await create_agent(llm,
                                       agent_type,
                                       agent_type,
                                       loaded_tools,
                                       agent_type,
                                       database_ids)
            return await _execute_agent_step(state, agent, agent_type, config)

        except Exception as e:
            logger.error(f"MCP Connection Failed: {str(e)}")
            # Fallback to default tools
            agent = await create_agent(llm,
                                       agent_type,
                                       agent_type,
                                       default_tools,
                                       agent_type,
                                       database_ids)
            return await _execute_agent_step(state, agent, agent_type, config)
    else:
        # Use default tools if no MCP servers are configured
        agent = await create_agent(llm,
                                   agent_type,
                                   agent_type,
                                   default_tools,
                                   agent_type,
                                   database_ids
                                   )
        return await _execute_agent_step(state, agent, agent_type, config)


async def researcher_node(
        state: State, config: RunnableConfig
) -> Command[Literal["research_team"]]:
    """Researcher node that do research"""
    logger.info(f"{config['metadata']['message_id']},Researcher node is researching.")
    configurable = Configuration.from_runnable_config(config)
    tools = [get_web_search_tool(configurable.max_search_results), crawl_tool]
    retriever_tool = get_retriever_tool(state.get("resources", []))
    if retriever_tool:
        tools.insert(0, retriever_tool)
    logger.info(f"{config['metadata']['message_id']},Researcher tools: {tools}")
    return await _setup_and_execute_agent_step(
        state,
        config,
        "researcher",
        tools,
    )


async def coder_node(
        state: State, config: RunnableConfig
) -> Command[Literal["research_team"]]:
    """Coder node that do code analysis."""
    logger.info(f"{config['metadata']['message_id']},Coder node is coding.")
    return await _setup_and_execute_agent_step(
        state,
        config,
        "coder",
        [python_repl_tool],
    )
