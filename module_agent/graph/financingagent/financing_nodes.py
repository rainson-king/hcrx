import json
import logging
import os
from typing import Dict, Any

from langchain_core.messages import AIMessage, HumanMessage, ToolMessage, SystemMessage, RemoveMessage
from langchain_core.runnables import RunnableConfig
from langchain_deepseek import ChatDeepSeek
from module_agent.graph.financingagent.financing_tools import AgentFinancingTool, toolsAll
from module_agent.graph.financingagent.financing_type import StateFinancingAgent, FinancingModelType

tools = toolsAll


def getllm():
    return ChatDeepSeek(
        model=os.getenv("LLM_MODEL"),
        api_key=os.getenv("LLM_API_KEY"),
        api_base=os.getenv("LLM_API_BASE"),
    )


# nodeCallModel
async def node_call_model(
        state: StateFinancingAgent,
        config: RunnableConfig
) -> Dict[str, Any]:
    logging.info(f"调用节点【node_call_model】")
    """调用模型节点"""
    messages = state["messages"]

    # 处理工具调用消息
    last_message = messages[-1]
    second_last_message = messages[-2] if len(messages) > 1 else None

    # 构建工具元数据
    tool_metadata = {}
    for tool in tools:
        tool_metadata[tool.name] = {
            "name": tool.name,
            "key": tool.metadata.get("name", tool.name) if tool.metadata else tool.description,
            'description': tool.description,
            'args': tool.args,
        }

    # 构建系统提示
    system_prompt = build_system_prompt(state, config, tool_metadata)

    # 处理工具调用消息
    patched_tools_messages = []
    if (len(messages) > 2 and
            isinstance(second_last_message, AIMessage) and
            second_last_message.tool_calls and
            isinstance(last_message, HumanMessage)):

        for tool_call in second_last_message.tool_calls:
            patched_tools_messages.append(
                ToolMessage(
                    content="已成功",
                    tool_call_id=tool_call["id"],
                    name=tool_call["name"]
                )
            )

    # 准备发送的消息
    to_send_messages = [
        SystemMessage(content=system_prompt),
        *messages[:-2],
        *patched_tools_messages,
        last_message
    ]

    # 调用模型
    max_retries = 3
    retry_count = 0
    response = None

    while retry_count < max_retries:
        try:
            response = await getllm().bind_tools(tools).ainvoke(
                to_send_messages,
                config=config
            )

            # 检查响应是否有效
            if response.content or (hasattr(response, 'tool_calls') and response.tool_calls):
                break

            retry_count += 1
        except Exception as e:
            logging.error(f"模型调用出错 (重试 {retry_count + 1}/{max_retries}): {e}")
            retry_count += 1
            if retry_count >= max_retries:
                raise

    if not response:
        raise RuntimeError("模型调用失败")

    return {
        "messages": [response] if not patched_tools_messages else [
            RemoveMessage(id=last_message.id),
            *patched_tools_messages,
            HumanMessage(content=last_message.content),
            response
        ],
        "interruptIndex": -1,
        "interruptData": None
    }


# nodeSelectCallModel
async def node_select_call_model(
        state: StateFinancingAgent,
        config: RunnableConfig
) -> Dict[str, Any]:
    """选择调用模型节点"""
    logging.info(f"调用节点【node_select_call_model】")
    last_message = state["messages"][-1]
    if not isinstance(last_message, HumanMessage):
        return {
            "modelType": state.get("modelType", FinancingModelType.NORMAL),
            "webSearch": state.get("webSearch", False)
        }

    try:
        response = await getllm().with_structured_output(
            {
                "name": "web_search_decision",
                "description": "判断是否需要联网搜索",
                "parameters": {
                    "properties": {
                        "webSearch": {
                            "type": "boolean",
                            "description": "是否需要联网"
                        }
                    },
                    "required": ["webSearch"],
                    "type": "object"
                }
            }
        ).ainvoke([
            SystemMessage(content="请判断是否需要联网搜索来回答用户的问题"),
            HumanMessage(content=last_message.content)
        ], config=config)

        return {
            "modelType": FinancingModelType.NORMAL,
            "webSearch": response.get("webSearch", True)
        }
    except Exception as e:
        print(f"选择模型类型出错: {e}")
        return {
            "modelType": FinancingModelType.NORMAL,
            "webSearch": False,
        }


async def node_interrupt(state: StateFinancingAgent) -> Dict[str, Any]:
    """中断节点"""
    logging.info(f"调用节点【node_interrupt】")
    if state.get("interruptIndex") != -1:
        interrupt_data = state.get("interruptData", {"type": "filter"})
    raise ValueError(f"需要人工处理: {interrupt_data}")


def should_continue(state: StateFinancingAgent) -> str:
    """判断是否继续执行工具调用"""
    logging.info(f"调用节点【should_continue】")

    last_message = state["messages"][-1]
    if isinstance(last_message, AIMessage) and last_message.tool_calls:
        return "tools"
    return "end"


# nodeTools
async def node_tools(
        state: StateFinancingAgent,
        config: RunnableConfig
) -> Dict[str, Any]:
    """工具调用节点"""
    logging.info(f"调用节点【node_tools】")
    last_message = state["messages"][-1]
    if not isinstance(last_message, AIMessage) or not last_message.tool_calls:
        return {"messages": []}

    tool_calls = last_message.tool_calls
    # 工具调佣返回结果
    tool_messages = []
    tool_calls_index = state.get("interruptIndex", 0)

    for tool_call in tool_calls[tool_calls_index:]:
        try:
            tool = next(t for t in tools if t.name == tool_call["name"])
            # 对于独立函数，直接传入参数
            tool_callw = {"args": {"arg1": "value1", "arg2": "value2"}}
            # result = await tool.ainvoke(tool_callw, config)
            result = await tool.ainvoke(tool_call["args"], config)

            tool_messages.append(
                ToolMessage(
                    content=json.dumps(result),
                    tool_call_id=tool_call["id"],
                    name=tool_call["name"]
                )
            )
        except Exception as e:
            logging.error(f"[node_tools] 工具调用出错: {e}")
            tool_messages.append(
                ToolMessage(
                    content=str(e),
                    tool_call_id=tool_call["id"],
                    name=tool_call["name"]
                )
            )

    return {
        "messages": tool_messages,
        "interruptIndex": -1,
        "interruptData": None
    }


def build_system_prompt(
        state: StateFinancingAgent,
        config: RunnableConfig,
        tool_metadata: Dict[str, Dict[str, Any]]
) -> str:
    """构建系统提示"""
    logging.info(f"调用节点【build_system_prompt】")
    base_prompt = "你是一个专业的融资顾问助手。"

    # 添加工具信息
    tools_info = "\n\n可用工具：\n"
    for tool_name, tool_info in tool_metadata.items():
        tools_info += f"- {tool_name}: {tool_info.get('description', '无描述')}\n"
    base_prompt += tools_info

    # 根据模型类型添加特定提示
    if state.get("modelType") == FinancingModelType.DEEP_THINK:
        base_prompt += "\n请进行深度思考，仔细分析每个问题。"

    # 如果需要网络搜索
    if state.get("webSearch", False):
        base_prompt += "\n你可以使用网络搜索来获取最新信息。"

    # 添加配置信息
    if config and config.get("configurable"):
        configurable = config["configurable"]
        if "companyName" in configurable:
            base_prompt += f"\n当前公司：{configurable['companyName']}"
        if "reportId" in configurable:
            base_prompt += f"\n当前报告ID：{configurable['reportId']}"

    return base_prompt
