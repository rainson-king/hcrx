import asyncio

import aiofiles
from langchain_core.messages import SystemMessage, HumanMessage, AIMessage
from langchain_deepseek import ChatDeepSeek

from module_agent.server.chat_request import DifferentModel, DifferentResponse


async def run_message(messages):
    # llm = ChatDeepSeek(**json.loads('{"model": "deepseek-reasoner","api_key": "sk-bf954d46927c4f818c737e634a20356b"}'))
    # messages=[HumanMessage(content="今天北京的天气怎么样")]
    llm = ChatDeepSeek(
        **{"model": "deepseek-chat","api_key": "sk-bf954d46927c4f818c737e634a20356b","api_base":"https://api.deepseek.com/beta"})
    response = await llm.ainvoke(messages)
    print(response.content)


async def run_single():
    async with aiofiles.open("/Users/caoqingyuan/Documents/code/cloudladder/admin-backend/module_agent/prompts/prose_contract_compare.md", mode='r') as f:
        llm = ChatDeepSeek(
            **{"model": "deepseek-chat", "api_key": "sk-bf954d46927c4f818c737e634a20356b",
               "api_base": "https://api.deepseek.com/beta"})
        response = await (llm.with_structured_output(DifferentResponse, method='json_mode')).ainvoke([SystemMessage(content=await f.read())])
        print(response)

if __name__ == '__main__':
    asyncio.run(run_single())