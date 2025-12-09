import json

from typing import Dict, Any, List, Union
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage, BaseMessage
from langchain_core.language_models.chat_models import BaseChatModel

from module_muti_agent.agents.financial_agent.prompts import SLOT_EXTRACTION_PROMPT

async def extract_slots(
    llm: BaseChatModel,
    messages: List[Union[BaseMessage, Dict[str, Any], str]],
) -> Dict[str, Any]:
    """
    使用大模型从多轮对话中抽取融资相关槽位。

    参数:
        llm: 已经配置好的 LangChain ChatModel (如 ChatOpenAI / ChatDeepSeek)。
        messages: 对话历史，支持 BaseMessage / dict / str 混合。

    返回:
        形如:
        {
            "companyName": "...",
            "moneyNeed": "...",
            ...
            "userCooperation": true/false,
            "urgency_state": true/false
        }
        - 不包含空字符串字段
        - 布尔字段一定存在
    """

    prompt = SLOT_EXTRACTION_PROMPT.format(dialogue=messages)

    # 整个说明 + 对话作为一个 system message，减少 role 搞混
    resp = await llm.ainvoke([SystemMessage(content=prompt)])

    content = (resp.content or "").strip()

    # 解析 JSON，顺手做一点容错
    try:
        data = json.loads(content)
    except json.JSONDecodeError:
        # 简单兜底：截取第一个大括号块再尝试解析
        start = content.find("{")
        end = content.rfind("}")
        if start != -1 and end != -1 and end > start:
            try:
                data = json.loads(content[start : end + 1])
            except json.JSONDecodeError:
                data = {}
        else:
            data = {}

    if not isinstance(data, dict):
        data = {}

    # 清理空字符串字段（保险起见，即使模型没严格听话）
    drop_keys = [k for k, v in data.items() if isinstance(v, str) and v.strip() == ""]
    for k in drop_keys:
        data.pop(k, None)

    # 布尔字段兜底：不存在时设为 False
    data["userCooperation"] = bool(data.get("userCooperation", False))
    data["urgency_state"] = bool(data.get("urgency_state", False))

    return data
