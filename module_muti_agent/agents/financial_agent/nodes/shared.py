from typing import Dict, Any, List, Tuple, Optional
from module_muti_agent.agents.state import AgentState
from module_muti_agent.nlu.get_valuation_num import get_num
from module_muti_agent.utils.valuation_calc import calc_amount_range
from module_muti_agent.llms.llm import llm_deepseek_0324, llm_doubao_seed

# TODO
# 1意图识别的数据
# 2.流程过长
# 3.加上api
# 标签体系


MAX_REVIEW_COUNT = 2
SLOTS = [
    "companyName",
    # "companyIndustry",
    # "moneyNeed",
    "companyDebt",
    # "legalPersonDebt",
    "mortgageableAssets",
    "urgency",
    "lastYearRevenue"
]

QUESTION_BANK: List[Tuple[str, str]] = [
    ("companyName", "请问您想融资的企业全称是什么？主要从事哪个行业呢？"),
    ("companyIndustry", "您的企业主要从事哪个行业呢？"),
    ("moneyNeed", "您这次希望的融资金额是多少呢？"),
    ("companyDebt", "企业和企业主个人的征信记录都保持良好吗？近两年有没有出现过逾期的情况？"),
    ("legalPersonDebt", "您个人的征信记录是否良好呢？"),
    ("urgency", "您的融资款项预计什么时间使用？"),
    ("mortgageableAssets", "请问您计划用于抵押的主要资产是什么？可在以下选项中选择：住宅/商铺/写字楼/工业厂房/土地/其他"),
    ("lastYearRevenue", "企业去年的营业收入大约是多少？可填写数值（支持万/亿），例如：800万、1000万。"),
]

_QMAP: Dict[str, str] = {k: v for k, v in QUESTION_BANK}

def missing_slots(slots: Dict[str, Any]) -> List[str]:
    return [k for k in SLOTS if not slots.get(k)]

def need_confirm_company(slots: Dict[str, Any]) -> bool:
    name_exists = bool(slots.get("companyName"))
    if not name_exists:
        return False
    if "companyConfirmed" not in slots:
        return True
    return slots.get("companyConfirmed") is False

def pick_next_question(slots: Dict[str, object]) -> Dict[str, str]:
    """
    返回 {'target_slot': ..., 'question': ...}
    若没有缺失，返回空 dict
    """
    miss = missing_slots(slots)
    if not miss:
        return {}
    target_slot = miss[0]
    question = _QMAP.get(target_slot, f"为继续评估，请补充 {target_slot} 相关信息。")
    # return {"target_slot": target_slot, "question": question}
    return question

def pick_top_n_questions(slots: Dict[str, object], n: int = 3) -> List[Dict[str, str]]:
    """
    一次性返回前 n 个缺失槽位的推荐问题
    形如 [{'target_slot': 'companyName', 'question': '...'}, ...]
    """
    miss = missing_slots(slots)
    result = []
    for s in miss[:n]:
        result.append({
            "target_slot": s,
            "question": _QMAP.get(s, f"为继续评估，请补充 {s} 相关信息。")
        })
    return result

async def calc_amount(state: AgentState):
     
    financial = getattr(state, "financial", {}) or {}
    slots = financial.get("slots", {})  # 不要直接 financial["slots"] 防止 KeyError
    data = await get_num(llm_doubao_seed, slots)
    res = calc_amount_range(data)

    return data, res

def check_calc_slots(state: AgentState):

    # TODO
    # 检查缺少字段

    return True