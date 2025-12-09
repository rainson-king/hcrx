from typing import List, Dict

from module_agent.graph.financingagent.tools.custom_types.report_model import FinancingAmountOptions
from module_muti_agent.entity.app_toolsfun_do import FinancingAmountParams, TagsInfo
from module_muti_agent.tools.financingCalculations import ToolsFun


class ToolFunService:

    @classmethod
    def base_financing_calculations(cls, options: TagsInfo) -> List[float]:
        return ToolsFun.base_financing_calculations(options.tags)

    @classmethod
    def detailed_financing_calculationsNew(cls, options: FinancingAmountParams) -> Dict[str, float]:
        finacing = FinancingAmountOptions()
        finacing.companyType = options.companyType
        finacing.businessConditionScore = options.businessConditionScore
        finacing.financingCapabilityScore = options.financingCapabilityScore
        finacing.customerTypeScore = options.customerTypeScore
        finacing.creditStatusScore = options.creditStatusScore
        finacing.listedCompaniesScore = options.listedCompaniesScore
        finacing.profitabilityScore = options.profitabilityScore
        finacing.revenueGrowthScore = options.revenueGrowthScore
        finacing.debtToAssetRatioScore = options.debtToAssetRatioScore
        finacing.incomeDebtRatioScore = options.incomeDebtRatioScore
        finacing.cashFlowScore = options.cashFlowScore
        return ToolsFun.detailed_financing_calculationsNew(finacing,
                                                           options.invoice_amount,
                                                           options.cash_flow_amount,
                                                           options.mainBusinessChangeItems,
                                                           options.judicialAnalysisCount,
                                                           options.tax_amount,
                                                           options.taxRating,
                                                           options.businessTags)
