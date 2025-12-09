import asyncio
import json
from module_agent.utils.diff_utils import diff_context
async def main():
    a = """Apple is the symbol of Apple Inc.    
    hello world new line
    啊大大撒发的阿打发发地方
    and also a delicious and tasty fruit.
    delete new line"""
    b = """add new line
    Apple is the symbol of Apple Inc    
    hello world
    啊大大撒发的阿打发发地方
    and is also delicious and tasty fruit.   ...   """
    print(json.dumps(await diff_context(a, b), ensure_ascii=False, indent=2))
# 使用示例
if __name__ == "__main__":

    asyncio.run(main())
