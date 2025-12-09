from typing import Optional, Dict, Any
from pydantic import BaseModel, Field

class GraphTaskRequest(BaseModel):
    """
    统一封装 Graph 任务所需的参数
    DTO (Data Transfer Object)
    """
    thread_id: str = Field(..., description="会话ID (sessionId)")
    
    # 消息内容
    text: Optional[str] = None
    agent_interrupt_feedback: Optional[Dict[str, Any]] = None
    
    # 用户身份与鉴权
    user_id: Optional[str] = None
    token: Optional[str] = None
    
    # 公司信息上下文
    company_name: Optional[str] = None
    company_code: Optional[str] = None
    
    # 消息追踪 (Tracing)
    input_msg_id: Optional[str] = None