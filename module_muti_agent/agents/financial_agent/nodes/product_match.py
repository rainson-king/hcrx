# === FILE: module_muti_agent/agents/financial_agent/nodes/product_match.py ===
# (需新建此文件)
from typing import Dict, Any
from langchain_core.messages import AIMessage
from langchain_core.runnables import RunnableConfig

from module_muti_agent.agents.state import AgentState
from module_muti_agent.product_info.product_rule_info import product_info_required
from module_muti_agent.utils.company_product_ranker import rank_products_by_relevance

async def product_match_node(state: AgentState, config: RunnableConfig) -> Dict:
    """
    流程步骤 4: 产品数据生成 (初筛)
    基于 company_enrich 获取到的 info，生成备选产品。
    """
    company_info = state.company_info or {}
    # 模拟逻辑：根据行业或关键词推荐产品

    ranked_products, ranked_product_details, products_for_llm, names_str = await rank_products_by_relevance(product_info_required, company_info)

    financial = getattr(state, "financial", {}) or {}
    new_financial = dict(financial)
    new_financial["candidate_products"] = ranked_products
    new_financial["candidate_products_info"] = ranked_product_details
    new_financial["candidate_products_info_for_llm"] = products_for_llm
    new_financial["candidate_products_names"] = names_str

    return {
        "financial": new_financial,
        "product_pre_matched": True 
    }