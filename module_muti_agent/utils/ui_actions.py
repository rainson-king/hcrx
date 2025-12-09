
from __future__ import annotations

from typing import Any, Dict, Optional
from module_muti_agent.agents.state import AgentState
from langchain_core.messages import HumanMessage, BaseMessage

from module_muti_agent.api.sse.agent_stream_types import (
    AgentFinancingInterruptType,
    AgentCardType,
    AgentInterruptContent,
)
from module_muti_agent.agents.state import AgentState


def make_interrupt(
    interrupt_type: str,
    title: Optional[str] = None,
    display: Optional[str] = None,
    payload: Any = None,
) -> AgentInterruptContent:
    """
    统一构造 AgentInterruptContent：
    {
      "type": "SELECT_COMPANY" | "SHOW_CARD" | ...,
      "isAwait": bool,
      "payload": {...}
    }

    interrupt_type 是内部用的“语义类型”：
      - "select_company"
      - "show_product_card"
      - "book_consultant"
      - "final_options"
      等
    """
    # 默认
    interrupt_enum_type = AgentFinancingInterruptType.SHOW_CARD.value
    is_await = False
    interrupt_payload: Dict[str, Any] = {}

    # ====== 映射规则 ======

    if interrupt_type == "select_company":
        # 选择企业：需要等待用户点选
        interrupt_enum_type = AgentFinancingInterruptType.SELECT_COMPANY.value
        is_await = True
        interrupt_payload = {
            "message": title or "我们为您找到以下可能匹配的企业，请在列表中点选对应的一家：",
            "companies": payload or [],
        }

    elif interrupt_type == "show_product_card":
        # 展示融资产品卡片（额度 + 产品列表），不强制等待
        interrupt_enum_type = AgentFinancingInterruptType.SHOW_CARD.value
        is_await = False

        min_amount = 0
        max_amount = 0
        products = payload

        if isinstance(payload, dict):
            min_amount = payload.get("min_amount", 0) or 0
            max_amount = payload.get("max_amount", 0) or 0
            products = payload.get("products") or []

        interrupt_payload = {
            "type": AgentCardType.FINANCING_CARD.value,
            "content": {
                "text": title or "为您推荐的融资产品",
                "financing": {
                    "min": min_amount,
                    "max": max_amount,
                },
                "products": products,
            },
        }

    elif interrupt_type == "book_consultant":
        # 人工顾问列表
        interrupt_enum_type = AgentFinancingInterruptType.SHOW_CARD.value
        is_await = True
        interrupt_payload = {
            "type": AgentCardType.HUMAN_SERVICE_LIST_CARD.value,
            "content": {
                "text": title or "可预约的人工顾问",
            },
        }

    elif interrupt_type == "final_options":
        # 最终操作按钮（用 SHORTCUT_CARD 承载）
        interrupt_enum_type = AgentFinancingInterruptType.SHOW_CARD.value
        is_await = True
        interrupt_payload = {
            "type": AgentCardType.SHORTCUT_CARD.value,
            "payload": {
                "type": "1",  # 具体含义由前端定义
                "content": title or "请选择下一步操作",
                "options": payload or [],
            },
        }

    else:
        # 未知类型兜底成一个简单提示卡片
        interrupt_enum_type = AgentFinancingInterruptType.SHOW_CARD.value
        is_await = False
        interrupt_payload = {
            "type": AgentCardType.SHORTCUT_CARD.value,
            "payload": {
                "type": "1",
                "content": title or "操作提示",
            },
        }

    return {
        "type": interrupt_enum_type,
        "isAwait": is_await,
        "payload": interrupt_payload,
    }


def apply_interrupt_feedback(state: AgentState) -> AgentState:
    """
    接收前端回传的 agent_interrupt_feedback，对状态做必要更新。

    目前你还在用“临时代替前端反馈”的逻辑（根据 last_ai_content 写死公司），
    所以这里先做一个“直通”的实现，后面你可以按自己的交互规则填充：
      - SELECT_COMPANY 选择结果 → 回写 company_name / company_confirmed
      - IS_AUTO_CONTINUE / REPLACE_COMPANY 等 → 回写相应字段
    """
    # TODO: 根据 state.agent_interrupt_feedback 的结构，更新 state.xxx
    # 这里先保持不动，避免破坏现有临时逻辑。
    return state


def get_last_human_with_feedback(messages: list[BaseMessage]):
    for msg in reversed(messages):
        if isinstance(msg, HumanMessage):
            fb = (msg.additional_kwargs or {}).get("ui_action_feedback")
            if fb:
                return msg, fb
    return None, None



def apply_ui_action_feedback(state: AgentState) -> AgentState:

    # TODO
    # 改成全局修改而不是仅在融资里面用

    fb = state.ui_action_feedback
    if not fb:
        return state

    # 建议不要在原 state 上改，拷一份更安全
    new_state = state.model_copy(deep=True)

    financial = getattr(new_state, "financial", {}) or {}
    slots = dict(financial.get("slots") or {})

    # 兼容一下前端可能传的字段名
    fb_type = fb.get("type") or fb.get("action_type")

    if fb_type == "select_company":
        selected = fb.get("selected_company")

        if selected:
            # 用户选中了某个公司

            state.company_name = selected
            state.company_confirmed = True
            # TODO把下面的去掉
            slots["companyName"] = selected
            slots["companyConfirmed"] = True    # ⭐ 关键：避免反复触发 confirm_company

            # 选完公司后可以直接标记需要富集
            new_state.needCompanyEnrich = True

            # 补一条“用户自己说出公司名”的对话，方便后续 LLM 理解上下文
            norm_text = f"我的公司名称是：{selected}"
            if not any(
                isinstance(m, HumanMessage) and m.content == norm_text
                for m in new_state.messages
            ):
                new_state.messages.append(HumanMessage(content=norm_text))

        else:
            # 用户点了“都不是”
            slots.pop("companyName", None)
            slots["companyConfirmed"] = False

    # 写回 financial.slots
    financial["slots"] = slots
    new_state.financial = financial

    # ✅ 用完统一清理，后续节点就别再管 ui_action
    new_state.ui_action = None
    new_state.ui_action_feedback = None

    return new_state
