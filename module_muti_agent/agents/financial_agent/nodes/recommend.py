# === FILE: module_muti_agent/agents/financial_agent/nodes/recommend.py ===
from typing import Dict, Any, List
from langchain_core.messages import AIMessage
from langchain_core.runnables import RunnableConfig

from module_muti_agent.agents.state import AgentState
from module_muti_agent.utils.ui_actions import make_interrupt


def _get_product_name(item: Dict[str, Any]) -> str:
    """
    从产品字典里抽取“产品名称”，兼容多种字段名。
    如果都没有，就返回一个兜底名称。
    """
    return (
        item.get("product_name")
        or item.get("name")
        or item.get("product")
        or "未命名产品"
    )


async def recommend_node(state: AgentState, config: RunnableConfig) -> Dict:
    """
    推荐总结节点：
    1. 获取 review 阶段最终锁定的产品列表
    2. 生成总结性话术（带额度区间、产品亮点）
    3. 下发 interrupt（产品卡片）
    4. 标记 report 已生成
    """
    financial = getattr(state, "financial", {}) or {}

    # 1. 额度区间（用最小值 + 最大值）
    amount_res = financial.get("amount_result") or ()
    min_amount = max_amount = None
    if isinstance(amount_res, (list, tuple)) and len(amount_res) >= 2:
        min_amount, max_amount = amount_res[0], amount_res[1]

    if min_amount is not None and max_amount is not None:
        amount_range_text = f"{min_amount} ~ {max_amount} 万元"
    else:
        amount_range_text = "---"

    # 2. 获取候选产品列表（review 已经收缩过）
    all_candidates: List[Dict[str, Any]] = financial.get("candidate_products_info", []) or []
    final_products: List[Dict[str, Any]] = all_candidates[:2] if all_candidates else []

    # 3. 产品名称
    filtered_names: List[str] = financial.get("filtered_product_names") or []
    if filtered_names:
        product_names = "、".join(filtered_names)
    else:
        product_names = "、".join([_get_product_name(p) for p in final_products])

    # 4. 构造话术 + interrupt
    if not final_products:
        # 兜底：没有匹配到产品
        text = (
            "经过综合评估，目前线上标准化产品暂时无法完全匹配您的需求。\n"
            "建议您直接预约人工顾问，我们再结合您企业的具体情况做一版定制方案。"
        )
        interrupt = make_interrupt(
            interrupt_type="book_consultant",
            title="预约顾问",
            payload={},
        )
    else:
        text = (
            "【为您定制的融资方案】\n\n"
            f"结合您企业目前的规模和经营情况，参考额度区间大致在 **{amount_range_text}**。\n"
            f"在现有的产品池里，为您优先筛选出 {len(final_products)} 款更匹配的方案：**{product_names}**。\n\n"
            "您可以点击下方卡片查看每个产品的额度上限、利率区间和准入要点，"
            "也可以先选其中一款试算或直接发起申请。"
        )

        payload_for_ui = {
            "products": final_products,
            "min_amount": min_amount or 0,
            "max_amount": max_amount or 0,
        }
        interrupt = make_interrupt(
            interrupt_type="show_product_card",
            title="推荐方案",
            display="icons",
            payload=payload_for_ui,
        )

        print(final_products)

    # 5. 更新状态
    new_financial = dict(financial)
    new_financial["report_generated"] = True

    return {
        "messages": [AIMessage(content=text)],
        "next_question": text,
        "financial": new_financial,
        "agent_interrupt": interrupt,
    }
