import asyncio
import json
from typing import Optional

import aiofiles
from jinja2 import Template
from langchain_core.messages import SystemMessage, HumanMessage
from langchain_deepseek import ChatDeepSeek
from openai import BaseModel
from pydantic import Field

from module_agent.prose.graph.prose_contract_check_node import ContractReviewNode
from module_agent.server.chat_request import RiskAbleModel, ContractRisk


async def run_message(messages):
    # llm = ChatDeepSeek(**json.loads('{"model": "deepseek-reasoner","api_key": "sk-bf954d46927c4f818c737e634a20356b"}'))
    # messages=[HumanMessage(content="今天北京的天气怎么样")]
    llm = ChatDeepSeek(
        **{"model": "deepseek-chat", "api_key": "sk-bf954d46927c4f818c737e634a20356b",
           "api_base": "https://api.deepseek.com/beta"})
    response = await llm.ainvoke(messages)
    print(response.content)



async def run_single():
    async with (aiofiles.open("./fy_risk_result.json", mode='r') as f,
                aiofiles.open("./fy_risk_prompt.md", mode='r') as p,
                aiofiles.open("./risk_contract.txt", mode='r') as r):
        llm = ChatDeepSeek(
            **{"model": "deepseek-chat", "api_key": "sk-bf954d46927c4f818c737e634a20356b",
               "api_base": "https://api.deepseek.com/beta"}
        )
        a = await f.read()
        j = json.loads(a)
        new_j = []
        for x in j:
            if x['conclusion']=="合规":
                continue
            new_j.append({
                "risk_level": x['risk_level'],
                "risk_analysis": x['risk_analysis'],
                "recommended_amendment": x['recommended_amendment']
            })
        content = (Template(await p.read())).render(
            risk_analysis=json.dumps(new_j, ensure_ascii=False, indent=2)
        )
        print(content)
        response = await (
            llm.with_structured_output(FyRiskResult, method='json_mode')
        ).ainvoke([SystemMessage(content=content), HumanMessage(content=await r.read())])
        print(json.dumps(response.model_dump(), ensure_ascii=False, indent=2))


if __name__ == '__main__':
    asyncio.run(run_single())
