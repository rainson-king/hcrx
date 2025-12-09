from typing import Dict, List, Optional, Any, Union
from dataclasses import dataclass, fields
from enum import Enum
import json
from langchain_core.messages import (
    AIMessage,
    AIMessageChunk,
    BaseMessage,
    HumanMessage,
    SystemMessage,
    ToolMessage,
    RemoveMessage
)
from langchain_core.tools import StructuredTool
from langchain_core.runnables import RunnableConfig
from langgraph.graph import MessagesState
# from langgraph.graph import StateGraph, Command, END, START
# from langgraph.checkpoint import BaseCheckpointSaver
from pydantic import BaseModel, Field
import logging


class FinancingModelType(str, Enum):
    NORMAL = "Normal"
    DEEP_THINK = "DeepThink"

class AgentToolResponseTypeEnum(int, Enum):
    NEED_HUMAN = 0
    NORMAL = 1


class Message(BaseModel):
    type: str  # 必需的字段
    content: str
    role: str


class GenerateAgentReportTypeEnum(str, Enum):
    # 融资可行性分析报告 授权的数据
    FinancingAuth = 'FinancingAuth'
    # 融资可行性分析报告 非授权的数据
    FinancingUnauth = 'FinancingUnauth'
    # 工商报告
    FinancingBusiness = 'FinancingBusiness'
    # 工商报告 中 经营风险 报告 卡片上方
    FinancingBusinessRisk = 'FinancingBusinessRisk'
    # 工商报告 的 分析摘要 跟随 工商报告生成的
    FinancingBusinessAnalysisSummary = 'FinancingBusinessAnalysisSummary'
    # 融AI的 其他报告(八大报告)
    FinancingOtherReport = 'FinancingOtherReport'


class StateFinancingAgent(MessagesState):
    modelType: FinancingModelType
    webSearch: bool
    interruptIndex: int
    interruptData: Optional[Dict]
    input_data: Optional[Dict]

    # locale: str = "en-US"
    # observations: list[str] = []
    # # resources: list[Resource] = []
    # plan_iterations: int = 0
    # # current_plan: Plan | str = None
    # prompt_report: str = ""
    # reflection_report: str = ""
    # reflection_message: list = []
    # final_report: str = ""
    # document_type: str = ''
    # document_requirements: str = ''
    # user_requirement: str = ""
    # auto_accepted_plan: bool = False
    # enable_background_investigation: bool = True
    # background_investigation_results: str = None
    # deep_research: bool = True
    # deep_search: bool = False
    # network_query: bool = False
    # document_id: str = "",
    # document_version_id: str = ""
    # document_name: str = ""
    # review_degree: str = "均势"
    # review_stance: str = "中立"
    # service_error: str = ""
    # document_all_contract: str = ""

