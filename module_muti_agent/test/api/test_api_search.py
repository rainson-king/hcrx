from openai import OpenAI
import os

# 从环境变量中获取您的API KEY，配置方法见：https://www.volcengine.com/docs/82379/1399008
api_key = "06d67248-d209-4b5f-8cf6-2e93a6c5eee0"

client = OpenAI(
    base_url='https://ark.cn-beijing.volces.com/api/v3',
    api_key=api_key
)

tools = [{
    "type": "web_search",
    "max_keyword": 2,  
}]

# 创建一个对话请求
response = client.responses.create(
    model="doubao-seed-1-6-flash-250828",
    input=[{"role": "user", "content": "langchain1.0的新功能"}],
    tools=tools,
)

print(response)