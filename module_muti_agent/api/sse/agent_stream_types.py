# module_muti_agent/api/sse/agent_stream_types.py
from __future__ import annotations

from enum import Enum
from typing import TypedDict, Literal, Any, Optional


class AgentMessageType(str, Enum):
    END = "END"
    MESSAGE = "MESSAGE"
    THINKING = "THINKING"
    INTERRUPT = "INTERRUPT"


class AgentFinancingInterruptType(str, Enum):
    SHOW_REPORT = "SHOW_REPORT"
    SHOW_CARD = "SHOW_CARD"
    RECHARGE = "RECHARGE"
    SELECT_COMPANY = "SELECT_COMPANY"
    IS_AUTO_CONTINUE = "IS_AUTO_CONTINUE"
    REPLACE_COMPANY = "REPLACE_COMPANY"


class AgentCardType(str, Enum):
    FINANCING_CARD = "FINANCING_CARD"
    HUMAN_SERVICE_LIST_CARD = "HUMAN_SERVICE_LIST_CARD"
    SHORTCUT_CARD = "SHORTCUT_CARD"


class AgentReportType(str, Enum):
    FINANCING_REPORT = "FINANCING_REPORT"
    FINANCING_BUSINESS_REPORT = "FINANCING_BUSINESS_REPORT"
    FINANCING_OTHER_REPORT = "FINANCING_OTHER_REPORT"


class AgentInterruptContent(TypedDict, total=False):
    """
    等价于 AgentResponseStream.message.content，当 type=INTERRUPT 时：
    {
      "type": "SELECT_COMPANY" | "SHOW_CARD" | ...,
      "isAwait": true|false,
      "payload": { ... }
    }
    """
    type: str        # AgentFinancingInterruptType.value
    isAwait: bool
    payload: Any


class AgentMessageThinking(TypedDict):
    type: Literal["THINKING"]
    content: str


class AgentMessagePlain(TypedDict, total=False):
    type: Literal["MESSAGE"]
    content: str
    reasoning_content: Optional[str]


class AgentMessageInterrupt(TypedDict):
    type: Literal["INTERRUPT"]
    content: AgentInterruptContent


AgentMessage = AgentMessageThinking | AgentMessagePlain | AgentMessageInterrupt


class AgentResponseStream(TypedDict, total=False):
    sessionId: str
    agentName: str
    sender: str
    messageType: str
    createTime: str
    id: str
    userId: str
    message: AgentMessage
