from typing import Literal, List

from pydantic import BaseModel, Field


class FinancingAmountParams(BaseModel):
    """融资额度计算选项"""
    companyType: str = Field(default="A",
                             description="A: 批发零售、服务业、低端制造业、农林牧渔、建筑、教育培训、采矿业、仓储物流、租赁、房地产、文化、技术服务、金融等：, B: 高端制造业、科技（软件开发等）")
    businessConditionScore: float = Field(default=0.0,  le=35.0,description="经营情况（35分）：根据企业持续经营年限评分-分数")
    financingCapabilityScore: float = Field(default=0.0, le=6.0,description="融资能力（6分）：根据企业融资记录和能力评分-分数")
    customerTypeScore: float = Field(default=0.0,le=5.0, description="客户类型（5分）：根据主要客户质量和合作年限评分-分数")
    creditStatusScore: float = Field(default=0.0,le=10.0, description="信用状况（10分）：根据企业信用记录和银行融资记录评分-分数")
    listedCompaniesScore: float = Field(default=0.0,le=8.0,
                                        description="名单企业（8分）：根据企业是否纳入专精特新、高新企业等名单评分-分数")
    profitabilityScore: float = Field(default=0.0, le=16.0,description="盈利能力（16分）：根据企业净利润和盈利情况评分-分数")
    revenueGrowthScore: float = Field(default=0.0,le=10.0, description="营收增幅（10分）：根据企业营收增长情况评分-分数")
    debtToAssetRatioScore: float = Field(default=0.0,le=8.0, description="资产负债率（8分）：根据企业资产负债率评分-分数")
    incomeDebtRatioScore: float = Field(default=0.0,le=8.0, description="收入负债比（8分）：根据企业销售收入与负债比评分-分数")
    cashFlowScore: float = Field(default=0.0, le=7.0,description="现金流（7分）：根据企业现金流量情况评分-分数" )

    # 新增的业务数据字段
    invoice_amount: float = Field(default=0.0, ge=0, description="近12个月开票总金额")
    cash_flow_amount: float = Field(default=0.0, ge=0, description="近6个月销售金额月均值")
    mainBusinessChangeItems: bool = Field(default=False, description="主营业务变更项")
    judicialAnalysisCount: int = Field(default=0, ge=0, description="法律诉讼分析数量")
    tax_amount: float = Field(default=0.0, ge=0, description="近12月纳税总额(元)")
    taxRating: Literal["A", "B", "M", "C", "D"] = Field(default="M", description="税级: A B M C D")
    businessTags: List[str] = Field(default_factory=list, description="专精特新标签信息")


class TagsInfo(BaseModel):
    """专精特新标签信息"""
    tags: List[str] = Field(default_factory=list, description="专精特新标签信息")
