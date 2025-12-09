# === FILE: [agents] supervisor\nodes\change_company.py ===
import json
from typing import Dict, Any
from langchain_core.runnables import RunnableConfig
from langchain_core.messages import HumanMessage

from module_muti_agent.agents.state import AgentState
from module_muti_agent.schema.interrupt import AgentInterrupt, InterruptType
from module_muti_agent.llms.llm import llm_doubao_seed
from module_muti_agent.utils.dialog_utils import get_last_user_content

# 导入刚才定义的 prompt
from module_muti_agent.agents.supervisor.prompts.change_company import EXTRACT_COMPANY_PROMPT

async def change_company_node(state: AgentState, config: RunnableConfig) -> Dict:
    """
    处理【更换企业】意图
    逻辑：
    1. 尝试从用户最后一句提取公司名。
    2. 如果提取到了 -> 下发 IS_AUTO_CONTINUE (前端弹窗确认“是否继续查询XX公司”)
    3. 没提取到 -> 下发 REPLACE_COMPANY (前端直接进搜索页)
    """
    
    # 1. 获取用户最后一条消息
    user_text = get_last_user_content(state) or ""
    
    extracted_name = ""
    
    # 2. 调用 LLM 提取公司名
    if user_text:
        try:
            prompt = EXTRACT_COMPANY_PROMPT.format(user_text=user_text)
            # 使用轻量级模型快速提取
            response = await llm_doubao_seed.ainvoke([HumanMessage(content=prompt)])
            
            # 清洗 markdown 标记 (```json ... ```) 
            content = response.content.strip()
            if content.startswith("```"):
                content = content.split("\n", 1)[1]
                if content.endswith("```"):
                    content = content.rsplit("\n", 1)[0]
            
            data = json.loads(content)
            extracted_name = data.get("companyName", "").strip()
        except Exception as e:
            # 提取失败或 JSON 解析失败，视为未提取到
            print(f"[change_company_node] Extraction warning: {e}")
            extracted_name = ""

    # 3. 构造中断指令
    interrupt: AgentInterrupt

    if extracted_name:
        
        # 简单的文案适配，让确认框更自然
        action_verb = "查询"
        if state.current_intent in ["生成报告"]:
            action_verb = "生成"
        elif state.current_intent in ["申请类", "资格类"]:
            action_verb = "评估"

        interrupt = AgentInterrupt(
            type=InterruptType.IS_AUTO_CONTINUE, # 对应前端协议: 自动续问/确认框
            isAwait=True,                        # 需要用户确认，所以是 Await
            payload={
                "message": f"您是否继续{action_verb} **{extracted_name}** 企业的{state.current_intent or '相关业务'}吗?",
                "referenceMessage": user_text,   # 把用户原话带回去
                "companyName": extracted_name
            }
        )
    else:

        interrupt = AgentInterrupt(
            type=InterruptType.REPLACE_COMPANY,
            isAwait=True,
            payload={
                "companyName": ""
            }
        )

    return {
        "agent_interrupt": interrupt,
        "next_question": None 
    }