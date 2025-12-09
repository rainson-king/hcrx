import streamlit as st
from typing import Dict, Any

from state_manager import (
    get_current_user_id, 
    append_user_message, 
    handle_api_response_and_update_state
)
from api_client import (
    api_bind_company, 
    call_chat_api, 
    api_search_company
)

def _execute_bind_company(comp_info: Dict[str, Any]):
    """执行绑定逻辑：API调用 -> 更新状态 -> 通知Agent继续"""
    current_uid = get_current_user_id()
    c_name = comp_info.get("companyName")
    
    with st.spinner(f"正在绑定 {c_name}..."):
        success = api_bind_company(
            st.session_state.thread_id, 
            current_uid, 
            comp_info
        )
    
    if success:
        st.success(f"已成功绑定：{c_name}")
        
        st.session_state.last_ui_action = None
        st.session_state.search_results = []
        
        display_text = f"我已选择公司：{c_name}"
        append_user_message(display_text)
        
        # 通知 Agent 继续
        with st.chat_message("assistant"):
            thoughts_ph = st.empty()
            reply_ph = st.empty()
            
            with st.status("正在同步信息给 Agent...", expanded=True) as status:
                data = call_chat_api(
                    text=None,
                    command="CONTINUE",
                    reply_placeholder=reply_ph,
                    thoughts_placeholder=thoughts_ph,
                    status_box=status
                )
        
        handle_api_response_and_update_state(data)
        st.rerun()

def apply_ui_action_and_render():
    """渲染中断 UI 组件 (如选择公司面板)"""
    ui_action = st.session_state.last_ui_action
    if not ui_action:
        return

    a_type = ui_action.get("type")
    payload = ui_action.get("payload", {})
    
    # 场景: 选择公司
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

    # 场景: 展示报告
    elif a_type == "SHOW_REPORT":
        st.divider()
        st.info(f"📊 {payload.get('name', '企业报告')}")
        st.json(payload)