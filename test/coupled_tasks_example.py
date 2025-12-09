import asyncio
import sys
import os

# 添加项目根目录到Python路径
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from utils.common_util import run_coupled_tasks


async def example_task_1():
    """示例任务1：定期输出消息，运行5次"""
    for i in range(10):
        print(f"Task 1 running iteration {i+1}")
        await asyncio.sleep(1)
    print("Task 1 completed normally")
    return "Task 1 result"


async def example_task_2():
    """示例任务2：定期输出消息，运行10次"""
    for i in range(10):
        print(f"Task 2 running iteration {i+1}")
        await asyncio.sleep(0.5)
    print("Task 2 completed normally")
    return "Task 2 result"


async def example_task_3():
    """示例任务3：会在3秒后引发异常"""
    for i in range(5):
        print(f"Task 3 running iteration {i+1}")
        await asyncio.sleep(1)
        if i == 2:  # 在第3次迭代时引发异常
            raise RuntimeError("Task 3 encountered an error")
    return "Task 3 result"


async def example_task_4():
    """示例任务4：等待用户输入，输入'q'退出"""
    print("Task 4 started, input 'q' to quit")
    while True:
        user_input = await asyncio.get_event_loop().run_in_executor(None, input, "Enter 'q' to quit task 4: ")
        if user_input.lower() == 'q':
            print("Task 4 completed by user")
            return "Task 4 result"
        print(f"You entered: {user_input}")


async def main():
    print("\n=== 示例3: 交互式任务 ===")
    try:
        await run_coupled_tasks(example_task_1(), example_task_4())
    except Exception as e:
        print(f"Error occurred: {e}")


if __name__ == "__main__":
    asyncio.run(main())