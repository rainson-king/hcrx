# module_agent/agent_graphs/financial_agent/utils.py
from typing import Dict, Any, Tuple, List, Optional

from langchain_core.messages import HumanMessage, AIMessage, SystemMessage, BaseMessage
from module_muti_agent.agents.state import AgentState

def format_history_for_prompt(
    state: AgentState,
    max_turns: int = 8,
) -> str:
    """
    �?AgentState.messages 转成简单对话文本，方便塞进 LLM prompt�?

    - 保留最前面�?SystemMessage（如果有�?
    - 只截取最�?max_turns �?用户/助手（近似：2 * max_turns 条）
    """
    messages: List[BaseMessage] = state.messages or []

    # 1. 收集前缀系统提示（假设都在最前面�?
    system_parts: List[str] = []
    for m in messages:
        if isinstance(m, SystemMessage):
            system_parts.append(f"系统：{m.content}")
        else:
            break

    # 2. 筛选对话消息（用户/助手�?
    dialog = [m for m in messages if isinstance(m, (HumanMessage, AIMessage))]

    if max_turns and max_turns > 0:
        dialog = dialog[-max_turns * 2 :]

    dialog_parts: List[str] = []
    for m in dialog:
        if isinstance(m, HumanMessage):
            dialog_parts.append(f"用户：{m.content}")
        elif isinstance(m, AIMessage):
            dialog_parts.append(f"助手：{m.content}")

    parts: List[str] = []
    if system_parts:
        parts.extend(system_parts)
    parts.extend(dialog_parts)
    return "\n".join(parts)


def get_last_ai_content(state: AgentState) -> str:
    """获取最近一条助手回复内容，没有则返回空字符串�?"""
    for m in reversed(state.messages):
        if isinstance(m, AIMessage):
            return m.content
    return ""

def get_last_user_content(state: AgentState) -> str:
    """
    从 state.messages 中找到最后一条 HumanMessage 的文本内容。
    如果没有用户消息，则返回空字符串。
    """
    messages = getattr(state, "messages", []) or []
    for msg in reversed(messages):
        if isinstance(msg, HumanMessage):
            # content 可能是 str 或 list[dict]，这里只做最简单兜底
            return msg.content if isinstance(msg.content, str) else str(msg.content)
    return ""

def append_ai(state: AgentState, content: str) -> None:
    """往 state 里追加一条助手消息（�?node 内部用，最终依�?return 合并）�?"""
    state.messages.append(AIMessage(content=content))


def append_human(state: AgentState, content: str) -> None:
    """往 state 里追加一条用户消息（一般在入口/测试脚本中用）�?"""
    state.messages.append(HumanMessage(content=content))


def build_history_messages_all(state: AgentState, system_prompt: str) -> List[BaseMessage]:
    base = [SystemMessage(content=system_prompt)] if system_prompt else []
    return base + (state.messages or [])


from typing import Dict, Any, Tuple

def merge_extracted_slots(
    old_slots: Dict[str, Any],
    new_slots: Dict[str, Any],
) -> Tuple[Dict[str, Any], Dict[str, Dict[str, Any]]]:
    """
    - 以 old_slots 为基准（已有信息优先，尤其是已确认结果）
    - new_slots 只在以下情况写入：
        1) 原来没有这个 key；
        2) 原值为空/None；
        3) 原值存在但不同，则记为 conflict，不直接覆盖（留给后续处理）
    """
    merged: Dict[str, Any] = dict(old_slots)  # 先拷贝原来的，防止丢字段
    conflicts: Dict[str, Dict[str, Any]] = {}

    for k, v in (new_slots or {}).items():
        # 跳过没用的新值
        if v is None or v == "":
            continue

        # 原来没这个字段：可以填
        if k not in merged or merged[k] in (None, ""):
            merged[k] = v
            continue

        # 原来有值且不同：记录冲突，不强行覆盖
        if merged[k] != v:
            conflicts[k] = {
                "old": merged[k],
                "new": v,
            }
            # 如果你希望某些字段可以被覆盖，可以在这里加白名单逻辑

    return merged, conflicts




