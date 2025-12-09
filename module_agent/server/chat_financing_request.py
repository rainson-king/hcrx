from enum import Enum
from typing import Optional, Any

from pydantic import BaseModel, Field, ConfigDict
from pydantic.alias_generators import to_camel

from module_agent.server.chat_request import ChatRequest


# class ChatFinancingRequest(ChatRequest):
# class ChatFinancingRequest():
#     pass

class MessageContent(BaseModel):
    """消息内容模型"""
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True)
    type: Optional[str] = Field(default=None, description='消息类型')
    content: Optional[str] = Field(default=None, description='消息内容')
    payload: Optional[dict[str, Any]] = Field(default=None, description='命令内容')
    command: Optional[str] = Field(default=None, description='命令')


class ChatFinancingRequest(ChatRequest):
    """聊天消息模型"""
    message: MessageContent = Field(..., description="消息内容")
    agentName: str = Field(..., description="代理名称")
    createTime: str = Field(..., description="创建时间")
    id: str = Field(..., description="消息ID")
    messageType: str = Field(..., description="消息类型")
    sender: str = Field(..., description="发送者")
    sessionId: str = Field(..., description="会话ID")
    userId: str = Field(..., description="用户ID")

class CompanyRequest(ChatFinancingRequest):
    taxNumber: str = Field(..., description="纳税人识别号")
    taxName: str = Field(..., description="纳税人名称")
    category: str = Field(..., description="类别")