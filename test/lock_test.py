# import asyncio
# import os
#
# from utils.lock_util import lock
# from config.env import get_config
# from utils.log_util import logger
# @lock("key")
# async def async_function():
#     logger.info("开始执行")
#     await asyncio.sleep(0.3)
#     logger.info("结束执行")
# async def main():
#     await asyncio.gather(async_function(), async_function())
#     print("ss")
#
# if __name__ == '__main__':
#     os.chdir('./../')
#     print(os.getcwd())
#     print(get_config.get_redis_config())
#     asyncio.run(main())
from langchain_deepseek import ChatDeepSeek

_llm = ChatDeepSeek(
    model="deepseek-v3-250324",
    api_key="1b4b5053-fcf4-4d6e-87e8-49346e1bcff0",
    api_base="https://ark.cn-beijing.volces.com/api/v3/",
)
result = _llm.invoke("测试")
print(result)
