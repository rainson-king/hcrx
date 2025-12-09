import os
import json

from langchain_deepseek import ChatDeepSeek
from langchain_openai import ChatOpenAI
from langchain_openai.chat_models.base import BaseChatOpenAI


llm_doubao_seed = ChatOpenAI(
    model="doubao-seed-1-6-flash-250828",
    base_url="https://ark.cn-beijing.volces.com/api/v3",
    api_key="06d67248-d209-4b5f-8cf6-2e93a6c5eee0"
)

# llm_deepseek_0324 = ChatDeepSeek(
#     model=os.getenv("LLM_MODEL"),
#     api_key=os.getenv("LLM_API_KEY"),
#     api_base=os.getenv("LLM_API_BASE"),
# )

llm_deepseek_0324 = ChatDeepSeek(
    model="deepseek-v3-250324",
    api_key="1b4b5053-fcf4-4d6e-87e8-49346e1bcff0",
    api_base="https://ark.cn-beijing.volces.com/api/v3/"
)



