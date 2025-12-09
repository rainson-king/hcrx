# -*- coding: utf-8 -*-
from typing import Dict, List, Optional, Callable, Any
# from typing import TypedDict
from typing_extensions import TypedDict
from dataclasses import dataclass, field

from langgraph.graph import StateGraph


class ConfigurationFinancingAgentState(TypedDict):
    # 公司名称
    companyName: str
    # 税号
    uscc: str
    thread_id: str
    userToken: str
    reportId: str
    wfqReports: List[Dict[str, str]]  # List of {"name": string, "url": string}
    customCallbacks: List[Callable[..., Any]]

    # 添加辅助方法，使 TypedDict 可以像 dataclass 一样使用点号访问属性
    def get(self, key: str, default=None):
        return super().get(key, default)

    # 添加属性访问方法
    def __getattr__(self, name):
        if name in self:
            return self[name]
        raise AttributeError(f"'{self.__class__.__name__}' object has no attribute '{name}'")


@dataclass
class HasInfo:
    # 是否生成工商报告
    hasBusinessReport: bool
    # 是否生成融资报告
    hasFinancingReport: bool
    # 是否生成融资金额
    hasFinancingAmount: bool
    # 是否生成八大报告: 231
    hasOtherReport: str


@dataclass
class UserInfo:
    id: str
    user_name: str
    phonenumber: str
    open_id: str
    avatar: str
    vip_expire_time: str
    status: str
    # 是否付费用户,0:否,1:是
    vip_user: int
    invite_count: int  # 邀请新人数
    # 可用融资生成报告的次数
    report_count: int
    # 可用融资生成报告的次数
    business_report_count: int
    # 八大报告的次数
    other_report_count: int


@dataclass
class ConfigurationFinancingAgentType:
    """融资代理配置类型"""
    # 配置信息
    configurable: Optional[ConfigurationFinancingAgentState] = None
    # configurable: Any

    def get_company_name(self) -> str:
        """获取公司名称，确保总是返回有效值"""
        if self.configurable is None:
            return ""
        return self.configurable.get("companyName", "")

    def get_uscc(self) -> str:
        """获取税号，确保总是返回有效值"""
        if self.configurable is None:
            return ""
        return self.configurable.get("uscc", "")

    def get_thread_id(self) -> str:
        """获取线程ID，确保总是返回有效值"""
        if self.configurable is None:
            return ""
        return self.configurable.get("thread_id", "")

    def get_user_token(self) -> str:
        """获取用户令牌，确保总是返回有效值"""
        if self.configurable is None:
            return ""
        return self.configurable.get("userToken", "")

    def get_report_id(self) -> str:
        """获取报告ID，确保总是返回有效值"""
        if self.configurable is None:
            return ""
        return self.configurable.get("reportId", "")

    def get_wfq_reports(self) -> List[Dict[str, str]]:
        """获取WFQ报告列表，确保总是返回有效值"""
        if self.configurable is None:
            return []
        return self.configurable.get("wfqReports", [])

    def get_custom_callbacks(self) -> List[Callable[..., Any]]:
        """获取自定义回调列表，确保总是返回有效值"""
        if self.configurable is None:
            return []
        return self.configurable.get("customCallbacks", [])
    # 是否有信息
    hasInfo: Optional[HasInfo] = None
    # 用户信息
    userInfo: Optional[UserInfo] = None
    # 运行名称
    run_name: Optional[str] = None
    # 标签
    tags: Optional[List[str]] = None
    # 元数据
    metadata: Optional[Dict[str, Any]] = None
    # 回调
    callbacks: Optional[List[Any]] = None
    # 运行ID
    run_id: Optional[str] = None
    # 递归限制
    recursion_limit: Optional[int] = None
    # 最大并发数
    max_concurrency: Optional[int] = None
    # 超时时间(毫秒)
    timeout: Optional[int] = None
    # 中止信号
    signal: Optional[Any] = None
    # 存储
    store: Optional[Any] = None
    # 写入器
    writer: Optional[Callable[[Any], None]] = None

    # def __post_init__(self):
    #     """初始化后处理，确保configurable不为None"""
    #     if self.configurable is None:
    #         # 使用 TypedDict 的方式初始化
    #         self.configurable = ConfigurationFinancingAgentState({
    #             "companyName": "",
    #             "uscc": "",
    #             "thread_id": "",
    #             "userToken": "",
    #             "reportId": "",
    #             "wfqReports": [],
    #             "customCallbacks": []
    #         })


# 创建配置模式
ConfigurationFinancingAgentSchema = ConfigurationFinancingAgentState

