# === FILE: financial_agent\nodes\review.py ===
import json
from typing import Dict, Any, List
from langchain_core.messages import SystemMessage, HumanMessage, AIMessage
from langchain_core.runnables import RunnableConfig

from module_muti_agent.utils.dialog_utils import (
    format_history_for_prompt,
    build_history_messages_all,
)

from module_muti_agent.agents.financial_agent.prompts import REVIEW_PROMPT
from module_muti_agent.agents.state import AgentState 
from module_muti_agent.llms.llm import llm_deepseek_0324
from module_muti_agent.agents.financial_agent.nodes.shared import calc_amount


def _get_slots_from_state(state: AgentState) -> Dict[str, Any]:
    financial = getattr(state, "financial", {}) or {}
    if isinstance(financial, dict):
        return dict(financial.get("slots") or {})
    if hasattr(financial, "slots"):
        return dict(getattr(financial, "slots", {}) or {})
    return {}


def _get_product_name(item: Dict[str, Any]) -> str:
    """
    统一从产品字典里抽取“产品名称”，兼容多种字段名。
    你可以根据实际数据结构再补充，比如 'product' / 'product_name_zh' 等。
    """
    return (
        item.get("product_name")
        or item.get("name")
        or item.get("product")
        or ""
    )


def _filter_candidates_by_names(
    candidate_products: List[Any],
    candidate_products_info: List[Dict[str, Any]],
    filtered_names: List[str],
) -> tuple[list[Any], list[Dict[str, Any]], str, str]:
    """
    根据 LLM 返回的 filtered_products（产品名称列表）动态收缩候选列表。
    返回：
    - new_candidate_products
    - new_candidate_products_info
    - new_candidate_products_info_for_llm (str)
    - new_candidate_products_names (str)
    """
    if not filtered_names:
        # 没有提供过滤列表，就保持原状
        names_str = "、".join(
            [_get_product_name(p) for p in candidate_products_info if _get_product_name(p)]
        )
        info_for_llm = json.dumps(candidate_products_info, ensure_ascii=False)
        return candidate_products, candidate_products_info, info_for_llm, names_str

    name_set = set(filtered_names)

    # 1) 过滤详细信息列表
    new_candidate_products_info: List[Dict[str, Any]] = []
    for p in candidate_products_info:
        n = _get_product_name(p)
        if n and n in name_set:
            new_candidate_products_info.append(p)

    # 如果过滤后啥也没剩，就兜底：不动原列表，避免把自己玩死
    if not new_candidate_products_info:
        names_str = "、".join(
            [_get_product_name(p) for p in candidate_products_info if _get_product_name(p)]
        )
        info_for_llm = json.dumps(candidate_products_info, ensure_ascii=False)
        return candidate_products, candidate_products_info, info_for_llm, names_str

    # 2) 过滤 candidate_products（如果里面也是 dict，就按同样逻辑过滤）
    if candidate_products and isinstance(candidate_products[0], dict):
        new_candidate_products: List[Any] = []
        for p in candidate_products:
            n = _get_product_name(p)
            if n and n in name_set:
                new_candidate_products.append(p)
        # 如果过滤后为空，就仅收缩 info，不强行收缩 products
        if not new_candidate_products:
            new_candidate_products = candidate_products
    else:
        # 如果 candidate_products 只是个名字列表或者别的结构，就先不强制动它
        new_candidate_products = candidate_products

    # 3) 重建给 LLM 用的 info_for_llm & names_str
    new_names_str = "、".join(
        [_get_product_name(p) for p in new_candidate_products_info if _get_product_name(p)]
    )
    new_info_for_llm = json.dumps(new_candidate_products_info, ensure_ascii=False)

    return new_candidate_products, new_candidate_products_info, new_info_for_llm, new_names_str


async def review_node(state: AgentState, config: RunnableConfig) -> Dict:
    """
    产品 review 节点：
    - 调用 LLM 基于企业画像 + 额度 + 候选产品做“问 or 推”的决策；
    - 如果 LLM 决定继续追问（decision="ask"），也会返回一个问题给用户；
    - 同时根据 filtered_products 动态收缩 financial 中的候选产品列表，
      方便下一轮只在更小的集合里继续评估。
    """
    slots: Dict[str, Any] = _get_slots_from_state(state)

    financial = getattr(state, "financial", {}) or {}
    candidate_products = financial.get("candidate_products", []) or []
    candidate_products_info = financial.get("candidate_products_info", []) or []
    candidate_products_info_for_llm = financial.get("candidate_products_info_for_llm", "") or ""
    candidate_products_names = financial.get("candidate_products_names", "") or ""

    current_count = int(financial.get("review_count", 0) or 0)

    amount_result = financial.get("amount_result")
    data = financial.get("amount_input")
    res = amount_result

    # 如果还没测算额度，这里顺手测一下
    if not amount_result:
        data, res = await calc_amount(state)

    # 构造 prompt
    prompt = REVIEW_PROMPT.format(
        company_info=state.company_info_summary or "暂无",
        related_info=json.dumps(slots, ensure_ascii=False),
        amount_result=res or "未测算",
        candidate_products_info=candidate_products_info_for_llm or json.dumps(candidate_products_info, ensure_ascii=False),
        candidate_count=len(candidate_products_info),
        current_count=current_count,
        names_str=candidate_products_names or "、".join(
            [_get_product_name(p) for p in candidate_products_info if _get_product_name(p)]
        ),
    )
    
    messages = build_history_messages_all(state, prompt)
    ai = await llm_deepseek_0324.ainvoke(messages)

    # 解析 LLM 输出
    try:
        res_data = json.loads(ai.content.strip())
    except Exception as e:
        print("[review_node] JSON 解析失败，原始内容：", ai.content)
        # 兜底：如果 JSON 解析挂了，强制结束，不再追问
        res_data = {
            "decision": "recommend",
            "content": "为您匹配到以下方案。",
            "filtered_products": []
        }

    print(res_data)

    decision = res_data.get("decision", "ask")
    text_reply = res_data.get("content", "")
    filtered_names = res_data.get("filtered_products") or []
    if not isinstance(filtered_names, list):
        filtered_names = []

    # 先基于 filtered_products 收缩候选列表
    (
        new_candidate_products,
        new_candidate_products_info,
        new_candidate_products_info_for_llm,
        new_candidate_products_names,
    ) = _filter_candidates_by_names(
        candidate_products=candidate_products,
        candidate_products_info=candidate_products_info,
        filtered_names=filtered_names,
    )

    # 更新 Financial State
    new_financial = dict(financial)
    new_financial["amount_input"] = data
    new_financial["amount_result"] = res
    new_financial["candidate_products"] = new_candidate_products
    new_financial["candidate_products_info"] = new_candidate_products_info
    new_financial["candidate_products_info_for_llm"] = new_candidate_products_info_for_llm
    new_financial["candidate_products_names"] = new_candidate_products_names

    # 根据决策分支处理
    if decision == "recommend":
        # 标记已锁定产品，让 coordinator 路由到 recommend 节点
        new_financial["product_matched"] = True
        return {
            "financial": new_financial,   # 一定要带上
        }
    else:
        # 继续追问一轮
        new_financial["review_count"] = current_count + 1
        return {
            "messages": [ai],
            "next_question": text_reply,  # 将 LLM 的问题发给用户
            "financial": new_financial,
        }
