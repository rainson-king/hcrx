# agent_sse_debug.py
import os
import json
import argparse
import asyncio
from redis import asyncio as aioredis

REDIS_HOST = "47.115.224.229"
REDIS_PORT = 33062
REDIS_USER = ""
REDIS_PASS = "QiUugSTbwSF8"
REDIS_DB = 0

CHANNEL = os.getenv("RUN_ENV", "") + "agent_financial_sse"


async def get_redis():
    return await aioredis.from_url(
        f"redis://{REDIS_HOST}",
        port=REDIS_PORT,
        username=REDIS_USER or None,
        password=REDIS_PASS or None,
        db=REDIS_DB,
        encoding="utf-8",
        decode_responses=True,
    )


async def listen():
    r = await get_redis()
    pubsub = r.pubsub()
    await pubsub.subscribe(CHANNEL)
    print(f"[listen] subscribed to {CHANNEL}")
    async for msg in pubsub.listen():
        if msg.get("type") != "message":
            continue
        try:
            data = json.loads(msg["data"])
        except Exception:
            data = msg["data"]
        print(f"[listen] recv: {data}")


async def listen_once():
    """只读一条消息就退出，用在 --test 模式里"""
    r = await get_redis()
    pubsub = r.pubsub()
    await pubsub.subscribe(CHANNEL)
    print(f"[listen_once] subscribed to {CHANNEL}")
    async for msg in pubsub.listen():
        if msg.get("type") != "message":
            continue
        try:
            data = json.loads(msg["data"])
        except Exception:
            data = msg["data"]
        print(f"[listen_once] recv: {data}")
        break
    try:
        await pubsub.unsubscribe(CHANNEL)
    except Exception:
        pass
    await r.close()


async def publish(thread_id: str, text: str):
    r = await get_redis()
    payload = {
        "thread_id": thread_id,
        "type": "chunk",
        "content": text,
    }
    print(f"[publish] -> {CHANNEL}: {payload}")
    await r.publish(CHANNEL, json.dumps(payload, ensure_ascii=False))
    await r.close()


async def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--listen", action="store_true", help="只订阅通道（持续监听）")
    parser.add_argument("--send", action="store_true", help="发送一条消息")
    parser.add_argument("--test", action="store_true", help="发送一条并等待读回一条")
    parser.add_argument("--thread-id", default="financial-test-001")
    parser.add_argument("--text", default="hello from script")
    args = parser.parse_args()

    if args.listen:
        await listen()
    elif args.send:
        await publish(args.thread_id, args.text)
    elif args.test:
        # 先启动只读一次的监听任务
        listen_task = asyncio.create_task(listen_once())
        # 给订阅留一点时间完成
        await asyncio.sleep(0.2)
        # 再发一条消息
        await publish(args.thread_id, args.text)
        # 等待监听任务收到第一条消息并退出
        await listen_task
    else:
        parser.print_help()


if __name__ == "__main__":
    asyncio.run(main())

# python agent_sse_debug.py --test --thread-id financial-test-001 --text "hello once"

# curl -X POST "http://localhost:9099/app/agent/financial/sse/send" -H "Content-Type: application/json" -d "{\"thread_id\": \"financial-test-001\", \"text\": \"华城瑞讯\"}"
# curl -N -H "Accept: text/event-stream" "http://localhost:9099/app/agent/financial/sse/listen?thread_id=financial-test-001"

