import json
from typing import Dict, Optional, List, Any

from pydantic import BaseModel

from module_agent.graph.financingagent.financing_type import AgentToolResponseTypeEnum
from module_agent.graph.financingagent.tools.configuration import ConfigurationFinancingAgentType
from module_agent.graph.financingagent.tools.custom_types.company import CompanyInfo


class AgentFinancingToolResponse(BaseModel):
    type: AgentToolResponseTypeEnum
    data: Dict[str, Any]

    @classmethod
    def from_json(cls, json_str: str) -> 'AgentFinancingToolResponse':
        """从 JSON 字符串创建 CompanyInfo 实例"""
        data = json.loads(json_str)
        return cls(**data)

    @classmethod
    def from_dict(cls, data: dict) -> 'AgentFinancingToolResponse':
        """从字典创建 CompanyInfo 实例"""
        return cls(**data)

    def to_json(self) -> str:
        """将实例转换为 JSON 字符串"""
        return json.dumps(self.__dict__, ensure_ascii=False, indent=2)

    def to_dict(self) -> dict:
        """将实例转换为字典"""
        return self.__dict__


def get_tool_build_in_response(res: AgentFinancingToolResponse) -> AgentFinancingToolResponse:
    return res


def get_thinking_payload(message: Dict[str, str]) -> Dict:
    '''
    message {"message": "生成报告前我正在做一些准备工作，请稍后..."}
    '''
    return {"type": "thinking", "content": message["message"]}


def simplify_company_info(company_info: CompanyInfo) -> Dict[str, Any]:
    """
    company.ts
    简化公司信息

    Args:
        company_info: 完整的公司信息

    Returns:
        Dict[str, Any]: 简化后的公司信息
    """
    return simplify_company_info_used_by_generate_financing_report(company_info)


def simplify_company_info_used_by_generate_financing_report(company_info: CompanyInfo) -> Dict[str, Any]:
    """
    company.ts
    简化公司信息用于生成融资报告

    Args:
        company_info: 完整的公司信息

    Returns:
        Dict[str, Any]: 简化后的公司信息
    """
    # 处理知识产权信息，只保留以Count结尾的字段
    intellectual_property = {
        k: v for k, v in (company_info.intellectual_property or {}).items()
        if k.endswith('Count')
    }

    # 处理风险信息，只保留以Count结尾的字段
    manage_risk = {
        k: v for k, v in (company_info.manageRisk or {}).items()
        if k.endswith('Count')
    }

    # 处理法律案件信息，只保留以Count结尾的字段
    legal_case = {
        k: v for k, v in (company_info.legalCase or {}).items()
        if k.endswith('Count')
    }

    # 处理历史变更信息
    historical_changes = []
    for item in (company_info.historical_changes_market_position or []):
        if item.get('changeInfoList'):
            historical_changes.extend(item['changeInfoList'])

    historical_changes = [
        {
            k: v for k, v in change.items()
            if k != 'createTime'
        } | {
            'before': (change.get('contentBefore') or '')[:10],
            'after': (change.get('contentAfter') or '')[:10]
        }
        for change in historical_changes
    ]

    # 处理投标信息
    bid_info = company_info.bid_info.get('bidTotal') if company_info.bid_info else None

    # 处理基本信息，排除特定字段
    exclude_fields = ['mainBusinessChangeItems', 'mainBusinessChanges']
    basic_info = {
        k: v for k, v in (company_info.basic_info or {}).items()
        if k not in exclude_fields
    }

    # 处理工商基本信息
    business_basic_info = {
        k: v for k, v in (company_info.business_basic_info or {}).items()
        if k not in exclude_fields
    }

    # 处理主要子公司信息
    main_subsidiary_info = [
        {
            'name': item.get('name'),
            'status': item.get('regStatus')
        }
        for item in (company_info.main_subsidiary_info or [])
    ]

    # 处理股权融资信息
    equity_financing_info = {
        k: v for k, v in (company_info.equity_financing_info or {}).items()
        if k in ['round', 'financingAmount', 'valuation', 'financingDate', 'title', 'companyShortName']
    }

    # 处理信用检查信息
    credit_check_info = {
        'courtSearch': {
            'filing': len(company_info.credit_check_info.get('courtSearchInfo', {}).get('filingInformation', [])),
            'judicial': len(company_info.credit_check_info.get('courtSearchInfo', {}).get('judicialAnalysis', [])),
            'newsSentiment': len(company_info.credit_check_info.get('courtSearchInfo', {}).get('newsSentiment', []))
        },
        'executionEnforcementInfo': len(company_info.credit_check_info.get('executionEnforcementInfo', []))
    }

    # 处理高科技认证信息
    high_tech_certifications = [
        h.get('certificateType')
        for h in (company_info.high_tech_certifications or [])
        if h.get('certificateType')
    ]

    return {
        'intellectualProperty': intellectual_property,
        'manageRisk': manage_risk,
        'legalCase': legal_case,
        'historicalChangesMarketPosition': historical_changes,
        'bidInfo': bid_info,
        'basicInfo': basic_info,
        'businessBasicInfo': business_basic_info,
        'mainSubsidiaryInfo': main_subsidiary_info,
        'equityFinancingInfo': equity_financing_info,
        'creditCheckInfo': credit_check_info,
        'enterpriseInnovationScore': company_info.enterprise_innovation_score,
        'highTechCertifications': high_tech_certifications
    }
