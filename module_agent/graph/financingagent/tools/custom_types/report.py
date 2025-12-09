from pydantic import BaseModel, Field, ConfigDict
from typing import Dict, List, Optional, Union, Any, Generic, TypeVar
from enum import Enum
from datetime import datetime
from typing_extensions import Literal
import uuid


# 枚举定义
class UpdateFinancingReportStatusEnum(int, Enum):
    """更新融资报告状态枚举"""
    FAILED = -1
    SUCCESS = 2


class CreateReportTypeEnum(int, Enum):
    """创建报告类型枚举"""
    Financing = 0  # 融资报告
    Business = 1  # 工商报告
    EnterprisePanorama = 2  # 企业全景报告
    TaxRisk = 3  # 税务风险报告-税优版
    InvestmentDueDiligence = 4  # 投资尽调报告
    EnterpriseDueDiligence = 5  # 企业尽调报告
    SupplierDueDiligence = 6  # 供应商尽调报告
    FinancingServices = 7  # 融资服务报告
    FinancialSubsidies = 8  # 财政补贴报告
    BusinessAdvisor = 9  # 经营参谋报告


class ReportAuthorizedEnum(int, Enum):
    """报告授权状态枚举"""
    未授权 = 0
    授权中 = 1
    授权成功 = 2
    数据拉取成功 = 3
    报告拉取成功 = 4
    授权失败 = -1


class CompanyTypeEnum(str, Enum):
    """公司类型枚举"""
    A = "A"  # 传统行业
    B = "B"  # 高科技行业


class InterestRateTypeEnum(str, Enum):
    """利率类型枚举"""
    年利率 = "年利率"
    月利率 = "月利率"
    日利率 = "日利率"


# 基础数据模型
class FundingAmountRange(BaseModel):
    """融资额度范围"""
    min: float = Field(..., description="最小融资额度（单位：万元）")
    max: float = Field(..., description="最大融资额度（单位：万元）")


class PolicyDocument(BaseModel):
    """政策文档"""
    name: str = Field(..., description="政策依据名称")


class MatchingPreferentialPolicy(BaseModel):
    """匹配优惠政策"""
    begin_date: str = Field(..., alias="beginDate", description="政策开始日期,格式为 yyyy-MM-dd")
    end_date: str = Field(..., alias="endDate", description="政策结束日期,格式为 yyyy-MM-dd")
    policy_type: str = Field(..., alias="policyType", description="政策类型")
    policy_object: str = Field(..., alias="policyObject", description="政策对象")
    policy_condition: str = Field(..., alias="policyCondition", description="政策条件")
    policy_support: str = Field(..., alias="policySupport", description="政策内容")
    policy_hint: str = Field(..., alias="policyHint", description="政策关键字")
    title: str = Field(..., description="政策标题")
    documents: List[PolicyDocument] = Field(..., description="政策依据")


class BankProduct(BaseModel):
    """银行产品"""
    max_loan: str = Field(..., alias="maxLoan", description="最大额度（单位：万元）")
    product_name: str = Field(..., alias="productName", description="产品名称")
    bank_name: str = Field(..., alias="bankName", description="银行名称")
    link_url: str = Field(..., alias="linkUrl", description="产品地址")
    evaluate: float = Field(..., description="预估额度（单位：万元）")
    interest_rate: str = Field(..., alias="interestRate",
                               description="产品利率范围;(年利率|月利率|日利率);返回结构: 年华利率x%起")
    interest_rate_type_name: InterestRateTypeEnum = Field(..., alias="interestRateTypeName",
                                                          description="产品利率计算方式")
    repay_period: str = Field(..., alias="repayPeriod", description="还款周期（单位：月）")
    repay_method: List[str] = Field(..., alias="repayMethod", description="还款方式")


class MatchingPreferentialPolicies(BaseModel):
    """可匹配优惠政策"""
    support_policy: List[MatchingPreferentialPolicy] = Field(..., alias="supportPolicy", description="扶持补贴政策")
    specialization_policy: List[MatchingPreferentialPolicy] = Field(..., alias="specializationPolicy",
                                                                    description="专精特新政策")
    high_tech_policy: List[MatchingPreferentialPolicy] = Field(..., alias="highTechPolicy",
                                                               description="高新技术企业政策")
    tax_policy: List[MatchingPreferentialPolicy] = Field(..., alias="taxPolicy", description="税收优惠政策")
    subsidy_amount: float = Field(..., alias="subsidyAmount",
                                  description="所有政策补贴总额（单位：万元）,要按最高优惠累加所有政策的优惠额度，尽可能高些。")


# AI 融资报告数据模型
class AIUnAuthedFinancingReport(BaseModel):
    """未授权AI融资报告"""
    funding_amount_range: FundingAmountRange = Field(..., alias="fundingAmountRange", description="融资额度范围")


class AIAuthedFinancingAmountData(BaseModel):
    """已授权AI融资金额数据"""
    company_type: CompanyTypeEnum = Field(..., alias="companyType", description="""
        如果是: 批发零售、服务业、低端制造业、农林牧渔、建筑、教育培训、采矿业、仓储物流、租赁、房地产、文化、技术服务、金融等：返回'A'。
        如果是: 高端制造业、科技（软件开发等）：返回B。""")

    # 各项评分
    business_condition_score: float = Field(..., alias="businessConditionScore", description="分数")
    financing_capability_score: float = Field(..., alias="financingCapabilityScore", description="分数")
    customer_type_score: float = Field(..., alias="customerTypeScore", description="分数")
    credit_status_score: float = Field(..., alias="creditStatusScore", description="分数")
    listed_companies_score: float = Field(..., alias="listedCompaniesScore", description="分数")
    profitability_score: float = Field(..., alias="profitabilityScore", description="分数")
    revenue_growth_score: float = Field(..., alias="revenueGrowthScore", description="分数")
    debt_to_asset_ratio_score: float = Field(..., alias="debtToAssetRatioScore", description="分数")
    income_debt_ratio_score: float = Field(..., alias="incomeDebtRatioScore", description="分数")
    cash_flow_score: float = Field(..., alias="cashFlowScore", description="分数")


class AIAuthedFinancingReport(BaseModel):
    """已授权AI融资报告"""
    corporate_history_and_evolution: str = Field(..., alias="corporateHistoryAndEvolution", description="企业历史沿革")
    qualifications_and_awards: str = Field(..., alias="qualificationsAndAwards", description="企业资质与获奖情况")

    enterprise_operation_analysis: str = Field(..., alias="enterpriseOperationAnalysis", description="企业经营分析")
    tax_finance_risk_analysis: str = Field(..., alias="taxFinanceRiskAnalysis", description="财政补贴分析")
    financial_metrics_analysis: str = Field(..., alias="financialMetricsAnalysis", description="财务指标分析")
    tax_finance_analysis: str = Field(..., alias="taxFinanceAnalysis", description="财税分析")

    financing_summary_analysis: str = Field(..., alias="financingSummaryAnalysis", description="融资结论")
    fiscal_subsidy_analysis: str = Field(..., alias="fiscalSubsidyAnalysis", description="财税风险分析")
    enterprise_panorama_intelligence_analysis: str = Field(..., alias="enterprisePanoramaIntelligenceAnalysis",
                                                           description="企业全景智能分析")
    main_business_analysis: str = Field(..., alias="mainBusinessAnalysis", description="主营业务及主导产品分析")
    market_condition_prospect_risk_analysis: str = Field(..., alias="marketConditionProspectRiskAnalysis",
                                                         description="市场状况、前景、风险分析")
    operating_cash_flow: str = Field(..., alias="operatingCashFlow", description="经营现金流")
    business_risk_analysis: str = Field(..., alias="businessRiskAnalysis", description="企业经营风险分析")

    bank_list: List[BankProduct] = Field(..., alias="bankList", description="匹配银行推荐列表")
    matching_preferential_policies: MatchingPreferentialPolicies = Field(..., alias="matchingPreferentialPolicies",
                                                                         description="可匹配优惠政策")


# 融资结论相关模型
class BaseLimitCalculation(BaseModel):
    """基础额度计算"""
    sales_amount: float = Field(..., alias="salesAmount", description="销售额")
    industry_ratio: float = Field(..., alias="industryRatio", description="行业比例")
    liabilities: float = Field(..., description="负债")
    base_limit: float = Field(..., alias="baseLimit", description="基础额度")


class SupplementaryLimitCalculation(BaseModel):
    """补充额度计算"""
    accounts_receivable_balance: float = Field(..., alias="accountsReceivableBalance", description="应收账款余额")
    fixed_assets_net_value: float = Field(..., alias="fixedAssetsNetValue", description="固定资产净值")
    supplementary_limit: float = Field(..., alias="supplementaryLimit", description="补充额度")


class CompositeScoreAdjustment(BaseModel):
    """综合评分调整"""
    financial_factors_score: float = Field(..., alias="financialFactorsScore", description="财务因素评分")
    non_financial_factors_score: float = Field(..., alias="nonFinancialFactorsScore", description="非财务因素评分")
    total_score: float = Field(..., alias="totalScore", description="总评分")
    base_sales_amount_3: float = Field(..., alias="baseSalesAmount3", description="基础销售额（3年）")


class TaxAmountLowerLimit(BaseModel):
    """纳税额下限"""
    tax_amount: float = Field(..., alias="taxAmount", description="纳税额")
    coefficient: float = Field(..., description="系数")
    tax_amount_limit: float = Field(..., alias="taxAmountLimit", description="纳税额上限")


class FinancingEvaluationDetails(BaseModel):
    """融资评估详情"""
    base_limit_calculation: BaseLimitCalculation = Field(..., alias="baseLimitCalculation", description="基础额度计算")
    supplementary_limit_calculation: SupplementaryLimitCalculation = Field(..., alias="supplementaryLimitCalculation",
                                                                           description="补充额度计算")
    composite_score_adjustment: CompositeScoreAdjustment = Field(..., alias="compositeScoreAdjustment",
                                                                 description="综合评分调整")
    tax_amount_lower_limit: TaxAmountLowerLimit = Field(..., alias="taxAmountLowerLimit", description="纳税额下限")
    final_financing_amount: float = Field(..., alias="finalFinancingAmount", description="最终融资额度")


class FinancingProductMatchResult(BaseModel):
    """融资产品匹配结果"""
    product_name: str = Field(..., alias="productName", description="产品名称")
    bank_name: str = Field(..., alias="bankName", description="银行名称")
    loan_term: str = Field(..., alias="loanTerm", description="贷款期限")
    interest_rate: str = Field(..., alias="interestRate", description="利率")
    match_degree: str = Field(..., alias="matchDegree", description="匹配度")
    maximum: str = Field(..., description="最大额度")
    estimated_amount: str = Field(..., alias="estimatedAmount", description="预估额度")


class PersonalizedAdvice(BaseModel):
    """个性化建议"""
    ad: str = Field(..., description="广告")
    bank_product_match: str = Field(..., alias="bankProductMatch", description="银行产品匹配")
    improvement_tips: str = Field(..., alias="improvementTips", description="改进建议")
    other_tips: List[str] = Field(..., alias="otherTips", description="其他建议")
    rate_promotion: str = Field(..., alias="ratePromotion", description="利率优惠")
    repayment: str = Field(..., description="还款方式")
    risk_tips: List[str] = Field(..., alias="riskTips", description="风险提示")


class FinancingConclusion(BaseModel):
    """融资结论"""
    financing_evaluation_details: FinancingEvaluationDetails = Field(..., alias="financingEvaluationDetails",
                                                                     description="融资评估详情")
    financing_product_match_result: List[FinancingProductMatchResult] = Field(..., alias="financingProductMatchResult",
                                                                              description="融资产品匹配结果")
    personalized_advice: PersonalizedAdvice = Field(..., alias="personalizedAdvice", description="个性化建议")
    final_summary_description: str = Field(..., alias="finalSummaryDescription", description="最终总结描述")


# 主报告模型
class UserInputInfo(BaseModel):
    """用户输入信息"""
    company_credit: str = Field(..., alias="company_credit", description="公司信用")


class FinancingOtherReportExtend(BaseModel):
    """其他融资报告扩展信息"""
    url: Optional[str] = None


# 泛型报告模型
T = TypeVar('T', bound=Enum)


class FinancingReport(BaseModel, Generic[T]):
    """融资报告（泛型）"""

    company_id: str = Field(..., alias="companyId", description="公司ID")
    create_time: str = Field(..., alias="createTime", description="创建时间")
    company_info: Any = Field(..., alias="companyInfo", description="公司信息")
    user_input_info: UserInputInfo = Field(..., alias="userInputInfo", description="用户输入信息")
    extend: Union[AIUnAuthedFinancingReport, AIAuthedFinancingReport] = Field(..., description="扩展信息")
    status: T = Field(..., description="报告状态")
    authorized: ReportAuthorizedEnum = Field(..., description="授权状态")
    count: Optional[int] = Field(None, description="目前仅当工商报告会有此字段")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()), description="报告ID")

    # Pydantic V2 新配置语法
    model_config = ConfigDict(
        arbitrary_types_allowed=True,
        use_enum_values=True,
        extra="forbid",
        populate_by_name=True,
        validate_assignment=True,
    )

    # 不需要重写 model_validate 和 model_dump 方法
    # Pydantic V2 会自动处理泛型类的这些方法

    # 兼容性方法（如果需要）
    def dict(self, *args, **kwargs) -> dict:
        """兼容V1的dict方法（带弃用警告）"""
        import warnings
        warnings.warn("使用model_dump()代替dict()", DeprecationWarning, stacklevel=2)
        return self.model_dump(*args, **kwargs)

    @classmethod
    def parse_obj(cls, data: Any) -> 'FinancingReport[T]':
        """兼容V1的parse_obj方法（带弃用警告）"""
        import warnings
        warnings.warn("使用model_validate()代替parse_obj()", DeprecationWarning, stacklevel=2)
        return cls.model_validate(data)

    # 实用方法
    def to_dict(self, by_alias: bool = True):
        """转换为字典，可选择是否使用别名"""
        return self.model_dump(by_alias=by_alias)

    def is_authorized(self) -> bool:
        """检查报告是否已授权"""
        return self.authorized == ReportAuthorizedEnum.授权成功

    def get_extend_type(self) -> str:
        """获取扩展信息类型"""
        extend_type = type(self.extend).__name__
        return extend_type

    @classmethod
    def create_unauthorized_report(
            cls,
            company_id: str,
            company_info: Any,
            user_input_info: UserInputInfo,
            status: T
    ) -> 'FinancingReport[T]':
        """创建未授权报告快捷方法"""
        from datetime import datetime
        return cls(
            companyId=company_id,
            createTime=datetime.now().isoformat(),
            companyInfo=company_info,
            userInputInfo=user_input_info,
            extend=AIUnAuthedFinancingReport(),
            status=status,
            authorized=ReportAuthorizedEnum.未授权
        )

    @classmethod
    def create_authorized_report(
            cls,
            company_id: str,
            company_info: Any,
            user_input_info: UserInputInfo,
            extend: AIAuthedFinancingReport,
            status: T
    ) -> 'FinancingReport[T]':
        """创建已授权报告快捷方法"""
        from datetime import datetime
        return cls(
            companyId=company_id,
            createTime=datetime.now().isoformat(),
            companyInfo=company_info,
            userInputInfo=user_input_info,
            extend=extend,
            status=status,
            authorized=ReportAuthorizedEnum.授权成功
        )

    def update_status(self, new_status: T) -> None:
        """更新报告状态"""
        self.status = new_status

    def authorize_report(self, auth_data: AIAuthedFinancingReport) -> None:
        """授权报告"""
        self.extend = auth_data
        self.authorized = ReportAuthorizedEnum.授权成功

    @classmethod
    def create_authorized_report(
            cls,
            company_id: str,
            company_info: Any,
            user_input_info: UserInputInfo,
            extend: AIAuthedFinancingReport,
            status: T
    ) -> 'FinancingReport[T]':
        """创建已授权报告快捷方法"""
        from datetime import datetime
        return cls(
            companyId=company_id,
            createTime=datetime.now().isoformat(),
            companyInfo=company_info,
            userInputInfo=user_input_info,
            extend=extend,
            status=status,
            authorized=ReportAuthorizedEnum.授权成功
        )

    def update_status(self, new_status: T) -> None:
        """更新报告状态"""
        self.status = new_status

    def authorize_report(self, auth_data: AIAuthedFinancingReport) -> None:
        """授权报告"""
        self.extend = auth_data
        self.authorized = ReportAuthorizedEnum.授权成功


# 类型别名定义
AIFinancingReport = Union[AIUnAuthedFinancingReport, AIAuthedFinancingReport]


# 使用示例
def create_sample_reports():
    """创建示例报告"""

    # 创建未授权融资报告
    unauthed_report = AIUnAuthedFinancingReport(
        fundingAmountRange=FundingAmountRange(min=100.0, max=500.0)
    )

    # 创建已授权融资报告
    authed_report = AIAuthedFinancingReport(
        corporateHistoryAndEvolution="公司成立于2010年...",
        qualificationsAndAwards="高新技术企业认证...",
        enterpriseOperationAnalysis="经营状况良好...",
        taxFinanceRiskAnalysis="财政补贴分析...",
        financialMetricsAnalysis="财务指标分析...",
        taxFinanceAnalysis="财税分析...",
        financingSummaryAnalysis="融资结论...",
        fiscalSubsidyAnalysis="财税风险分析...",
        enterprisePanoramaIntelligenceAnalysis="企业全景智能分析...",
        mainBusinessAnalysis="主营业务分析...",
        marketConditionProspectRiskAnalysis="市场前景分析...",
        operatingCashFlow="经营现金流分析...",
        businessRiskAnalysis="经营风险分析...",
        bankList=[
            BankProduct(
                maxLoan="1000",
                productName="企业经营贷",
                bankName="中国银行",
                linkUrl="https://example.com",
                evaluate=800.0,
                interestRate="年化4.5%起",
                interestRateTypeName=InterestRateTypeEnum.年利率,
                repayPeriod="12",
                repayMethod=["等额本息", "先息后本"],
            )
        ],
        matchingPreferentialPolicies=MatchingPreferentialPolicies(
            subsidyAmount=0.0,
            specializationPolicy=[],
            highTechPolicy=[],
            taxPolicy=[],
            supportPolicy=[]
        )
    )

    # 创建融资评估详情
    evaluation_details = FinancingEvaluationDetails(
        baseLimitCalculation=BaseLimitCalculation(
            salesAmount=1000.0,
            industryRatio=0.3,
            liabilities=200.0,
            baseLimit=300.0
        ),
        supplementaryLimitCalculation=SupplementaryLimitCalculation(
            accountsReceivableBalance=150.0,
            fixedAssetsNetValue=500.0,
            supplementaryLimit=100.0
        ),
        compositeScoreAdjustment=CompositeScoreAdjustment(
            financialFactorsScore=85.0,
            nonFinancialFactorsScore=90.0,
            totalScore=87.5,
            baseSalesAmount3=900.0
        ),
        taxAmountLowerLimit=TaxAmountLowerLimit(
            taxAmount=50.0,
            coefficient=0.8,
            taxAmountLimit=40.0
        ),
        finalFinancingAmount=400.0
    )

    # 创建融资结论
    financing_conclusion = FinancingConclusion(
        financingEvaluationDetails=evaluation_details,
        financingProductMatchResult=[
            FinancingProductMatchResult(
                productName="科技贷",
                bankName="招商银行",
                loanTerm="36个月",
                interestRate="4.2%",
                matchDegree="高",
                maximum="500万",
                estimatedAmount="400万"
            )
        ],
        personalizedAdvice=PersonalizedAdvice(
            ad="优质企业推荐",
            bankProductMatch="匹配度高",
            improvementTips="建议优化财务报表",
            otherTips=["加强现金流管理", "优化负债结构"],
            ratePromotion="可享受基准利率下浮10%",
            repayment="等额本息",
            riskTips=["注意市场风险", "关注政策变化"]
        ),
        finalSummaryDescription="企业资质优良，融资潜力较大"
    )

    return {
        "unauthed_report": unauthed_report,
        "authed_report": authed_report,
        "financing_conclusion": financing_conclusion
    }


# 工具函数
def validate_financing_report(data: Dict[str, Any], is_authed: bool = False) -> Union[
    AIUnAuthedFinancingReport, AIAuthedFinancingReport]:
    """验证融资报告数据"""
    if is_authed:
        return AIAuthedFinancingReport(**data)
    else:
        return AIUnAuthedFinancingReport(**data)


def create_financing_report(
        company_id: str,
        company_info: Any,
        extend_data: Dict[str, Any],
        report_type: CreateReportTypeEnum,
        is_authed: bool = False
) -> FinancingReport:
    """创建融资报告"""

    # 验证扩展数据
    extend = validate_financing_report(extend_data, is_authed)

    # 确定报告状态类型
    status_type = ReportAuthorizedEnum.授权成功 if is_authed else ReportAuthorizedEnum.未授权

    return FinancingReport(
        companyId=company_id,
        createTime=datetime.now().isoformat(),
        companyInfo=company_info,
        userInputInfo=UserInputInfo(company_credit="良好"),
        extend=extend,
        status=status_type,
        authorized=ReportAuthorizedEnum.授权成功 if is_authed else ReportAuthorizedEnum.未授权,
        count=1 if report_type == CreateReportTypeEnum.Business else None
    )


if __name__ == "__main__":
    # 示例使用
    sample_data = create_sample_reports()

    print("=== 未授权融资报告示例 ===")
    print(sample_data["unauthed_report"].json(indent=2, ensure_ascii=False))

    print("\n=== 已授权融资报告示例 ===")
    print(sample_data["authed_report"].json(indent=2, ensure_ascii=False))

    print("\n=== 融资结论示例 ===")
    print(sample_data["financing_conclusion"].json(indent=2, ensure_ascii=False))

    # 验证数据
    test_data = {
        "fundingAmountRange": {
            "min": 200.0,
            "max": 800.0
        }
    }

    try:
        validated = validate_financing_report(test_data, False)
        print("\n✅ 数据验证成功")
    except Exception as e:
        print(f"❌ 数据验证失败: {e}")
