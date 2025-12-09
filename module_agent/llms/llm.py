import os
import json

from langchain_deepseek import ChatDeepSeek
from langchain_openai import ChatOpenAI
from langchain_openai.chat_models.base import BaseChatOpenAI

from utils.common_util import get_redis_config, AssertUtil
from utils.log_util import logger


async def get_llm_by_config(deep_search: bool = False, network_query: bool = False, node: str = None) -> BaseChatOpenAI:
    key = f"llm:deep_search:{'1' if deep_search else '0'}:network_query:{'1' if network_query else '0'}{':' + node if node else ''}"
    config = await get_redis_config(key)
    if not config and node:
        logger.error(f"没有找到模型配置{key},使用默认模型")
        return await get_llm_by_config(deep_search, network_query)
    AssertUtil.true_service(config, f"没有找到模型配置{key}")
    config = json.loads(config)
    return ChatDeepSeek(**config)


async def get_llm_by_type(
        llm_type: str,
) -> BaseChatOpenAI:
    return await get_llm_by_config(False, False, llm_type)

llm_doubao_seed = ChatOpenAI(
    model="doubao-seed-1-6-flash-250828",
    base_url="https://ark.cn-beijing.volces.com/api/v3",
    api_key="06d67248-d209-4b5f-8cf6-2e93a6c5eee0"
)

llm_deepseek_0324 = ChatDeepSeek(
    model=os.getenv("LLM_MODEL"),
    api_key=os.getenv("LLM_API_KEY"),
    api_base=os.getenv("LLM_API_BASE"),
)

# llm_doubao_seed = ChatOpenAI(
#     model="deepseek-v3-1-terminus",
#     base_url="https://ark.cn-beijing.volces.com/api/v3",
#     api_key="06d67248-d209-4b5f-8cf6-2e93a6c5eee0"
# )