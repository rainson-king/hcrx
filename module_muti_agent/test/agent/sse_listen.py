import os
import httpx
import sys
from datetime import datetime

# 清掉常见代理环境变量
for k in ("HTTP_PROXY", "HTTPS_PROXY", "http_proxy", "https_proxy", "ALL_PROXY", "all_proxy"):
    os.environ.pop(k, None)

URL = "http://127.0.0.1:9099/app/agent/financial/sse/listen"
# params = {"thread_id": "financial-test-001"}
params = {"thread_id": "financial-ba892a2d"}
headers = {
    "Accept": "text/event-stream",
    "Cache-Control": "no-cache",
    # 依然建议保留 identity，防止服务端为了压缩而缓冲数据
    "Accept-Encoding": "identity",
}

print("开始连接...")
with httpx.Client(timeout=None, trust_env=False) as client:
    with client.stream("GET", URL, params=params, headers=headers) as resp:
        print(f"连接成功，状态码: {resp.status_code}")
        # 打印一下 Content-Encoding 确认服务端是否真的没压缩
        print(f"服务端编码方式: {resp.headers.get('Content-Encoding', 'raw/text')}")
        print("-" * 20)

        # decode_unicode=True 直接给你 str，方便打印
        for line in resp.iter_lines():
            # SSE 中事件之间会有空行，可以按需选择是否打印
            if not line:
                continue

            # 当前时间
            ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

            # 带时间戳打印
            print(f"[{ts}] {line}")
            # 如果想绝对保险可以手动 flush：
            # sys.stdout.flush()
