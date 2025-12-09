"""
financial_agent.nodes

集中导出所有节点函数，给 graph.py 使用。
避免在 graph.py 里到处写深路径 import。
"""

from .preprocess import preprocess_node
from .coordinator import coordinator_node
from .collect import collect_info_node, route_after_collect
from .ask import ask_node
from .review import review_node
from .shared import SLOTS, missing_slots, need_confirm_company
from .general_chat import general_chat_node
from .nodes_tools import tool_node
from .product_match import product_match_node
from .recommend import recommend_node

__all__ = [
    # 基础配置 / 公共
    "SLOTS",
    "missing_slots",
    "need_confirm_company",

    # 节点
    "preprocess_node",
    "coordinator_node",
    "collect_info_node",
    "route_after_collect",
    "ask_node",
    "review_node",
    "general_chat_node",
    "tool_node",
    "product_match_node",
    "recommend_node"
]
