import os

# ====== 全局环境清理 (防止代理干扰本地调试) ======
for k in ("HTTP_PROXY", "HTTPS_PROXY", "http_proxy", "https_proxy", "ALL_PROXY", "all_proxy"):
    os.environ.pop(k, None)

# ====== 配置区 ======
API_HOST = "http://localhost:9099"

# 1. 业务管理 API
API_CHAT_CREATE = f"{API_HOST}/app/chat/create"
API_COMPANY_SEARCH = f"{API_HOST}/app/company/search"
API_CHAT_UPDATE = f"{API_HOST}/app/chat/updateSession"
API_COMPANY_CREATE = f"{API_HOST}/app/company/create"

# 2. Agent SSE 接口
SSE_BASE = f"{API_HOST}/app/agent/financial/sse"
LISTEN_URL = f"{SSE_BASE}/listen"
SEND_URL = f"{SSE_BASE}/send"

# 默认 User ID
DEFAULT_USER_ID = "7fad88a8b46411f0b06c922ec3b2741e"