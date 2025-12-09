import json
from dataclasses import asdict, dataclass
from enum import Enum
from typing import List, Optional, Union, Dict, Literal

@dataclass
class ContractCheck:
    risk_name: str
    risk_level: Literal["高", "中", "低"]
    risk_description: List[str]
    related_knowledge: Optional[Union[str, List[str]]] = None
    related_clauses: Optional[Union[str, List[str]]] = None
    related_templates: Optional[Union[str, List[str]]] = None


class ContractTypeEnum(str, Enum):
    """
    合同类型枚举，用于标识不同类型的合同
    """
    labor_contract = "labor_contract"                                           # 劳动合同
    independent_contractor_agreement = "independent_contractor_agreement"       # 独立承包商协议
    employee_confidentiality_agreement = "employee_confidentiality_agreement"   # 员工保密协议
    mutual_termination_agreement = "mutual_termination_agreement"               # 协议解除劳动合同
    divorce_settlement_agreement = "divorce_settlement_agreement"               # 离婚调解协议
    franchise_agreement = "franchise_agreement"                                 # 特许经营协议
    private_loan_contract = "private_loan_contract"                             # 私人借贷合同
    celebrity_endorsement_contract = "celebrity_endorsement_contract"           # 明星代言合同
    advertising_placement_contract = "advertising_placement_contract"           # 广告投放合同
    share_endorsement_contract = "share_endorsement_contract"                   # 股权质押/转让协议
    financial_leasing_purchase_contract = "financial_leasing_purchase_contract"  # 融资租赁购买合同
    shareholders_agreement = "shareholders_agreement"                           # 股东协议
    nominee_shareholding_agreement = "nominee_shareholding_agreement"           # 名义持股协议
    limited_partnership_agreement = "limited_partnership_agreement"             # 有限合伙协议
    contract_for_work_with_physical_deliverables = "contract_for_work_with_physical_deliverables"  # 实物交付工作合同
    software_contract = "software_contract"                                     # 软件开发合同
    IP_production_contract = "IP_production_contract"                           # 知识产权创作合同
    training_service_bond_agreement = "training_service_bond_agreement"         # 培训服务与违约金协议
    endorsement_contract = "endorsement_contract"                               # 广告代言合同
    software_development_contract = "software_development_contract"             # 软件技术开发合同
    sales_contract = "sales_contract"                     # 买卖合同
    loan_agreement = "loan_agreement"                     # 借款合同
    lease_agreement = "lease_agreement"                   # 租赁合同
    contract_for_work = "contract_for_work"               # 承揽合同
    construction_contract = "construction_contract"       # 建设工程合同
    transportation_contract = "transportation_contract"   # 运输合同
    bailment_agreement = "bailment_agreement"             # 保管合同
    warehousing_contract = "warehousing_contract"         # 仓储合同
    commission_agency_agreement = "commission_agency_agreement"  # 行纪合同
    intermediary_agreement = "intermediary_agreement"     # 中介合同
    property_management_agreement = "property_management_agreement"  # 物业服务合同
    factoring_agreement = "factoring_agreement"           # 保理合同
    partnership_agreement = "partnership_agreement"       # 合伙合同
    building_materials_lease_agreement = "building_materials_lease_agreement"  # 建材租赁合同
    labor_outsourcing_contract = "labor_outsourcing_contract"  # 劳务外包合同
    consulting_services_agreement = "consulting_services_agreement"  # 咨询服务合同
    construction_design_contract = "construction_design_contract"  # 建设工程设计合同
    construction_supervision_contract = "construction_supervision_contract"  # 建设工程监理合同
    technology_development_contract = "technology_development_contract"  # 技术开发合同
    building_materials_sales_contract = "building_materials_sales_contract"  # 建材买卖合同
    shareholder_capital_contribution_agreement = "shareholder_capital_contribution_agreement"  # 股东出资协议
    share_transfer_agreement = "share_transfer_agreement"  # 股权转让协议
    general_capital_contribution_agreement = "general_capital_contribution_agreement"  # 一般出资协议
    share_entrustment_agreement = "share_entrustment_agreement"  # 股权代持协议
    guarantee_contract = "guarantee_contract"             # 担保合同
    pledge_agreement = "pledge_agreement"                 # 质押合同
    mortgage_contract = "mortgage_contract"               # 抵押合同
    advertising_contract = "advertising_contract"         # 广告合同
    not_contract="not_contract"                           # 非合同
