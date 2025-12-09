"""
financial_agent.nodes

集中导出所有节点函数，给 graph.py 使用。
避免在 graph.py 里到处写深路径 import。
"""




from .preprocess import preprocess_node
from .intent import (intent_node, 
                     TARGET_FINANCIAL_INTENT, 
                     TARGET_REPORT_INTENT, 
                     TARGET_CHANGE_COMPANY_INTENT, 
                     TARGET_HUMAN_INTENT,
                )
from .general_chat import general_chat_node
from .change_company import change_company_node
from .human_service import human_service_node

__all__ = [
    # 基础配置 / 公共
    "TARGET_FINANCIAL_INTENT",
    "TARGET_REPORT_INTENT", 
    "TARGET_CHANGE_COMPANY_INTENT", 
    "TARGET_HUMAN_INTENT",
    
    # 节点
    "intent_node",
    "preprocess_node",
    "general_chat_node",
    "change_company_node",
    "human_service_node"

]
