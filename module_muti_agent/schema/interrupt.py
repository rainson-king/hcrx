from enum import Enum
from typing import Any, Dict, Optional
from pydantic import BaseModel, Field

# 1. 定义受控词表（与前端约定一致）
class InterruptType(str, Enum):
    # 交互类
    SELECT_COMPANY = "SELECT_COMPANY"      # 选择企业
    REPLACE_COMPANY = "REPLACE_COMPANY"    # 切换企业
    
    # 展示类
    SHOW_CARD = "SHOW_CARD"                # 展示推荐卡片
    SHOW_REPORT = "SHOW_REPORT"            # 展示报告
    
    # 业务操作类
    RECHARGE = "RECHARGE"                  # 充值/会员拦截
    BOOK_CONSULTANT = "BOOK_CONSULTANT"    # 预约顾问

# 2. 定义统一的 Interrupt 数据模型
class AgentInterrupt(BaseModel):
    """
    Agent 中断交互的标准结构
    """
    type: InterruptType = Field(..., description="中断类型，决定前端渲染哪个组件")
    

    isAwait: bool = Field(default=False)
    
    # 业务数据载荷，不同的 type 对应不同的 payload 结构
    payload: Dict[str, Any] = Field(default_factory=dict)
    
    class Config:
        use_enum_values = True