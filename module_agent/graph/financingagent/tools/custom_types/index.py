import json
from dataclasses import dataclass
from enum import Enum
from typing import Dict, List, Optional, Union, Any, Tuple

from fastapi.encoders import jsonable_encoder
from pydantic import BaseModel, Field
from datetime import datetime
import uuid


# 枚举定义
class AbortReasonEnum(str,Enum):
    """代理中止原因枚举"""
    TIMEOUT = "timeout"
    ERROR = "error"
    USER_CANCEL = "user_cancel"
    SYSTEM_ERROR = "system_error"
    POLICY_VIOLATION = "policy_violation"


class AgentStreamType(str,Enum):
    """代理流类型枚举"""
    MESSAGES = "messages"
    CUSTOM = "custom"
    UPDATES = "updates"


class AIMessageTypeEnum(str,Enum):
    """AI消息类型枚举"""
    THINKING = "thinking"
    INTERRUPT = "interrupt"


class BaseMessageTypeEnum(str,Enum):
    """基础消息类型枚举"""
    MESSAGE = "message"


class AgentMessageOuterTypeEnum(str,Enum):
    """代理消息外部类型枚举"""
    TEXT = "text"


class AgentMessageSenderEnum(str,Enum):
    """代理消息发送者枚举"""
    USER = "user"
    ASSISTANT = "ai"


# 基础数据模型
class BaseMessageChunk(BaseModel):
    """基础消息块"""
    content: str
    type: str
    additional_kwargs: Dict[str, Any] = Field(default_factory=dict)


class AgentFinancingToolNeedHumanResponse(BaseModel):
    """融资工具需要人工响应"""
    data: Dict[str, Any] = Field(default_factory=dict)


class AgentThinkingPayload(BaseModel):
    """代理思考负载"""
    content: str
    reasoning: Optional[str] = None
    metadata: Dict[str, Any] = Field(default_factory=dict)


class BaseAgentMessageDto(BaseModel):
    """基础代理消息DTO"""
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    timestamp: str = Field(default_factory=lambda: datetime.now().isoformat())
    session_id: str = Field(..., alias="sessionId")
    type: AgentMessageOuterTypeEnum = AgentMessageOuterTypeEnum.TEXT


# 代理中止原因
class AgentAbortReason(BaseModel):
    """代理中止原因"""
    type: AbortReasonEnum
    message: str


# 代理原始流类型
AgentRawStream = Union[
    Tuple[
        AgentStreamType.MESSAGES,
        Tuple[
            BaseMessageChunk,
            Dict[str, str]  # langgraph_node
        ]
    ],
    Tuple[
        AgentStreamType.CUSTOM,
        AgentThinkingPayload
    ],
    Tuple[
        AgentStreamType.UPDATES,
        Dict[
            str,
            List[Dict[str, Any]]  # __interrupt__
        ]
    ]
]


# 代理响应流消息类型
class AgentResponseStreamMessageMessage(BaseModel):
    """代理响应流消息类型 - 消息"""
    type: BaseMessageTypeEnum = BaseMessageTypeEnum.MESSAGE
    content: str
    reasoning_content: Optional[str] = Field(None, alias="reasoningContent")


class AgentResponseStreamMessageThinking(BaseModel):
    """代理响应流消息类型 - 思考"""
    type: AIMessageTypeEnum = AIMessageTypeEnum.THINKING
    content: str
    reasoning_content: Optional[str] = Field(None, alias="reasoningContent")


class AgentResponseStreamMessageInterrupt(BaseModel):
    """代理响应流消息类型 - 中断"""
    type: AIMessageTypeEnum = AIMessageTypeEnum.INTERRUPT
    content: Dict[str, Any]  # AgentFinancingToolNeedHumanResponse['data']
    reasoning_content: Optional[str] = Field(None, alias="reasoningContent")


# 代理响应流
class AgentResponseStream(BaseAgentMessageDto):
    """代理响应流"""
    sender: AgentMessageSenderEnum = AgentMessageSenderEnum.ASSISTANT
    message: Union[
        AgentResponseStreamMessageMessage,
        AgentResponseStreamMessageThinking,
        AgentResponseStreamMessageInterrupt
    ]


class AgentMessage(BaseModel):
    sender: AgentMessageSenderEnum
    messageType: AgentMessageOuterTypeEnum
    createTime: str
    id: str
    sessionId: str
    userId: str
    agentName: str

    @classmethod
    def from_json(cls, json_str: str) -> 'AgentMessage':
        """从 JSON 字符串创建实例"""
        data = json.loads(json_str)
        return cls(**data)

    @classmethod
    def from_dict(cls, data: dict) -> 'AgentMessage':
        """从字典创建实例"""
        return cls(**data)

    def to_json(self) -> str:
        return self.model_dump_json(ensure_ascii=False, indent=2)

    def to_dict(self) -> dict:
        return jsonable_encoder(self)


# 会话信息相关模型
class CompanyInfo3(BaseModel):
    """会话信息相关模型 公司信息"""
    company_code: str = Field(..., alias="companyCode")
    company_name: str = Field(..., alias="companyName")
    id: str


class HasInfo(BaseModel):
    """是否有信息"""
    has_business_report: bool = Field(..., alias="hasBusinessReport")
    has_financing_report: bool = Field(..., alias="hasFinancingReport")
    has_financing_amount: bool = Field(..., alias="hasFinancingAmount")
    has_other_report: str = Field(..., alias="hasOtherReport")


class WfqReport(BaseModel):
    """WFQ报告"""
    name: str
    url: str


class UserRelated(BaseModel):
    """用户相关"""
    report_id: Optional[str] = Field(None, alias="reportId")
    business_report_id: Optional[str] = Field(None, alias="businessReportId")
    wfq_reports: Optional[List[WfqReport]] = Field(None, alias="wfqReports")


class AgentSessionInfo(BaseModel):
    """代理会话信息"""
    session_name: Optional[str] = Field(None, alias="sessionName")
    session_id: Optional[str] = Field(None, alias="sessionId")
    company: Optional[CompanyInfo3] = None
    hasInfo: Optional[HasInfo] = Field(None, alias="hasInfo")
    userRelated: Optional[UserRelated] = Field(None, alias="userRelated")


@dataclass
class AgentSession:
    """Agent会话"""
    agentId: str
    companyId: Optional[str | None]
    createTime: str
    id: str
    sessionName: str
    updateTime: str
    userId: str
    info: Optional[AgentSessionInfo | None]

    @classmethod
    def create_new(
            cls,
            agent_id: str,
            user_id: str,
            session_name: str,
            company_id: Optional[str] = None,
            info: Optional[AgentSessionInfo] = None
    ) -> 'AgentSession':
        """创建新的会话"""
        current_time = datetime.now().isoformat()
        return cls(
            agentId=agent_id,
            companyId=company_id,
            createTime=current_time,
            id=str(uuid.uuid4()),
            sessionName=session_name,
            updateTime=current_time,
            userId=user_id,
            info=info
        )

    @classmethod
    def from_json(cls, json_str: str) -> 'AgentSession':
        """从 JSON 字符串创建 CompanyInfo 实例"""
        data = json.loads(json_str)
        return cls(**data)

    @classmethod
    def from_dict(cls, data: dict) -> 'AgentSession':
        """从字典创建 CompanyInfo 实例"""
        return cls(**data)

    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return self.__dict__

    def to_json(self) -> str:
        """转换为JSON字符串"""
        return json.dumps(self.__dict__, ensure_ascii=False, indent=2)


# 流处理器类


class AgentStreamProcessor:
    """代理流处理器"""

    @staticmethod
    def process_raw_stream(stream: AgentRawStream) -> Dict[str, Any]:
        """处理原始流数据"""
        stream_type, stream_data = stream

        if stream_type == AgentStreamType.MESSAGES:
            return AgentStreamProcessor._process_message_stream(stream_data)
        elif stream_type == AgentStreamType.CUSTOM:
            return AgentStreamProcessor._process_custom_stream(stream_data)
        elif stream_type == AgentStreamType.UPDATES:
            return AgentStreamProcessor._process_update_stream(stream_data)
        else:
            raise ValueError(f"未知的流类型: {stream_type}")

    @staticmethod
    def _process_message_stream(stream_data: Tuple[BaseMessageChunk, Dict[str, str]]) -> Dict[str, Any]:
        """处理消息流"""
        message_chunk, metadata = stream_data
        return {
            "type": "message",
            "content": message_chunk.content,
            "node": metadata.get("langgraph_node", "unknown"),
            "timestamp": datetime.now().isoformat()
        }

    @staticmethod
    def _process_custom_stream(stream_data: AgentThinkingPayload) -> Dict[str, Any]:
        """处理自定义流"""
        return {
            "type": "thinking",
            "content": stream_data.content,
            "reasoning": stream_data.reasoning,
            "metadata": stream_data.metadata,
            "timestamp": datetime.now().isoformat()
        }

    @staticmethod
    def _process_update_stream(stream_data: Dict[str, List[Dict[str, Any]]]) -> Dict[str, Any]:
        """处理更新流"""
        interrupts = stream_data.get("__interrupt__", [])
        if interrupts:
            interrupt = interrupts[0]
            return {
                "type": "interrupt",
                "value": interrupt.get("value", {}),
                "resumable": interrupt.get("resumable", False),
                "when": interrupt.get("when", "during"),
                "timestamp": datetime.now().isoformat()
            }
        return {"type": "update", "timestamp": datetime.now().isoformat()}


# 会话管理器
class AgentSessionManager:
    """代理会话管理器"""

    def __init__(self):
        self.sessions: Dict[str, AgentSession] = {}

    def create_session(
            self,
            user_id: str,
            agent_id: str,
            session_name: str,
            company_info: Optional[CompanyInfo3] = None
    ) -> AgentSession:
        """创建新会话"""
        session_id = str(uuid.uuid4())
        now = datetime.now().isoformat()

        session = AgentSession(
            id=session_id,
            agentId=agent_id,
            userId=user_id,
            sessionName=session_name,
            companyId=company_info.id if company_info else None,
            createTime=now,
            updateTime=now,
            info=AgentSessionInfo(
                sessionId=session_id,
                sessionName=session_name,
                company=company_info,
            ) if company_info else None
        )

        self.sessions[session_id] = session
        return session

    def get_session(self, session_id: str) -> Optional[AgentSession]:
        """获取会话"""
        return self.sessions.get(session_id)

    def update_session_info(
            self,
            session_id: str,
            has_info: Optional[HasInfo] = None,
            user_related: Optional[UserRelated] = None
    ) -> bool:
        """更新会话信息"""
        session = self.get_session(session_id)
        if not session:
            return False

        if not session.info:
            session.info = AgentSessionInfo()

        if has_info:
            session.info.has_info = has_info

        if user_related:
            session.info.user_related = user_related

        session.update_time = datetime.now().isoformat()
        return True

    def get_session_summary(self, session_id: str) -> Dict[str, Any]:
        """获取会话摘要"""
        session = self.get_session(session_id)
        if not session:
            return {}

        summary = {
            "session_id": session.id,
            "session_name": session.sessionName,
            "agent_id": session.agentId,
            "user_id": session.userId,
            "companyName": session.info.company.company_name if session.info and session.info.company else None,
            "has_reports": {
                "business": session.info.has_info.has_business_report if session.info and session.info.has_info else False,
                "financing": session.info.has_info.has_financing_report if session.info and session.info.has_info else False
            } if session.info and session.info.has_info else {},
            "last_updated": session.updateTime
        }

        return summary

# 响应包装类
class AgentResponse(BaseModel):
    """代理响应包装"""
    success: bool
    data: Optional[Any] = None
    message: Optional[str] = None
    code: int = 200
    stream_type: Optional[AgentStreamType] = None

    @classmethod
    def success(cls, data: Any, message: str = "成功") -> 'AgentResponse':
        """成功响应"""
        return cls(success=True, data=data, message=message)

    @classmethod
    def error(cls, message: str, code: int = 500) -> 'AgentResponse':
        """错误响应"""
        return cls(success=False, message=message, code=code)

    @classmethod
    def stream(cls, stream_data: Any, stream_type: AgentStreamType) -> 'AgentResponse':
        """流响应"""
        return cls(success=True, data=stream_data, stream_type=stream_type)

