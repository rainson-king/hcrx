import streamlit as st
from config import DEFAULT_USER_ID
from typing import Dict, Any

def init_session():
    """初始化 Session State"""
    if "messages" not in st.session_state:
        st.session_state.messages = []
    if "last_ui_action" not in st.session_state:
        st.session_state.last_ui_action = None
    if "last_data" not in st.session_state:
        st.session_state.last_data = None
    if "search_results" not in st.session_state:
        st.session_state.search_results = []

def get_current_user_id() -> str:
    """获取当前用户 ID"""
    return st.session_state.get("user_id_input", DEFAULT_USER_ID)

def get_auth_token() -> str:
    """获取当前 Token"""
    return st.session_state.get("auth_token", "")

def append_user_message(text: str):
    st.session_state.messages.append({"role": "user", "content": text})

def append_assistant_message(text: str):
    st.session_state.messages.append({"role": "assistant", "content": text})

def handle_api_response_and_update_state(data: Dict[str, Any]):
    """统一处理 API 返回数据并更新状态"""
    if not data: return
    st.session_state.last_data = data
    st.session_state.last_ui_action = data.get("ui_action")
    
    reply = data.get("reply")
    if reply:
        append_assistant_message(reply)