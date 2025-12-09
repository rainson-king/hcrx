from typing import Optional, List, Dict, Any
from dataclasses import dataclass, field
from pydantic import BaseModel, Field


@dataclass
class CompanyInfo4:
    """公司信息实体类"""
    company_code: str = Field(..., description="公司代码")
    company_name: str = Field(..., description="公司名称")
    id: str = Field(..., description="公司ID")


@dataclass
class HasInfo:
    """报告生成状态信息"""
    has_business_report: bool = Field(default=False, description="是否生成工商报告")
    has_financing_report: bool = Field(default=False, description="是否生成融资报告")
    has_financing_amount: bool = Field(default=False, description="是否生成融资金额")
    has_other_report: str = Field(default="", description="是否生成八大报告: 231")


@dataclass
class WFQReport:
    """微风企报告信息"""
    name: str = Field(..., description="报告名称")
    url: str = Field(..., description="报告URL")


@dataclass
class UserRelated:
    """用户相关内容"""
    report_id: Optional[str] = Field(default=None, description="报告ID")
    business_report_id: Optional[str] = Field(default=None, description="工商报告ID")
    wfq_reports: List[WFQReport] = Field(default=list, description="微风企报告列表")


@dataclass
class AgentSessionInfo:
    """AI代理会话信息实体类"""
    session_name: Optional[str] = Field(default=None, description="会话名称")
    session_id: Optional[str] = Field(default=None, description="会话ID")
    company: Optional[CompanyInfo4] = Field(default=None, description="公司信息")
    has_info: Optional[HasInfo] = Field(default=None, description="报告生成状态")
    user_related: Optional[UserRelated] = Field(default=None, description="用户相关内容")

    def to_dict(self) -> Dict[str, Any]:
        """转换为字典格式"""
        return {
            "sessionName": self.session_name,
            "sessionId": self.session_id,
            "company": {
                "companyCode": self.company.company_code,
                "companyName": self.company.company_name,
                "id": self.company.id
            } if self.company else None,
            "hasInfo": {
                "hasBusinessReport": self.has_info.has_business_report,
                "hasFinancingReport": self.has_info.has_financing_report,
                "hasFinancingAmount": self.has_info.has_financing_amount,
                "hasOtherReport": self.has_info.has_other_report
            } if self.has_info else None,
            "userRelated": {
                "reportId": self.user_related.report_id,
                "businessReportId": self.user_related.business_report_id,
                "wfqReports": [
                    {"name": report.name, "url": report.url}
                    for report in self.user_related.wfq_reports
                ]
            } if self.user_related else None
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'AgentSessionInfo':
        """从字典创建实例"""
        company = None
        if data.get("company"):
            company_data = data["company"]
            company = CompanyInfo4(
                company_code=company_data["companyCode"],
                company_name=company_data["companyName"],
                id=company_data["id"]
            )

        has_info = None
        if data.get("hasInfo"):
            has_info_data = data["hasInfo"]
            has_info = HasInfo(
                has_business_report=has_info_data.get("hasBusinessReport", False),
                has_financing_report=has_info_data.get("hasFinancingReport", False),
                has_financing_amount=has_info_data.get("hasFinancingAmount", False),
                has_other_report=has_info_data.get("hasOtherReport", "")
            )

        user_related = None
        if data.get("userRelated"):
            user_data = data["userRelated"]
            user_related = UserRelated(
                report_id=user_data.get("reportId"),
                business_report_id=user_data.get("businessReportId"),
                wfq_reports=[
                    WFQReport(name=report["name"], url=report["url"])
                    for report in user_data.get("wfqReports", [])
                ]
            )

        return cls(
            session_name=data.get("sessionName"),
            session_id=data.get("sessionId"),
            company=company,
            has_info=has_info,
            user_related=user_related
        )
