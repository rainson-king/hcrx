# -*- coding: utf-8 -*-
"""
单独调试 financial_agent 子图，从内部节点 'collect' 开始跑。
状态已根据提供的日志还原到：Bot 刚问完征信情况。
"""

from __future__ import annotations

import asyncio
from contextlib import asynccontextmanager
from typing import Any, Dict

from langchain_core.messages import HumanMessage, AIMessage

# 注意：请确保路径正确指向你的代码库
from module_muti_agent.agents.state import AgentState
from module_muti_agent.agents.financial_agent.builder import (
    build_graph_with_postgres as build_financial_graph,
)


# ========== 1. 用 financial 子图 构建 app ========== #

@asynccontextmanager
async def _financial_app():
    async with build_financial_graph() as app:
        yield app


# ========== 2. 工具函数 ========== #

def get_next_question(s: Any) -> str:
    if isinstance(s, dict):
        return (s.get("next_question") or "") or ""
    return (getattr(s, "next_question", "") or "") or ""


def get_last_ai_content(s: Any) -> str:
    if isinstance(s, dict):
        msgs = s.get("messages", [])
    else:
        msgs = getattr(s, "messages", [])

    for m in reversed(msgs or []):
        if isinstance(m, AIMessage):
            return m.content
    return ""


# ========== 3. 配置：从哪个节点开始 + 初始 AgentState ========== #

DEBUG_THREAD_ID = "debug-financial-credit-check-001"
START_NODE = "collect"

# 根据你的日志还原的状态
SEED_STATE: Dict[str, Any] = {
    "messages": [
        HumanMessage(content='我要融资', id='71d1dbde-a829-48a4-acc0-b05bd50f3542'),
        AIMessage(content='好的，咱们先确认下企业信息吧。您公司全称叫什么？主要做哪个行业的业务呢？', id='run--da321bc4-6786-42d9-8e22-77e1f6d71544-0'),
        HumanMessage(content='华城瑞讯', id='eaf8c764-d1e9-464d-b0a5-16e5e3e5662d'),
        AIMessage(content='我们为您找到以下可能匹配的企业，请在列表中点选对应的一家：', id='9f493b5c-ea4b-40ac-a0d7-7b63d3f641f3'),
        HumanMessage(content='华城瑞讯（北京）企业管理服务有限公司', id='e494df34-dcdf-4333-8e54-dd9fa66e2295'),
        AIMessage(content='明白，咱们先确认下企业征信情况。公司和法人近两年的征信记录都保持良好吗？有没有出现过逾期？', id='run--339b33d6-92aa-4cb8-a9ad-63c6ca00b9c1-0')
    ],
    
    "next_question": "明白，咱们先确认下企业征信情况。公司和法人近两年的征信记录都保持良好吗？有没有出现过逾期？",
    "done": False,
    "route": "collect",
    
    # UI Action 状态保留，虽然控制台里看不到 UI，但逻辑上需要保持一致
    "ui_action": {
        'type': 'select_company', 
        'title': '请选择您的企业', 
        'display': 'icons', 
        'payload': {'ok': True, 'status_code': 200, 'error': None, 'companies': ['华城瑞讯（北京）企业管理服务有限公司', '华城瑞讯（北京）信息科技有限公司', '华城云腾（北京）机器人智能科技有限公司']}
    },
    "ui_action_feedback": None,

    "company_info": {
        'name': '华城瑞讯（北京）信息科技有限公司', 
        'id': 3091273486, 
        'creditCode': '91110117MA00HC854L', 
        'regNumber': '110117023989563', 
        'regStatus': '存续', 
        'regCapital': '1000万人民币', 
        'regCapitalCurrency': '人民币', 
        'actualCapital': '50万人民币', 
        'actualCapitalCurrency': '人民币', 
        'percentileScore': 7332, 
        'staffNumRange': '小于50人', 
        'socialStaffNum': 1, 
        'industry': '软件和信息技术服务业', 
        'isMicroEnt': 1, 
        'businessScope': '一般项目：技术服务、技术 开发、技术咨询、技术交流、技术转让、技术推广；软件销售；互联网销售（除销售需要许可的商品）；人工智能双创服务平台；人 工智能基础软件开发；人工智能应用软件开发；人工智能理论与算法软件开发；非居住房地产租赁；区块链技术相关软件和服务；信 息咨询服务（不含许可类信息咨询服务）；文化娱乐经纪人服务；会议及展览服务；税务服务；信息技术咨询服务；软件外包服务； 社会经济咨询服务；软件开发；数字文化创意软件开发；网络与信息安全软件开发；组织文化艺术交流活动；企业管理；计算机软硬 件及辅助设备零售；计算机软硬件及辅助设备批发；工艺美术品及收藏品零售（象牙及其制品除外）。（除依法须经批准的项目外， 凭营业执照依法自主开展经营活动）许可项目：互联网信息服务；互联网新闻信息服务；演出经纪；文物销售；广播电视节目制作经 营。（依法须经批准的项目，经相关部门批准后方可开展经营活动，具体经营项目以相关部门批准文件或许可证件为准）（不得从事 国家和本市产业政策禁止和限制类项目的经营活动。）', 
        'estiblishTime': 1503331200000, 
        'industryBig': '软件和信息技术服务业', 
        'industryMiddle': '其他信息技术服务业', 
        'industrySmall': '其他未列明信息技术服务业', 
        'tagsAll': ['存续', '曾用名', '小微企业']
    },
    
    "company_info_summary": "企业名称：华城瑞讯（北京）信息科技有限公司，当前状态：存续，所属行业：软件和信息技术服务业。 注册资本：1000万人民币...", # (摘要已简化，逻辑上不影响后续)
    "companyEnriched": True,
    "needCompanyEnrich": False,
    "current_intent": "申请类",
    "current_intent_conf": 0.95,
    
    "intent_substates": {
        'supervisor_intent': {
            'new_intent': '申请类', 
            'confidence': 0.95, 
            'should_switch': False, 
            'source': 'llm', 
            'final_intent': '申请类'
        }
    },

    # Financial 状态：注意这里还没有 debt/revenue 等 slot，等待用户回答
    "financial": {
        'slots': {
            'userCooperation': True, 
            'urgency_state': False, 
            'companyName': '华城瑞讯（北京）信息科技有限公司', 
            'companyConfirmed': True, 
            'companyIndustry': '软件和信息技术服务业', 
            'companyEnriched': True
            # 此时还没有 companyDebt, urgency 等，等待这一轮对话提取
        }, 
        'review_count': 0, 
        'tool_call_msg': [], 
        'amount_input': None, 
        'amount_result': None, 
        'recommend_results': [], 
        # candidate_products 列表太长，此处省略，逻辑上不影响 collect 节点
        'candidate_products': [] 
    }
}


async def _ensure_seed_state(app):
    """初始化状态"""
    cfg = {"configurable": {"thread_id": DEBUG_THREAD_ID}}
    snap = await app.aget_state(cfg)
    values = getattr(snap, "values", {}) if snap else {}

    if values:
        print(f"[DEBUG] thread {DEBUG_THREAD_ID} 已有 state，使用现有状态继续...")
        return cfg

    print(f"[DEBUG] thread {DEBUG_THREAD_ID} 无 state，正在注入 SEED_STATE...")
    await app.aupdate_state(
        cfg,
        values=SEED_STATE,
        as_node=START_NODE, 
    )
    print("[DEBUG] 注入完成。")
    return cfg


# ========== 4. 交互主循环 ========== #

async def main():
    async with _financial_app() as app:
        cfg = await _ensure_seed_state(app)

        # 打印最后一条 AI 消息，提示用户当前进度
        last_ai = SEED_STATE["messages"][-1].content
        print(f"\n[Bot State]: {last_ai}")
        print("-" * 50)
        print("提示: Bot 正在问征信，请输入回答（例如：征信良好/没有逾期）")
        print("-" * 50)

        while True:
            try:
                text = await asyncio.to_thread(input, "You: ")
            except (EOFError, KeyboardInterrupt):
                print("\n(已退出)")
                break

            if not text or text.strip().lower() in {"exit", "quit"}:
                print("Bye!")
                break

            # 发送用户输入，图会从 collect 节点开始处理
            delta = {"messages": [HumanMessage(content=text)]}
            state = await app.ainvoke(delta, config=cfg)

            print("\n" + "=" * 80)
            print("[DEBUG FULL STATE]:")
            print(state)          # 会把所有 key / 嵌套 dict 都打印出来
            print("=" * 80 + "\n")

            # 打印结果
            bot_msg = get_last_ai_content(state)
            next_q = get_next_question(state)
            
            print(f"BOT: {bot_msg}")
            
            # 调试用：查看 slot 是否提取成功
            fin_state = state.get("financial", {}) if isinstance(state, dict) else getattr(state, "financial", {})
            slots = fin_state.get("slots", {})
            print(f"\n[DEBUG Slots]: 征信(Debt):{slots.get('companyDebt')} | 抵押(Asset):{slots.get('mortgageableAssets')} | 营收(Rev):{slots.get('lastYearRevenue')}")
            print(f"[DEBUG Next Q]: {next_q}\n")


if __name__ == "__main__":
    try:
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
    except Exception:
        pass
    asyncio.run(main())