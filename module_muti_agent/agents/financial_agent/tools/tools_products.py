from langchain_core.tools import tool

@tool
def run_recommend_products() -> str:
    """
    触发一次融资产品推荐。

    不需要参数：
    - LLM 只负责决定“要不要推荐”
    """

    return "trigger_recommend_products"