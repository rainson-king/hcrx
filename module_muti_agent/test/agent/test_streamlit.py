import os
import json
import httpx
import requests
import streamlit as st
from typing import Any, Dict, Optional, List
import datetime
import uuid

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
# ==========================

# --- 辅助函数 ---

def get_headers() -> Dict[str, str]:
    """构造包含 Token 的请求头"""
    headers = {
        "Content-Type": "application/json"
    }
    token = st.session_state.get("auth_token", "")
    if token:
        token = token.strip()
        headers["Authorization"] = f"{token}" if token.startswith("Bearer") else f"Bearer {token}"
    return headers

def get_current_user_id() -> str:
    return st.session_state.get("user_id_input", DEFAULT_USER_ID)

# --- 核心业务 API 封装 ---

def api_create_session(user_id: str) -> Optional[str]:
    """创建新会话，返回 sessionId"""
    payload = {
        "sessionName": "新会话",
        "type": "NORMAL",
        "userId": user_id,
        "agentId": "financing_agent"
    }
    try:
        resp = requests.post(API_CHAT_CREATE, json=payload, headers=get_headers())
        if resp.status_code == 200:
            res_json = resp.json()
            if res_json.get("code") == 200:
                return res_json.get("data", {}).get("id")
            else:
                st.error(f"API 错误: {res_json.get('msg')}")
        else:
            st.error(f"创建会话失败: HTTP {resp.status_code} - {resp.text}")
    except Exception as e:
        st.error(f"创建会话网络异常: {e}")
    return None

def api_search_company(keyword: str) -> List[Dict[str, Any]]:
    """搜索公司"""
    params = {
        "company_name": keyword,
        "pageNum": 1,
        "pageSize": 20
    }
    try:
        resp = requests.get(API_COMPANY_SEARCH, params=params, headers=get_headers())
        if resp.status_code == 200:
            res_json = resp.json()
            if res_json.get("code") == 200:
                data = res_json.get("data", {})
                return data.get("rows", [])
    except Exception as e:
        st.error(f"搜索公司异常: {e}")
    return []

def _api_ensure_company_created(company_info: Dict[str, Any]) -> Optional[str]:
    """
    接口 (4): /app/company/create
    作用: 将选中的企业绑定到用户账号下，返回生成的内部 id。
    """
    payload = {
        "company_code": company_info.get("companyCode"),
        "company_name": company_info.get("companyName")
    }
    try:
        resp = requests.post(API_COMPANY_CREATE, json=payload, headers=get_headers())
        if resp.status_code == 200:
            res = resp.json()
            if res.get("code") == 200:
                # 返回内部 ID
                return res.get("data", {}).get("id")
            else:
                st.error(f"创建公司失败: {res.get('msg')}")
    except Exception as e:
        st.error(f"创建公司请求异常: {e}")
    return None

def api_bind_company(session_id: str, user_id: str, company_info: Dict[str, Any]) -> bool:
    """
    接口 (5): /app/chat/updateSession
    作用: 将当前的聊天会话与刚绑定的公司关联起来。
    """
    # 1. 先调用 (4) 确保公司存在并获取 ID
    real_company_id = _api_ensure_company_created(company_info)
    if not real_company_id:
        return False

    # 2. 构造 payload 更新会话
    payload = {
        "id": session_id,
        "companyId": real_company_id,  # 外层需要传 ID
        "info": {
            "company": {
                "id": real_company_id,
                "companyName": company_info.get("companyName"),
                "companyCode": company_info.get("companyCode")
            }
        }
    }
    
    try:
        resp = requests.post(API_CHAT_UPDATE, json=payload, headers=get_headers())
        if resp.status_code == 200:
            res = resp.json()
            if res.get("code") == 200:
                return True
            else:
                st.error(f"绑定会话失败 API MSG: {res.get('msg')}")
        else:
            st.error(f"绑定会话 HTTP 错误: {resp.text}")
    except Exception as e:
        st.error(f"绑定异常: {e}")
    return False

# --- Streamlit 状态管理 ---

def init_session():
    if "messages" not in st.session_state:
        st.session_state.messages = []
    if "last_ui_action" not in st.session_state:
        st.session_state.last_ui_action = None
    if "last_data" not in st.session_state:
        st.session_state.last_data = None
    if "search_results" not in st.session_state:
        st.session_state.search_results = []

# --- 核心 SSE 交互函数 ---

def call_chat_api(
    text: Optional[str] = None,
    command: Optional[str] = None,
    reply_placeholder: Optional[Any] = None,
    thoughts_placeholder: Optional[Any] = None,
    status_box: Optional[Any] = None,
) -> Optional[Dict[str, Any]]:
    """
    与 Agent 进行 SSE 通信。
    """
    thread_id = st.session_state.thread_id
    current_user_id = get_current_user_id()
    msg_id = str(uuid.uuid4()).replace("-", "")
    create_time = datetime.datetime.now(datetime.timezone.utc).isoformat(timespec='milliseconds').replace("+00:00", "Z")

    # === 构造消息体 ===
    if command:
        message_body = {
            "type": "COMMAND",
            "command": command
        }
    else:
        message_body = {
            "type": "MESSAGE",
            "content": text if text else ""
        }

    # 构造完整 Payload
    send_payload: Dict[str, Any] = {
        "id": msg_id,
        "sessionId": thread_id,
        "userId": current_user_id,
        "sender": "user",
        "agentName": "financing_agent",
        "messageType": "text",
        "createTime": create_time,
        "message": message_body
    }

    headers = {
        "Accept": "text/event-stream",
        "Cache-Control": "no-cache",
        "Accept-Encoding": "identity",
        "X-Accel-Buffering": "no",
    }
    params = {"thread_id": thread_id}

    # 状态变量
    last_data: Dict[str, Any] = {}
    reply_buffer: str = ""
    progress_messages: List[str] = []
    
    # 渲染辅助函数
    def _render_thoughts():
        if thoughts_placeholder and progress_messages:
            html_lines = [f"<div style='font-size:0.8rem;color:#999;'>💭 {m}</div>" for m in progress_messages]
            thoughts_placeholder.markdown("\n".join(html_lines), unsafe_allow_html=True)

    def _render_reply(final: bool = False):
        if reply_placeholder:
            txt = reply_buffer
            if not txt and last_data.get("reply"):
                txt = last_data["reply"]
            if txt:
                reply_placeholder.markdown(txt if final else txt + "▌")

    try:
        with httpx.Client(timeout=None, trust_env=False) as client:
            # 1. 建立监听 (GET)
            with client.stream("GET", LISTEN_URL, params=params, headers=headers) as response:
                if response.status_code != 200:
                    st.error(f"SSE 连接失败：HTTP {response.status_code}")
                    return None

                # 2. 发送消息 (POST)
                post_resp = client.post(SEND_URL, json=send_payload)
                if post_resp.status_code != 200:
                    st.error(f"发送消息失败：{post_resp.text}")
                    return None

                # 3. 读取流
                for line in response.iter_lines():
                    if not line: continue
                    
                    if line.startswith("data:"):
                        raw_json = line[len("data:"):].strip()
                    else:
                        raw_json = line.strip()
                    
                    if not raw_json: continue

                    try:
                        event = json.loads(raw_json)
                        payload = event.get("data")
                        # print(payload) # Debug
                        if not isinstance(payload, dict): continue

                        message = payload.get("message") or {}
                        msg_type = message.get("type")
                        msg_content = message.get("content")

                        # [A] MESSAGE: 文本回复
                        if msg_type == "MESSAGE":
                            chunk_text = ""
                            if isinstance(msg_content, str):
                                chunk_text = msg_content
                            elif isinstance(msg_content, dict):
                                chunk_text = msg_content.get("delta") or msg_content.get("text") or ""
                            
                            if chunk_text:
                                reply_buffer += chunk_text
                                last_data["reply"] = reply_buffer
                                _render_reply(final=False)
                                if status_box and not progress_messages:
                                    status_box.update(label="正在回复...", state="running")

                        # [B] THINKING: 思考过程
                        elif msg_type == "THINKING":
                            think_text = ""
                            if isinstance(msg_content, str):
                                think_text = msg_content
                            elif isinstance(msg_content, dict):
                                think_text = msg_content.get("text") or ""
                            
                            if think_text:
                                progress_messages.append(think_text)
                                last_data.setdefault("progress_messages", []).append(think_text)
                                _render_thoughts()
                                if status_box:
                                    status_box.update(label=f"思考中：{think_text}", state="running")

                        # [C] INTERRUPT: 中断操作 (UI Actions)
                        elif msg_type == "INTERRUPT":
                            if isinstance(msg_content, dict):
                                interrupt_type = msg_content.get("type")
                                # 记录 UI 动作到 last_data
                                pending_ui_action = {
                                    "type": interrupt_type,
                                    "payload": msg_content.get("payload", {})
                                }
                                last_data["ui_action"] = pending_ui_action
                                
                                # 判断是否需要“卡住”等待用户 (isAwait)
                                # 某些 UI (如选择公司) 需要 wait，某些 (如弹报告) 只是展示
                                is_await = msg_content.get("isAwait", False)
                                # 兼容 payload 里带 isAwait 的情况
                                if not is_await and msg_content.get("payload", {}).get("isAwait"):
                                    is_await = True
                                
                                # 硬编码兼容 SELECT_COMPANY 一定是等待
                                if interrupt_type == "SELECT_COMPANY":
                                    is_await = True

                                if is_await:
                                    tip = msg_content.get("payload", {}).get("message") or "请操作..."
                                    last_data["reply"] = tip
                                    last_data["done"] = True
                                    
                                    reply_buffer = tip
                                    _render_reply(final=True)
                                    if status_box:
                                        status_box.update(label="等待用户操作", state="complete", expanded=False)
                                    
                                    # 如果是阻塞式 UI，收到后直接跳出流，等待用户交互后再发起新的 CONTINUE
                                    return last_data 

                        # [D] END: 结束信号 (新增)
                        # 收到 END 表示后端任务全部完成，可以停止转圈，允许用户再次输入
                        elif msg_type in ["end", "END"]:
                            last_data["done"] = True
                            if status_box:
                                status_box.update(label="回复完成", state="complete", expanded=False)
                            # 跳出循环，结束本次 SSE
                            break

                    except json.JSONDecodeError:
                        continue
                    
                # 循环结束 (break 或 iter_lines 结束)

    except Exception as e:
        st.error(f"通信异常: {e}")
        return last_data

    # 收尾: 确保 buffer 写入 last_data
    if reply_buffer and "reply" not in last_data:
        last_data["reply"] = reply_buffer
    
    _render_thoughts()
    _render_reply(final=True)
    
    if "done" not in last_data:
        last_data["done"] = True

    return last_data

# --- UI 逻辑 ---

def append_user_message(text):
    st.session_state.messages.append({"role": "user", "content": text})

def append_assistant_message(text):
    st.session_state.messages.append({"role": "assistant", "content": text})

def handle_api_response_and_update_state(data):
    """统一处理 API 返回数据"""
    if not data: return
    st.session_state.last_data = data
    st.session_state.last_ui_action = data.get("ui_action")
    
    reply = data.get("reply")
    if reply:
        append_assistant_message(reply)

def _execute_bind_company(comp_info: Dict[str, Any]):
    """
    用户点击选择公司后的核心逻辑：
    1. 调用 REST API 绑定公司。
    2. 发送 CONTINUE 命令给 SSE Agent。
    """
    current_uid = get_current_user_id()
    c_name = comp_info.get("companyName")
    
    # 1. 执行绑定
    with st.spinner(f"正在绑定 {c_name}..."):
        success = api_bind_company(
            st.session_state.thread_id, 
            current_uid, 
            comp_info
        )
    
    if success:
        st.success(f"已成功绑定：{c_name}")
        
        # 2. 清理 UI 状态
        st.session_state.last_ui_action = None
        st.session_state.search_results = []
        
        # 3. 在界面显示一条模拟的用户消息
        display_text = f"我已选择公司：{c_name}"
        append_user_message(display_text)
        
        # 4. 通知 Agent 继续
        with st.chat_message("assistant"):
            thoughts_ph = st.empty()
            reply_ph = st.empty()
            
            with st.status("正在同步信息给 Agent...", expanded=True) as status:
                data = call_chat_api(
                    text=None,
                    command="CONTINUE",  # 指令模式
                    reply_placeholder=reply_ph,
                    thoughts_placeholder=thoughts_ph,
                    status_box=status
                )
        
        # 5. 更新 Agent 返回的新消息
        handle_api_response_and_update_state(data)
        st.rerun()

def apply_ui_action_and_render():
    """渲染中断 UI (选择公司等)"""
    ui_action = st.session_state.last_ui_action
    if not ui_action:
        return

    a_type = ui_action.get("type")
    payload = ui_action.get("payload", {})
    
    # === 场景: 选择公司 (isAwait=True) ===
    if a_type == "SELECT_COMPANY":
        st.divider()
        st.subheader("🏢 请绑定企业")
        
        with st.form(key="company_search_form"):
            c1, c2 = st.columns([3, 1])
            with c1:
                search_query = st.text_input("输入公司全称关键词", key="company_search_input")
            with c2:
                search_btn = st.form_submit_button("🔍 搜索", use_container_width=True)

        if search_btn and search_query:
            with st.spinner("搜索中..."):
                results = api_search_company(search_query)
                st.session_state.search_results = results
                if not results:
                    st.warning("未找到匹配的公司")

        results = st.session_state.search_results
        if results:
            st.write(f"找到 {len(results)} 个结果：")
            for idx, comp in enumerate(results):
                c_name = comp.get("companyName")
                c_code = comp.get("companyCode")
                
                with st.container():
                    r1, r2 = st.columns([4, 1])
                    r1.markdown(f"**{c_name}**")
                    r1.caption(f"代码: {c_code}")
                    
                    if r2.button("选择", key=f"bind_{idx}"):
                        _execute_bind_company(comp)

    # === 场景: 展示报告 (isAwait=False) ===
    # 注意：非阻塞的 UI，我们在 apply_ui_action_and_render 里渲染一次
    # 如果用户继续输入，last_ui_action 会被清空，这里就不会再渲染了（在历史消息里保留不了组件状态）
    # 如果想在历史消息里保留，需要把 UI 数据存入 messages 列表。这里仅做底部临时展示。
    elif a_type == "SHOW_REPORT":
        st.divider()
        st.info(f"📊 {payload.get('name', '企业报告')}")
        st.json(payload)


# --- 主程序入口 ---

def main():
    st.set_page_config(page_title="企小叮 · 融资顾问", page_icon="💰")
    st.title("💰 企小叮 · 融资顾问")
    init_session()

    # Sidebar
    with st.sidebar:
        st.header("⚙️ 接入配置")
        st.text_input("User ID", value=DEFAULT_USER_ID, key="user_id_input")
        token_input = st.text_input("Token", value=st.session_state.get("auth_token", ""), key="auth_token", type="password")
        
        st.divider()

        if "thread_id" not in st.session_state:
            st.info("👋 请先输入 Token 并开启新会话")
            if st.button("🚀 开启新会话", type="primary"):
                if not token_input:
                    st.error("请填写 Token")
                else:
                    new_id = api_create_session(get_current_user_id())
                    if new_id:
                        st.session_state.thread_id = new_id
                        st.rerun()
        else:
            st.success(f"Session: `{st.session_state.thread_id}`")
            if st.button("🗑️ 清除会话"):
                for k in list(st.session_state.keys()):
                    if k not in ["auth_token", "user_id_input"]:
                        del st.session_state[k]
                st.rerun()

    # Main Logic
    if "thread_id" not in st.session_state:
        st.warning("请在左侧配置并连接。")
        return

    # 渲染历史消息
    if not st.session_state.messages:
        append_assistant_message("您好！我是您的智能融资顾问。")

    for m in st.session_state.messages:
        with st.chat_message(m["role"]):
            st.markdown(m["content"])

    # 渲染 UI 动作区 (底部)
    apply_ui_action_and_render()

    # === 判断是否禁用输入框 ===
    disable_input = False
    ui_action = st.session_state.last_ui_action
    
    if ui_action:
        # 1. 尝试从 payload 获取 isAwait
        payload_is_await = ui_action.get("payload", {}).get("isAwait")
        
        # 2. 如果 payload 里没有，根据类型做默认判断
        if ui_action.get("type") == "SELECT_COMPANY":
            disable_input = True
        elif payload_is_await is True:
            disable_input = True
        
        # SHOW_REPORT 等展示类 (isAwait=False) 不会禁用输入框

    # 输入框
    prompt = st.chat_input("请输入需求...", disabled=disable_input)

    if prompt:
        with st.chat_message("user"):
            st.markdown(prompt)
        append_user_message(prompt)
        
        # 用户发送新消息后，清理掉非阻塞的 UI (如报告卡片)，以免重复占据底部空间
        if not disable_input:
             st.session_state.last_ui_action = None

        with st.chat_message("assistant"):
            thoughts_ph = st.empty()
            reply_ph = st.empty()
            with st.status("思考中...", expanded=False) as status:
                data = call_chat_api(
                    text=prompt,
                    reply_placeholder=reply_ph,
                    thoughts_placeholder=thoughts_ph,
                    status_box=status
                )
            handle_api_response_and_update_state(data)
        st.rerun()

if __name__ == "__main__":  
    main()