# === FILE: [streamlit] api_client.py ===
import httpx
import requests
import json
import uuid
import datetime
import streamlit as st
from typing import Any, Dict, Optional, List

from config import (
    API_CHAT_CREATE, API_COMPANY_SEARCH, API_COMPANY_CREATE, 
    API_CHAT_UPDATE, LISTEN_URL, SEND_URL
)
from state_manager import get_auth_token, get_current_user_id

def get_headers() -> Dict[str, str]:
    """构造包含 Token 的请求头"""
    headers = {
        "Content-Type": "application/json"
    }
    token = get_auth_token()
    if token:
        token = token.strip()
        headers["Authorization"] = f"{token}" if token.startswith("Bearer") else f"Bearer {token}"
    return headers

# --- REST API ---

def api_create_session(user_id: str) -> Optional[str]:
    """创建新会话"""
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
    """内部 helper: 确保公司已创建"""
    payload = {
        "company_code": company_info.get("companyCode"),
        "company_name": company_info.get("companyName")
    }
    try:
        resp = requests.post(API_COMPANY_CREATE, json=payload, headers=get_headers())
        if resp.status_code == 200:
            res = resp.json()
            if res.get("code") == 200:
                return res.get("data", {}).get("id")
            else:
                st.error(f"创建公司失败: {res.get('msg')}")
    except Exception as e:
        st.error(f"创建公司请求异常: {e}")
    return None

def api_bind_company(session_id: str, user_id: str, company_info: Dict[str, Any]) -> bool:
    """绑定公司到会话"""
    real_company_id = _api_ensure_company_created(company_info)
    if not real_company_id:
        return False

    payload = {
        "id": session_id,
        "companyId": real_company_id,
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

# --- SSE API ---

def call_chat_api(
    text: Optional[str] = None,
    command: Optional[str] = None,
    reply_placeholder: Optional[Any] = None,
    thoughts_placeholder: Optional[Any] = None,
    status_box: Optional[Any] = None,
) -> Optional[Dict[str, Any]]:
    """与 Agent 进行 SSE 通信"""
    
    thread_id = st.session_state.thread_id
    current_user_id = get_current_user_id()
    msg_id = str(uuid.uuid4()).replace("-", "")
    create_time = datetime.datetime.now(datetime.timezone.utc).isoformat(timespec='milliseconds').replace("+00:00", "Z")

    if command:
        message_body = {"type": "COMMAND", "command": command}
    else:
        message_body = {"type": "MESSAGE", "content": text if text else ""}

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

    # 1. 准备 SSE 监听连接的 Headers
    sse_headers = {
        "Accept": "text/event-stream",
        "Cache-Control": "no-cache",
        "Accept-Encoding": "identity",
        "X-Accel-Buffering": "no",
    }
    
    base_headers = get_headers()
    if "Authorization" in base_headers:
        sse_headers["Authorization"] = base_headers["Authorization"]

    params = {"thread_id": thread_id}

    last_data: Dict[str, Any] = {}
    reply_buffer: str = ""
    progress_messages: List[str] = []
    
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
            
            with client.stream("GET", LISTEN_URL, params=params, headers=sse_headers) as response:
                if response.status_code != 200:
                    st.error(f"SSE 连接失败：HTTP {response.status_code}")
                    return None

                # 2. 发送消息
                post_resp = client.post(SEND_URL, json=send_payload, headers=get_headers())
                
                if post_resp.status_code != 200:
                    st.error(f"发送消息失败：{post_resp.text}")
                    return None

                for line in response.iter_lines():
                    if not line: continue
                    
                    # === 核心修改：适配标准 SSE 格式 (event/data) ===
                    # 忽略 event: message 等元数据行
                    if line.startswith("event:"):
                        continue
                    
                    # 忽略 id: 和 retry: 行
                    if line.startswith("id:") or line.startswith("retry:") or line.startswith(":"):
                        continue

                    # 提取 data: 后的内容
                    if line.startswith("data:"):
                        raw_json = line[len("data:"):].strip()
                    else:
                        # 兼容非标准格式（纯 JSON 行），但要非常小心避免解析 SSE 头部
                        raw_json = line.strip()
                    
                    if not raw_json: continue
                    print(f"📡 [SSE收到]: {raw_json}")

                    try:
                        event = json.loads(raw_json)
                        payload = event.get("data")
                        if not isinstance(payload, dict): continue

                        message = payload.get("message") or {}
                        msg_type = message.get("type")
                        msg_content = message.get("content")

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

                        elif msg_type == "INTERRUPT":
                            if isinstance(msg_content, dict):
                                interrupt_type = msg_content.get("type")
                                pending_ui_action = {
                                    "type": interrupt_type,
                                    "payload": msg_content.get("payload", {})
                                }
                                last_data["ui_action"] = pending_ui_action
                                
                                is_await = msg_content.get("isAwait", False)
                                if not is_await and msg_content.get("payload", {}).get("isAwait"):
                                    is_await = True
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
                                    return last_data 

                        elif msg_type in ["end", "END"]:
                            last_data["done"] = True
                            if status_box:
                                status_box.update(label="回复完成", state="complete", expanded=False)
                            break

                    except json.JSONDecodeError:
                        continue

    except Exception as e:
        st.error(f"通信异常: {e}")
        return last_data

    if reply_buffer and "reply" not in last_data:
        last_data["reply"] = reply_buffer
    
    _render_thoughts()
    _render_reply(final=True)
    
    if "done" not in last_data:
        last_data["done"] = True

    return last_data