import os
import uuid
import json
import httpx
import streamlit as st
from typing import Any, Dict, Optional, List
import datetime

# ====== 全局代理清理，防止被系统代理/抓包工具截走 ======
for k in ("HTTP_PROXY", "HTTPS_PROXY", "http_proxy", "https_proxy", "ALL_PROXY", "all_proxy"):
    os.environ.pop(k, None)

# ====== 配置区：改这里 ======
# 本地调试：
# SSE_BASE = "https://www.dev.22ies.com/app/agent/financial/sse"
# dev 域名（注意带 /api 前缀）：
SSE_BASE = "https://www.dev.22ies.com/api/app/agent/financial/sse"

LISTEN_URL = f"{SSE_BASE}/listen"
SEND_URL = f"{SSE_BASE}/send"
# ==========================


def init_session():
    """初始化会话相关状态"""
    if "thread_id" not in st.session_state:
        st.session_state.thread_id = f"financial-{uuid.uuid4().hex[:8]}"
    if "messages" not in st.session_state:
        # 结构: [{role: "user"/"assistant", "content": str, "kind": Optional[str]}]
        st.session_state.messages = []
    if "last_ui_action" not in st.session_state:
        st.session_state.last_ui_action = None
    if "last_data" not in st.session_state:
        st.session_state.last_data = None


def call_chat_api(
    text: Optional[str] = None,
    ui_action_feedback: Optional[Dict[str, Any]] = None,
    reply_placeholder: Optional[Any] = None,     # 回答正文区域
    thoughts_placeholder: Optional[Any] = None,  # 思考过程区域（在正文上方）
    status_box: Optional[Any] = None,            # st.status 动态进度条
) -> Optional[Dict[str, Any]]:
    """
    使用 SSE 的方式与后端交互。

    支持事件类型：
    - type="chunk":      大模型增量内容，字段 content
    - type="progress":   节点/工具进度提示，字段 message / content
    - type="ui_update":  UI 动作更新，字段 ui_action
    - type="end":        本轮对话结束信号
    - 其他 / 最终结果:    通常包含 reply / route / current_intent / done 等
    """
    thread_id = st.session_state.thread_id

    # --- 构造发送 payload ---
    send_payload: Dict[str, Any] = {"thread_id": thread_id}
    if text:
        send_payload["text"] = text
    if ui_action_feedback is not None:
        send_payload["ui_action_feedback"] = ui_action_feedback

    headers = {
        "Accept": "text/event-stream",
        "Cache-Control": "no-cache",
        "Accept-Encoding": "identity",
        "X-Accel-Buffering": "no",
    }
    params = {"thread_id": thread_id}

    last_data: Optional[Dict[str, Any]] = None
    reply_buffer: str = ""
    progress_messages: List[str] = []
    pending_ui_action: Optional[Dict[str, Any]] = None

    def _render_thoughts():
        """仅渲染思考过程到 thoughts_placeholder（上半部）"""
        if not thoughts_placeholder:
            return
        if not progress_messages:
            thoughts_placeholder.empty()
            return

        html_lines = []
        # 这里不加标题，只展示一条条小灰字，类似 Codex「Searching / Running / …」
        for msg in progress_messages:
            html_lines.append(
                f"<div style='font-size:0.8rem;color:#999;'>💭 {msg}</div>"
            )

        thoughts_placeholder.markdown(
            "\n".join(html_lines),
            unsafe_allow_html=True,
        )

    def _render_reply(final: bool = False):
        """渲染回复正文到 reply_placeholder（下半部）"""
        if not reply_placeholder:
            return

        text_to_show = reply_buffer
        if not text_to_show and last_data:
            text_to_show = last_data.get("reply", "") or ""

        if not text_to_show:
            return

        if final:
            reply_placeholder.markdown(text_to_show)
        else:
            reply_placeholder.markdown(text_to_show + "▌")

    try:
        with httpx.Client(timeout=None, trust_env=False) as client:
            # 1) 建立 SSE 监听连接
            with client.stream("GET", LISTEN_URL, params=params, headers=headers) as response:
                if response.status_code != 200:
                    st.error(f"SSE 连接失败：HTTP {response.status_code}")
                    if status_box is not None:
                        status_box.update(label="连接失败", state="error")
                    return None

                # 2) 监听建立成功后发送 POST
                post_resp = client.post(SEND_URL, json=send_payload)
                if post_resp.status_code != 200:
                    st.error(f"发送消息失败：HTTP {post_resp.status_code} - {post_resp.text[:200]}")
                    if status_box is not None:
                        status_box.update(label="发送失败", state="error")
                    return None

                # 3) 循环读取流
                for line in response.iter_lines():
                    if not line:
                        continue
                    
                    print(f"[{datetime.datetime.now().strftime('%H:%M:%S')}] 收到数据: {line[:50]}...") 

                    if line.startswith("data:"):
                        raw_json = line[len("data:"):].strip()
                    else:
                        raw_json = line.strip()

                    try:
                        event = json.loads(raw_json)
                    except json.JSONDecodeError:
                        continue

                    etype = event.get("type")

                    # 忽略 ping
                    if etype == "ping":
                        continue

                    # ====== 0) end / error：本轮结束 ======
                    if etype in ("end", "error"):
                        end_data = event.get("data") or event
                        if last_data is None:
                            last_data = end_data
                        if not last_data.get("done"):
                            last_data["done"] = True
                        if isinstance(end_data.get("reply"), str):
                            reply_buffer = end_data["reply"]

                        if status_box is not None:
                            status_box.update(label="本轮思考完成 ✅", state="complete")

                        # 收尾渲染一次（最终状态）
                        _render_thoughts()
                        _render_reply(final=True)
                        break

                    # ====== 1) progress：实时 + 持久展示（只在思考区） ======
                    if etype == "progress":
                        msg = event.get("message") or event.get("content") or ""
                        if msg:
                            progress_messages.append(msg)

                            if last_data is None:
                                last_data = {}
                            last_data.setdefault("progress_messages", []).append(msg)

                            # 立刻刷新「思考过程」区域
                            _render_thoughts()

                            # 更新 status 文案
                            if status_box is not None:
                                status_box.update(
                                    label=f"思考中：{msg}",
                                    state="running",
                                )
                        continue

                    # ====== 2) chunk：分块输出正文 ======
                    if etype == "chunk":
                        content = event.get("content") or ""
                        if content:
                            reply_buffer += content
                            _render_reply(final=False)
                        continue

                    # ====== 3) ui_update：只记录，不立刻渲染 ======
                    if etype == "ui_update":
                        pending_ui_action = event.get("ui_action")
                        if last_data is None:
                            last_data = {}
                        last_data["ui_action"] = pending_ui_action
                        if "done" in event:
                            last_data["done"] = event["done"]
                        continue

                    # ====== 4) 其他 / 最终结果 ======
                    last_data = event
                    if isinstance(event.get("reply"), str):
                        reply_buffer = event["reply"]

                    _render_reply(final=False)

                    if event.get("done") is True:
                        if status_box is not None:
                            status_box.update(label="本轮思考完成 ✅", state="complete")
                        _render_thoughts()
                        _render_reply(final=True)
                        break

    except httpx.RequestError as e:
        st.error(f"网络请求出错：{e}")
        if status_box is not None:
            status_box.update(label="网络错误", state="error")
        if last_data is None and reply_buffer:
            last_data = {"reply": reply_buffer}
        if pending_ui_action:
            last_data = last_data or {}
            last_data["ui_action"] = pending_ui_action
        if progress_messages:
            last_data.setdefault("progress_messages", []).extend(progress_messages)
        return last_data
    except Exception as e:
        st.error(f"发生未知错误：{e}")
        if status_box is not None:
            status_box.update(label="发生异常", state="error")
        if last_data is None and reply_buffer:
            last_data = {"reply": reply_buffer}
        if pending_ui_action:
            last_data = last_data or {}
            last_data["ui_action"] = pending_ui_action
        if progress_messages:
            last_data.setdefault("progress_messages", []).extend(progress_messages)
        return last_data

    # ====== 收尾（正常走到循环外） ======
    if last_data is None:
        last_data = {}

    if reply_buffer and "reply" not in last_data:
        last_data["reply"] = reply_buffer

    if pending_ui_action and not last_data.get("ui_action"):
        last_data["ui_action"] = pending_ui_action

    if progress_messages and not last_data.get("progress_messages"):
        last_data["progress_messages"] = progress_messages

    # 再保险渲染一次最终状态
    _render_thoughts()
    _render_reply(final=True)

    return last_data


def append_assistant_message(reply: str):
    st.session_state.messages.append(
        {"role": "assistant", "content": reply}
    )


def append_user_message(text: str):
    st.session_state.messages.append(
        {"role": "user", "content": text}
    )


def render_sidebar():
    st.sidebar.header("会话信息")
    st.sidebar.write(f"当前 thread_id：`{st.session_state.thread_id}`")

    if st.sidebar.button("🔄 新建会话"):
        st.session_state.thread_id = f"financial-{uuid.uuid4().hex[:8]}"
        st.session_state.messages = []
        st.session_state.last_ui_action = None
        st.session_state.last_data = None
        st.rerun()

    st.sidebar.markdown("---")
    st.sidebar.subheader("最近一次结果（调试）")

    data = st.session_state.get("last_data")
    if not data:
        st.sidebar.write("暂无数据，请先在右侧发一条消息。")
        return

    route = data.get("route")
    done = data.get("done")
    intent = data.get("current_intent")
    conf = data.get("current_intent_conf")
    ui_action = data.get("ui_action")
    progress_list = data.get("progress_messages") or []

    st.sidebar.write(f"- **route**: `{route}`")
    st.sidebar.write(f"- **done**: `{done}`")
    st.sidebar.write(f"- **intent**: `{intent}`")
    st.sidebar.write(f"- **conf**: `{conf}`")

    if ui_action:
        st.sidebar.markdown("**ui_action type：**")
        st.sidebar.code(str(ui_action.get("type")))

    if progress_list:
        st.sidebar.markdown("**本轮思考过程（progress）：**")
        for msg in progress_list:
            st.sidebar.write(f"- {msg}")

    with st.sidebar.expander("📦 查看完整返回 data", expanded=False):
        st.json(data)


def render_messages():
    """渲染历史消息"""
    for m in st.session_state.messages:
        role = "user" if m["role"] == "user" else "assistant"
        with st.chat_message(role):
            if m.get("kind") == "thoughts":
                st.markdown(m["content"], unsafe_allow_html=True)
            else:
                st.markdown(m["content"])


def handle_api_response_and_update_state(data):
    """统一处理接口返回后的状态更新"""
    if not data:
        return

    st.session_state.last_data = data
    reply = data.get("reply") or ""
    progress_list = data.get("progress_messages") or []

    # 1）先写“思考过程”气泡（浅灰小字，出现在本轮回答上方）
    if progress_list:
        html_lines = [
            "<div style='font-size:0.8rem; color:#999;'>💭 思考过程（本轮）</div>"
        ]
        for msg in progress_list:
            html_lines.append(
                f"<div style='font-size:0.8rem; color:#999;'>• {msg}</div>"
            )
        st.session_state.messages.append(
            {
                "role": "assistant",
                "content": "\n".join(html_lines),
                "kind": "thoughts",
            }
        )

    # 2）再写正式回答
    if reply:
        append_assistant_message(reply)

    # 3）更新 ui_action
    st.session_state.last_ui_action = data.get("ui_action")

    # 4）底部小字调试
    route = data.get("route")
    intent = data.get("current_intent")
    conf = data.get("current_intent_conf")
    if route or intent or conf is not None:
        meta = (
            f"route: {route or '-'} | "
            f"intent: {intent or '-'} | "
            f"conf: {conf if conf is not None else '-'}"
        )
        st.caption(f"_{meta}_")


def apply_ui_action_and_render():
    """
    渲染 ui_action（目前内置 select_company / show_product_card），
    并在用户操作后立刻回传 ui_action_feedback。
    """
    ui_action = st.session_state.last_ui_action
    if not ui_action:
        return

    a_type = ui_action.get("type")
    title = ui_action.get("title") or ""
    display = ui_action.get("display") or ""
    payload = ui_action.get("payload") or {}

    # ========== 1) 选择公司 ==========
    if a_type == "select_company":
        companies = payload.get("companies") or []
        ok = payload.get("ok", True)
        error = payload.get("error")

        with st.expander(f"🔍 {title or '请选择公司'}", expanded=True):
            if display:
                st.write(display)

            if not ok and error:
                st.warning(f"公司检索失败：{error}")

            if companies:
                st.write("点击下方按钮选择对应公司：")
                selected_company = None

                for idx, c in enumerate(companies):
                    if st.button(c, key=f"company_{idx}"):
                        selected_company = c

                if st.button("都不是 / 我想重新输入公司名称", key="company_none"):
                    selected_company = "__none__"

                if selected_company is not None:
                    if selected_company != "__none__":
                        feedback = {
                            "type": "select_company",
                            "selected_company": selected_company,
                        }
                        user_text = f"我选择的公司是：{selected_company}"
                    else:
                        feedback = {
                            "type": "select_company",
                            "selected_company": None,
                        }
                        user_text = "这些公司都不是，我想重新输入公司名称"

                    with st.chat_message("user"):
                        st.markdown(user_text)
                    append_user_message(user_text)

                    with st.chat_message("assistant"):
                        thoughts_ph = st.empty()
                        reply_ph = st.empty()
                        with st.status("企小叮正在为您确认公司信息…", expanded=False) as status:
                            data = call_chat_api(
                                text=user_text,
                                ui_action_feedback=feedback,
                                reply_placeholder=reply_ph,
                                thoughts_placeholder=thoughts_ph,
                                status_box=status,
                            )
                        handle_api_response_and_update_state(data)

                    st.rerun()
            else:
                st.info("没有候选公司，请在对话框中直接输入公司全称。")

    # ========== 2) 产品卡片 ==========
    elif a_type == "show_product_card":
        products = ui_action.get("payload") or []

        with st.expander(f"💡 {title or '为您推荐产品'}", expanded=True):
            if display:
                st.write(display)

            if not products:
                st.info("暂时没有可推荐的产品。")
                return

            for idx, prod in enumerate(products):
                bank = str(prod.get("bank", ""))
                name = str(prod.get("name", ""))
                limit = prod.get("limit")

                with st.container():
                    st.markdown(f"**{name}**  - {bank}")
                    if limit is not None:
                        st.write(f"额度上限：{limit} 元")

                    if st.button("选择该产品", key=f"product_{idx}"):
                        if limit is not None:
                            user_text = f"我想了解 {bank} 的「{name}」产品，额度 {limit} 元。"
                        else:
                            user_text = f"我想了解 {bank} 的「{name}」产品。"

                        feedback = {
                            "type": "show_product_card",
                            "selected_product": prod,
                        }

                        with st.chat_message("user"):
                            st.markdown(user_text)
                        append_user_message(user_text)

                        with st.chat_message("assistant"):
                            thoughts_ph = st.empty()
                            reply_ph = st.empty()
                            with st.status("企小叮正在为您匹配产品详情…", expanded=False) as status:
                                data = call_chat_api(
                                    text=user_text,
                                    ui_action_feedback=feedback,
                                    reply_placeholder=reply_ph,
                                    thoughts_placeholder=thoughts_ph,
                                    status_box=status,
                                )
                            handle_api_response_and_update_state(data)

                        st.rerun()


def main():
    st.set_page_config(page_title="企小叮 · 融资顾问 (SSE)", page_icon="💰")
    st.title("💰 企小叮 · 融资顾问 (SSE版)")

    init_session()
    render_sidebar()

    # 欢迎语
    if not st.session_state.messages:
        welcome = "我是企小叮，有什么可以帮您~"
        append_assistant_message(welcome)

    # 1. 历史消息
    render_messages()

    # 2. 上一轮 UI 交互组件
    apply_ui_action_and_render()

    # 3. 底部输入框
    user_input = st.chat_input("请输入你的问题...")

    if user_input:
        with st.chat_message("user"):
            st.markdown(user_input)
        append_user_message(user_input)

        with st.chat_message("assistant"):
            thoughts_ph = st.empty()  # 上面：思考过程
            reply_ph = st.empty()     # 下面：正式回答
            with st.status("思考中...", expanded=False) as status:
                data = call_chat_api(
                    text=user_input,
                    reply_placeholder=reply_ph,
                    thoughts_placeholder=thoughts_ph,
                    status_box=status,
                )
            handle_api_response_and_update_state(data)

        st.rerun()


if __name__ == "__main__":
    main()
