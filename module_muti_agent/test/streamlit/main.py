import streamlit as st
from config import DEFAULT_USER_ID
from state_manager import (
    init_session, 
    get_current_user_id, 
    append_assistant_message, 
    append_user_message,
    handle_api_response_and_update_state
)
from api_client import api_create_session, call_chat_api
from ui_logic import apply_ui_action_and_render

def main():
    st.set_page_config(page_title="企小叮 · 融资顾问", page_icon="💰")
    st.title("💰 企小叮 · 融资顾问")
    init_session()

    # --- Sidebar 配置 ---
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
                # 仅清除会话相关key，保留 auth
                keys_to_clear = [k for k in st.session_state.keys() if k not in ["auth_token", "user_id_input"]]
                for k in keys_to_clear:
                    del st.session_state[k]
                st.rerun()

    # --- Main Logic ---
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
        payload_is_await = ui_action.get("payload", {}).get("isAwait")
        if ui_action.get("type") == "SELECT_COMPANY":
            disable_input = True
        elif payload_is_await is True:
            disable_input = True

    # 输入框处理
    prompt = st.chat_input("请输入需求...", disabled=disable_input)

    if prompt:
        with st.chat_message("user"):
            st.markdown(prompt)
        append_user_message(prompt)
        
        # 用户发送新消息后，清理掉非阻塞的 UI (如报告卡片)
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