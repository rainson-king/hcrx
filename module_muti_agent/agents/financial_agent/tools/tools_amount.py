from langchain_core.tools import tool

@tool
def run_amount_estimation() -> str:
    """
    触发一次额度测算。

    不需要参数：
    - LLM 只负责决定“要不要测算额度”
    """

    return "trigger_amount_estimation"