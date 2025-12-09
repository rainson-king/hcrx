# === FILE: module_muti_agent/agents/state.py ===
from __future__ import annotations
from typing import Optional, List, Dict, Any, Literal, Tuple
from pydantic import BaseModel, Field, ConfigDict
from typing_extensions import TypedDict, Annotated
from langgraph.graph.message import AnyMessage, add_messages
from langchain_core.messages import BaseMessage
from module_muti_agent.schema.interrupt import AgentInterrupt

class FinancialState(TypedDict, total=False):
    slots: Dict[str, Any]
    review_count: int
    tool_call_msg: List[Any]
    amount_input: Optional[Dict[str, Any]]
    amount_result: Optional[Tuple[float, float]]
    recommend_results: List[Dict[str, Any]]

    candidate_products: List[Any]
    candidate_products_info: List[Any]
    candidate_products_info_for_llm: str
    candidate_products_names: str
    product_pre_matched: bool
    product_matched: bool
    report_generated: bool

class ReportState(TypedDict, total=False):
    """
    报告相关子状态：
    - report_type: 报告类型（例如：FINANCING_REPORT / FINANCING_BUSINESS_REPORT / FINANCING_OTHER_REPORT）
    - content: 最近一次生成的报告内容（可选）
    - generated: 是否已经生成过
    - extra: 后面如果要拆成多种结构化内容，可以继续往里加字段
    """
    report_type: Optional[str]
    content: Optional[Dict[str, Any]]
    generated: bool

class AgentState(BaseModel):

    user_id: Optional[str] = None
    token: Optional[str] = None

    # 对话 & 控制
    messages: Annotated[list[BaseMessage], add_messages] = Field(default_factory=list)
    next_question: Optional[str] = None
    done: bool = False
    route: Optional[str] = None

    agent_interrupt: Optional[AgentInterrupt] = None
    agent_interrupt_feedback: Optional[Dict[str, Any]] = None

    # 公司信息
    company_name: Optional[str] = None
    company_confirmed: Optional[bool] = None
    company_info: Optional[Dict[str, Any]] = Field(default_factory=dict)
    company_info_summary: Optional[str] = None
    company_code: Optional[str] = None
    companyEnriched: bool = False
    needCompanyEnrich: bool = False

    # 意图相关
    current_intent: Optional[str] = "无"
    current_intent_conf: Optional[float] = 0.0
    intent_substates: Dict[str, Dict[str, Any]] = Field(default_factory=dict)

    # 金融子状态
    financial: FinancialState = Field(
        default_factory=lambda: {
            "slots": {},
            "review_count": 0,
            "tool_call_msg": [],
            "amount_input": None,
            "amount_result": None,
            "recommend_results": [],
        }
    )

    report: ReportState = Field(
        default_factory=lambda: {
            "report_type": None,
        }
    )

    functional_state: Dict[str, bool] = Field(
        default_factory=lambda: {
            "human_service_shown": False,
            "change_company_shown": False
        }
    )

    model_config = ConfigDict(arbitrary_types_allowed=True)
