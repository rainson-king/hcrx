from typing import Optional, List, Dict, Any, Union
from pydantic import BaseModel, Field


class ShareHolderItem(BaseModel):
    shareHolder: Optional[Any] = Field(default=None, description="股东名称")
    percentage: Optional[Any] = Field(default=None, description="持股比例")


class ChangeInfoItem(BaseModel):
    changeItem: Optional[Any] = Field(default=None, description="变更项目")
    createTime: Optional[Any] = Field(default=None, description="创建时间")
    contentBefore: Optional[Any] = Field(default=None, description="变更前内容")
    contentAfter: Optional[Any] = Field(default=None, description="变更后内容")
    changeTime: Optional[Any] = Field(default=None, description="变更时间")


class CompanyFinancingItem(BaseModel):
    type: Optional[Any] = Field(default=None, description="负债类型")
    name: Optional[Any] = Field(default=None, description="贷款的名称")
    institution: Optional[Any] = Field(default=None, description="机构")
    creditLimit: Optional[Any] = Field(default=None, description="授信额度")
    balanceAmount: Optional[Any] = Field(default=None, description="余额")
    businessType: Optional[Any] = Field(default=None, description="业务类型")
    releaseDate: Optional[Any] = Field(default=None, description="发放日期")
    currentStatus: Optional[Any] = Field(default=None, description="当前状态")


class CreditReportItem(BaseModel):
    companyFinancingCreditSchemeConclusion: Optional[List[CompanyFinancingItem]] = Field(default=None,
                                                                                         description="公司征信情况")
    personFinancingCreditSchemeConclusion: Optional[List[CompanyFinancingItem]] = Field(default=None,
                                                                                        description="个人征信情况")


class ChangeInformationItem(BaseModel):
    changeTotal: Optional[Any] = Field(default=None, description="变更总数")
    changeInfoList: Optional[List[ChangeInfoItem]] = Field(default=None, description="变更信息列表")


class MainChangeInformationItem(BaseModel):
    changeTotal: Optional[Any] = Field(default=None, description="变更总数")
    changeInfoList: Optional[List[ChangeInfoItem]] = Field(default=None, description="变更信息列表")


class TwoInfo(BaseModel):
    one: Optional[Any] = Field(default=0, description="近一年纳税")
    tow: Optional[Any] = Field(default=0, description="近二年纳税")


class BasicInfoModel(BaseModel):
    companyName: Optional[Any] = Field(default=None, description="公司名称")
    establishmentDate: Optional[Any] = Field(default=None, description="成立日期(精度到年)")
    registeredCapital: Optional[Any] = Field(default=None, description="注册资本（万元）")
    paidInCapital: Optional[Any] = Field(default=None, description="实缴资本（万元）")
    legalRepresentative: Optional[Any] = Field(default=None, description="法定代表人")
    shareHolders: Optional[List[ShareHolderItem]] = Field(default=None, description="股东及占比")
    registeredAddress: Optional[Any] = Field(default=None, description="公司注册地")
    mainBusiness: Optional[Any] = Field(default=None, description="主营业务")
    businessLicenseExpiry: Optional[Any] = Field(default=None, description="营业执照到期日")
    registrationAddress: Optional[Any] = Field(default=None, description="注册地址")
    annualInspectionDate: Optional[Any] = Field(default=None, description="工商年检日期")
    businessScope: Optional[Any] = Field(default=None, description="注册经营范围")
    actualMainBusiness: Optional[Any] = Field(default=None, description="实际主营业务")
    mainBusinessPeriod: Optional[Any] = Field(default=None, description="主营业务经营期限")
    mainBusinessChanges: Optional[Any] = Field(default=None, description="主营业务变更次数")
    mainBusinessChangeItems: Optional[List[MainChangeInformationItem]] = Field(default=None,
                                                                               description="主营业务变更项目")
    financialManager: Optional[Any] = Field(default=None, description="财务负责人")  # 新增字段
    revenueLastTwoYears: Optional[TwoInfo] = Field(default=None, description="近2年纳税收入（万元）")
    yearsOfTaxation: Optional[Any] = Field(default=None, description="纳税年限")
    taxPayable: Optional[Any] = Field(default=None, description="纳税收入")
    actualControllerPerson: Optional[Any] = Field(default=None, description="实际控制人")  # 新增字段
    actualManager: Optional[List] = Field(default=[], description="最终管理人")  # 新增字段
    industryQualifications: Optional[List[Any]] = Field(default=[], description="行业资质")  # 新增字段
    listingStatus: Optional[Any] = Field(default=None, description="上市状态")  # 新增字段


class SubsidiaryInfoItem(BaseModel):
    alias: Optional[Any] = Field(None, description="简称")
    estiblishTime: Optional[Any] = Field(None, description="成立日期")
    regStatus: Optional[Any] = Field(None, description="经营状态")
    legalPersonName: Optional[Any] = Field(None, description="法定代表人")
    category: Optional[Any] = Field(None, description="行业")
    regCapital: Optional[Any] = Field(None, description="注册资本")
    name: Optional[Any] = Field(None, description="名称")


class JuTiProductYewuInfo(BaseModel):
    las12mSalAmtInclTaxRank2Gdsnm: Optional[Any] = Field(default=None, description="近12个月销售金额rank2商品名称")


class NewsItems(BaseModel):
    title: Optional[Any] = Field(default=None, description="新闻标题")
    url: Optional[Any] = Field(default=None, description="新闻链接")


class EquityFinancingItem(BaseModel):
    round: Optional[Any] = Field(None, description="融资轮次")
    financingAmount: Optional[Any] = Field(None, description="融资金额，单位：人民币")
    valuation: Optional[Any] = Field(None, description="估值，单位：人民币")
    financingDate: Optional[Any] = Field(None, description="融资时间")
    title: Optional[Any] = Field(None, description="融资新闻标题")
    url: Optional[Any] = Field(None, description="融资链接")
    companyShortName: Optional[Any] = Field(None, description="公司简称")


class SupplierInfoItem(BaseModel):
    supplierName: Optional[Any] = Field(default=None, description="上游供应商名称")
    cooperationYears: Optional[Any] = Field(default=None, description="合作年限")
    settlementPeriod: Optional[Any] = Field(default=None, description="结算账期")
    supplyProducts: Optional[Any] = Field(default=None, description="供应产品")
    lastYearSupplyNums: Optional[Any] = Field(default=None, description="上年供货量")
    proportion: Optional[Any] = Field(default=None, description="占比")
    futureCooperationDirections: Optional[Any] = Field(default=None, description="未来合作方向")
    isRelation: Optional[Any] = Field(default=None, description="是否关联企业")
    totalAmount: Optional[Any] = Field(default=None, description="合计金额")


class CustomerInfoItem(BaseModel):
    customerName: Optional[Any] = Field(default=None, description="下游销售商名称")
    cooperationYears: Optional[Any] = Field(default=None, description="合作年限")
    settlementPeriod: Optional[Any] = Field(default=None, description="结算账期")
    salesProducts: Optional[Any] = Field(default=None, description="销售产品")
    lastYearSaleNums: Optional[Any] = Field(default=None, description="上年销售量")
    proportion: Optional[Any] = Field(default=None, description="占比")
    futureCooperationDirections: Optional[Any] = Field(default=None, description="未来合作方向")
    isRelation: Optional[Any] = Field(default=None, description="是否关联企业")
    totalAmount: Optional[Any] = Field(default=None, description="合计金额")


class CashFinancialItem(BaseModel):
    financingCashFlow: Optional[Any] = Field(default=None, description="近6个月货币资金销售比")
    netCashFlowChange: Optional[Any] = Field(default=None, description="近6个月货币资金均值")
    totalInputRevenue: Optional[Any] = Field(default=None, description=" 近6个月销售金额月均值")
    taxPrev6mthsInputTaxYoyGrowthrt: Optional[Any] = Field(default=None, description="近6个月进项金额合计同比(%)")
    taxPrev6mthsVatPayableYoyGrowthrt: Optional[Any] = Field(default=None, description="近6个月应纳增值税同比(%)")


class CashFlowItem(BaseModel):
    cashTotalMoney: Optional[Any] = Field(default=None, description="近6个月主营业务收入")
    cashFinancialIndicatorsAnalysis: Optional[List[CashFinancialItem]] = Field(default=None, description=" 近半年分析")


class InvoiceHistoryItem(BaseModel):
    las12mCusValInvAmtExcTax: Optional[Any] = Field(default=None, description="近12个月客户有效开票不含税金额")
    las12mCusValInvFolio: Optional[Any] = Field(default=None, description="近12个月客户有效开票张数 ")


class TaxPaymentHistoryItem(BaseModel):
    las12mTaxInc: Optional[Any] = Field(default=None, description="近12个月的纳税")
    lasYIntCov: Optional[Any] = Field(default=None, description="去年利息保障倍数")
    las3yEquRatList: Optional[Any] = Field(default=None, description="近三年产权比率列表（%) ")


class TaxRevenueItem(BaseModel):
    taxRating: Optional[Any] = Field(default=None, description="税务评级")
    invoiceHistoryLast12Months: Optional[List[InvoiceHistoryItem]] = Field(default=[], description="近12个月的开票信息")
    taxPaymentHistoryLast12Months: Optional[List[TaxPaymentHistoryItem]] = Field(default=[],
                                                                                 description="近12个月的纳税信息")


class FilingInformationItem(BaseModel):
    litigant: Optional[Any] = Field(default=None, description="当事人")
    filingDate: Optional[Any] = Field(default=None, description="立案日期")
    caseStatus: Optional[Any] = Field(default=None, description="案件状态")
    source: Optional[Any] = Field(default=None, description="来源")
    caseDetails: Optional[Any] = Field(default=None, description="案件详情")
    caseType: Optional[Any] = Field(default=None, description="案件类型")
    defendant: Optional[Any] = Field(default=None, description="被告")
    presidingJudge: Optional[Any] = Field(default=None, description="审判长")
    startTime: Optional[Any] = Field(default=None, description="开始时间")
    department: Optional[Any] = Field(default=None, description="部门")
    area: Optional[Any] = Field(default=None, description="地区")
    plaintiff: Optional[Any] = Field(default=None, description="原告")
    courtAssistant: Optional[Any] = Field(default=None, description="法庭助理")
    court: Optional[Any] = Field(default=None, description="法院")
    caseNumber: Optional[Any] = Field(default=None, description="案件编号")
    caseReason: Optional[Any] = Field(default=None, description="案件原因")
    closeDate: Optional[Any] = Field(default=None, description="结案日期")
    thirdParty: Optional[Any] = Field(default=None, description="第三方")
    createTime: Optional[Any] = Field(default=None, description="创建时间")
    companyId: Optional[Any] = Field(default=None, description="公司ID")


class JudicialAnalysisItem(BaseModel):
    caseCode: Optional[Any] = Field(default=None, description="案件编号")
    trialTime: Optional[Any] = Field(default=None, description="审判时间")
    caseIdentity: Optional[List[Any]] = Field(default=[], description="案件身份")
    caseTitle: Optional[Any] = Field(default=None, description="案件标题")
    uuid: Optional[Any] = Field(default=None, description="唯一标识")
    trialProcedure: Optional[Any] = Field(default=None, description="审判程序")
    caseReason: Optional[Any] = Field(default=None, description="案件原因")
    caseType: Optional[Any] = Field(default=None, description="案件类型")


class NewsSentimentItem(BaseModel):
    dataSource: Optional[Any] = Field(default=None, description="数据来源")
    abstracts: Optional[Any] = Field(default=None, description="摘要")
    newsIdentifier: Optional[Any] = Field(default=None, description="新闻标识")
    publicationTime: Optional[Any] = Field(default=None, description="发布时间")
    title: Optional[Any] = Field(default=None, description="标题")
    newsLink: Optional[Any] = Field(default=None, description="新闻链接")
    tags: Optional[List[Any]] = Field(default=[], description="标签")
    sentimentClassification: Optional[Any] = Field(default=None, description="情感分类")


class CourtInquiryItem(BaseModel):
    filingInformation: Optional[List[FilingInformationItem]] = Field(default=None, description="立案信息")
    judicialAnalysis: Optional[List[JudicialAnalysisItem]] = Field(default=None, description="司法解析")
    newsSentiment: Optional[List[NewsSentimentItem]] = Field(default=None, description="新闻舆情")


class ExecutionEnforcementInfoItem(BaseModel):
    executorName: Optional[Any] = Field(default=None, description="被执行人姓名")
    idOrOrgCode: Optional[Any] = Field(default=None, description="身份证号或组织机构代码")
    executingCourt: Optional[Any] = Field(default=None, description="执行法院")
    caseNumber: Optional[Any] = Field(default=None, description="案件编号")
    executionTargetAmount: Optional[Any] = Field(default=None, description="执行标的金额")
    filingDate: Optional[Any] = Field(default=None, description="立案日期")


class BusinessRegistrationInfo(BaseModel):
    staffSizeRange: Optional[Any] = Field(default=None, description="人员规模")
    businessStartDate: Optional[Any] = Field(default=None, description="经营开始时间")
    legalPersonType: Optional[Any] = Field(default=None, description="法人类型（人/公司）")
    stockName: Optional[Any] = Field(default=None, description="股票名称")
    companyId: Optional[Any] = Field(default=None, description="企业ID")
    isMicroEnterprise: Optional[Any] = Field(default=None, description="是否为小微企业")
    previousStockName: Optional[Any] = Field(default=None, description="曾用股票名称")
    registrationNumber: Optional[Any] = Field(default=None, description="注册号")
    enterpriseScorePermyriad: Optional[Any] = Field(default=None, description="企业评分(万分制)")
    registeredCapital: Optional[Any] = Field(default=None, description="注册资本")
    companyName: Optional[Any] = Field(default=None, description="公司名称")
    registrationAuthority: Optional[Any] = Field(default=None, description="登记机关")
    registeredAddress: Optional[Any] = Field(default=None, description="注册地址")
    industry: Optional[Any] = Field(default=None, description="行业")
    approvalDate: Optional[Any] = Field(default=None, description="核准日期")
    socialSecurityEmployees: Optional[Any] = Field(default=None, description="社保员工数")
    enterpriseTags: Optional[Any] = Field(default=None, description="企业标签")
    taxpayerIdentificationNumber: Optional[Any] = Field(default=None, description="纳税人识别号")
    businessScope: Optional[Any] = Field(default=None, description="经营范围")
    englishName: Optional[Any] = Field(default=None, description="英文名称")
    shortName: Optional[Any] = Field(default=None, description="简称")
    organizationCode: Optional[Any] = Field(default=None, description="组织机构代码")
    enterpriseStatus: Optional[Any] = Field(default=None, description="企业状态")
    establishmentDate: Optional[Any] = Field(default=None, description="成立日期")
    updateDate: Optional[Any] = Field(default=None, description="更新日期")
    stockType: Optional[Any] = Field(default=None, description="股票类型")
    legalRepresentative: Optional[Any] = Field(default=None, description="法定代表人")
    businessEndDate: Optional[Any] = Field(default=None, description="经营结束时间")
    paidInRegisteredCapital: Optional[Any] = Field(default=None, description="实收注册资金")
    companyType: Optional[Any] = Field(default=None, description="企业类型")
    formationType: Optional[Any] = Field(default=None, description="组成形式")
    provinceAbbreviation: Optional[Any] = Field(default=None, description="省份简称")
    unifiedSocialCreditCode: Optional[Any] = Field(default=None, description="统一社会信用代码")
    formerNames: Optional[Any] = Field(default=None, description="曾用名")
    formerNameList: Optional[List[Any]] = Field(default=None, description="曾用名列表")
    cancellationDate: Optional[Any] = Field(default=None, description="注销日期")
    cancellationReason: Optional[Any] = Field(default=None, description="注销原因")
    revocationDate: Optional[Any] = Field(default=None, description="吊销日期")
    revocationReason: Optional[Any] = Field(default=None, description="吊销原因")
    nationalEconomicIndustryClassificationCategory: Optional[Any] = Field(default=None,
                                                                          description="国民经济行业分类门类")
    nationalEconomicIndustryClassificationMajorCategory: Optional[Any] = Field(default=None,
                                                                               description="国民经济行业分类大类")
    nationalEconomicIndustryClassificationIntermediateCategory: Optional[Any] = Field(default=None,
                                                                                      description="国民经济行业分类中类")
    nationalEconomicIndustryClassificationMinorCategory: Optional[Any] = Field(default=None,
                                                                               description="国民经济行业分类小类")


class CreditInquiryItem(BaseModel):
    courtSearchInfo: Optional[CourtInquiryItem] = Field(default=None, description="法院查询情况")
    executionEnforcementInfo: Optional[List[ExecutionEnforcementInfoItem]] = Field(default=None,
                                                                                   description="被执行人员查询情况")
    businessRegistrationInfo: Optional[BusinessRegistrationInfo] = Field(default=None, description="工商查询情况")


class FinancialReportItem(BaseModel):  #
    date: Optional[Any] = Field(default=None, description="日期")
    totalAssets: Optional[Any] = Field(default=None, description="总资产")
    cashAndCashEquivalents: Optional[Any] = Field(default=None, description="货币资金")
    inventory: Optional[Any] = Field(default=None, description="存货")
    accountsReceivable: Optional[Any] = Field(default=None, description="应收账款")
    otherReceivables: Optional[Any] = Field(default=None, description="其他应收")
    prepayments: Optional[Any] = Field(default=None, description="预付账款")
    longTermInvestments: Optional[Any] = Field(default=None, description="长期投资")
    fixedAssets: Optional[Any] = Field(default=None, description="固定资产")
    constructionInProgress: Optional[Any] = Field(default=None, description="在建工程")
    intangibleAssets: Optional[Any] = Field(default=None, description="无形资产")
    shortTermBorrowings: Optional[Any] = Field(default=None, description="短期借款")
    accountsPayable: Optional[Any] = Field(default=None, description="应付账款")
    otherPayables: Optional[Any] = Field(default=None, description="其他应付")
    longTermBorrowings: Optional[Any] = Field(default=None, description="长期借款")
    retainedEarnings: Optional[Any] = Field(default=None, description="未分利润")
    netAssets: Optional[Any] = Field(default=None, description="净资产")
    salesRevenue: Optional[Any] = Field(default=None, description="销售收入")
    costOfGoodsSold: Optional[Any] = Field(default=None, description="业务成本")
    salesExpenses: Optional[Any] = Field(default=None, description="销售费用")
    administrativeExpenses: Optional[Any] = Field(default=None, description="管理费用")
    researchAndDevelopmentExpenses: Optional[Any] = Field(default=None, description="研发费用")
    totalProfit: Optional[Any] = Field(default=None, description="利润总额")
    netProfit: Optional[Any] = Field(default=None, description="净利润")
    grossProfitMargin: Optional[Any] = Field(default=None, description="毛利率")
    operatingCashFlow: Optional[Any] = Field(default=None, description="经营净现流")
    investingCashFlow: Optional[Any] = Field(default=None, description="投资净现流")
    cashFlow: Optional[Any] = Field(default=None, description="现金净流")
    assetLiabilityRatio: Optional[Any] = Field(default=None, description="资产负债率")
    currentRatio: Optional[Any] = Field(default=None, description="流动比率")
    quickRatio: Optional[Any] = Field(default=None, description="速动比率")
    inventoryTurnoverRatio: Optional[Any] = Field(default=None, description="存货周转率")
    accountsReceivableTurnoverRatio: Optional[Any] = Field(default=None, description="应收周转率")


class AssetLiability(BaseModel):
    date: Optional[Any] = Field(default=None, description="日期")
    currencyFunds: Optional[Any] = Field(default=None, description="货币资金")
    inventory: Optional[Any] = Field(default=None, description="存货")
    accountsReceivable: Optional[Any] = Field(default=None, description="应收账款")
    otherReceivables: Optional[Any] = Field(default=None, description="其他应收款")
    prepayments: Optional[Any] = Field(default=None, description="预付款项")
    shortTermInvestments: Optional[Any] = Field(default=None, description="短期负债")
    otherCurrentAssets: Optional[Any] = Field(default=None, description="其他流动资产")
    longTermInvestments: Optional[Any] = Field(default=None, description=" 长期投资")
    fixedAssets: Optional[Any] = Field(default=None, description="固定资产")
    constructionInProgress: Optional[Any] = Field(default=None, description="在建工程")
    intangibleAssets: Optional[Any] = Field(default=None, description="无形资产")
    otherNonCurrentAssets: Optional[Any] = Field(default=None, description="其他非流动资产")
    shortTermBorrowings: Optional[Any] = Field(default=None, description="短期借款")
    accountsPayable: Optional[Any] = Field(default=None, description="应付账款")
    advancesFromCustomers: Optional[Any] = Field(default=None, description="预收账款")
    wagesPayable: Optional[Any] = Field(default=None, description="应付工资")


class IncomeStatementItem(BaseModel):
    date: Optional[Any] = Field(default=None, description="日期")
    operatingRevenue: Optional[Any] = Field(default=None, description=" 主营业务收入")
    otherOperatingIncome: Optional[Any] = Field(default=None, description="其他业务收入")
    operatingCosts: Optional[Any] = Field(default=None, description="主营业务成本")
    otherOperatingCosts: Optional[Any] = Field(default=None, description="其他业务成本")
    totalSellingExpenses: Optional[Any] = Field(default=None, description="销售费用总额")
    totalAdministrativeExpenses: Optional[Any] = Field(default=None, description="管理费用总额")
    totalRdExpenses: Optional[Any] = Field(default=None, description="研发费用总额")
    operatingIncome: Optional[Any] = Field(default=None, description=" 营业收入")
    costOfGoodsSold: Optional[Any] = Field(default=None, description="营业成本")
    taxesAndSurcharges: Optional[Any] = Field(default=None, description="税金及附加")
    financialExpenses: Optional[Any] = Field(default=None, description="财务费用")
    assetImpairmentLoss: Optional[Any] = Field(default=None, description="资产减值损失")
    fairValueChangeIncome: Optional[Any] = Field(default=None, description="公允价值变动收益")
    investmentIncome: Optional[Any] = Field(default=None, description="投资收益")
    incomeTaxExpense: Optional[Any] = Field(default=None, description="所得税费用")


class CashFlowStatementItem(BaseModel):
    date: Optional[Any] = Field(default=None, description="日期")
    netCashFlowFromOperatingActivities: Optional[Any] = Field(default=None, description="经营活动产生的现金流量净额")
    netCashFlowFromInvestingActivities: Optional[Any] = Field(default=None, description="投资活动产生的现金流量净额")
    netCashFlowFromFinancingActivities: Optional[Any] = Field(default=None, description="筹资活动产生的现金流量净额")
    averageInventory: Optional[Any] = Field(default=None, description="平均存货")
    averageAccountsReceivable: Optional[Any] = Field(default=None, description="平均应收账款")
    costOfSales: Optional[Any] = Field(default=None, description="销售成本")


class ThreeYearFinancialReportsItem(BaseModel):
    assetLiability: Optional[List[AssetLiability]] = Field(default=None, description="资产债务表")
    incomeStatement: Optional[List[IncomeStatementItem]] = Field(default=None, description="利润表数据")
    cashFlowStatement: Optional[List[CashFlowStatementItem]] = Field(default=None, description="现金流量表数据")


class BusinessAnalysisItem(BaseModel):
    year: Optional[Any] = Field(default=None, description="时间")
    productName: Optional[Any] = Field(default=None, description="产品名称")
    taxAmt: Optional[Any] = Field(default=None, description="有效开票含税金额")
    taxRate: Optional[Any] = Field(default=None, description="占比")
    operatingYears: Optional[Any] = Field(default=None, description="经营年限")


class AccreditationItem(BaseModel):
    certificateNumber: Optional[Any] = Field(default=None, description="证书编号")
    UUID: Optional[Any] = Field(default=None, description="证书唯一标识")
    certificateType: Optional[Any] = Field(default=None, description="证书类型")
    issueDate: Optional[Any] = Field(default=None, description="发证日期")
    expiryDate: Optional[Any] = Field(default=None, description="截止日期")
    details: Optional[List[Dict[str, Any]]] = Field(default=None, description="证书详细信息")


class DebtCapacityItem(BaseModel):
    netAssetsYoY: Optional[Any] = Field(default=None, description="净资产同比增长率")
    assetLiabilityRatio: Optional[Any] = Field(default=None, description="资产负债率")
    equityRatio: Optional[Any] = Field(default=None, description="产权比率")
    interestCoverageRatio: Optional[Any] = Field(default=None, description="利息保障倍数")
    cashShortTermDebtRatio: Optional[Any] = Field(default=None, description="现金短债比 (%)")
    cashCurrentLiabilitiesRatio: Optional[Any] = Field(default=None, description="现金流动负债比")
    currentRatio: Optional[Any] = Field(default=None, description="流动比率")


class OperationalCapacityItem(BaseModel):
    accountsReceivableTurnover: Optional[Any] = Field(default=None, description="应收账款周转率 (次)")
    totalAssetsTurnover: Optional[Any] = Field(default=None, description="总资产周转率 (次)")
    grossProfitMargin: Optional[Any] = Field(default=None, description="毛利率 (%)")
    sellingExpensesRatio: Optional[Any] = Field(default=None, description="销售费用率 (%)")
    financialExpensesRatio: Optional[Any] = Field(default=None, description="财务费用率 (%)")
    administrativeExpensesRatio: Optional[Any] = Field(default=None, description="管理费用率 (%)")
    returnOnEquity: Optional[Any] = Field(default=None, description="权益净利率 (%)")
    netProfitMargin: Optional[Any] = Field(default=None, description="营业净利率 (%)")
    returnOnTotalAssets: Optional[Any] = Field(default=None, description="总资产净利率 (%)")


class ProfitabilityItem(BaseModel):
    grossProfitMargin: Optional[Any] = Field(default=None, description="毛利率 (%)")
    sellingExpensesRatio: Optional[Any] = Field(default=None, description="销售费用率 (%)")
    financialExpensesRatio: Optional[Any] = Field(default=None, description="财务费用率 (%)")
    administrativeExpensesRatio: Optional[Any] = Field(default=None, description="管理费用率 (%)")
    returnOnEquity: Optional[Any] = Field(default=None, description="权益净利率 (%)")
    netProfitMargin: Optional[Any] = Field(default=None, description="营业净利率 (%)")
    returnOnTotalAssets: Optional[Any] = Field(default=None, description="总资产净利率 (%)")


class FinancialAnalysisItems(BaseModel):
    debtCapacity: Optional[DebtCapacityItem] = Field(default=None, description="债务能力")
    operationalCapacity: Optional[OperationalCapacityItem] = Field(default=None, description="营运能力")
    profitability: Optional[ProfitabilityItem] = Field(default=None, description="盈利能力")


# 企业综合评级
class FinancialIndicatorItem(BaseModel):
    currentYear: Optional[Any] = Field(default=None, description="今年值")
    industryMedian: Optional[Any] = Field(default=None, description="去年行业中位值")
    yearsAgo1: Optional[Any] = Field(default=None, description="去年值")
    yearsAgo2: Optional[Any] = Field(default=None, description="前年值")
    yearsAgo3: Optional[Any] = Field(default=None, description="大前年值")


class GrowthAbilityItem(BaseModel):
    busIncYoyRate: Optional[FinancialIndicatorItem] = Field(default=None, description="销售收入同比增长率")
    totAssRoyRate: Optional[FinancialIndicatorItem] = Field(default=None, description="总资产同比增长率(%)")


class DebtCapacitysItem(BaseModel):
    netAssetsYoY: Optional[FinancialIndicatorItem] = Field(default=None, description="净资产同比增长率")
    assetLiabilityRatio: Optional[FinancialIndicatorItem] = Field(default=None, description="资产负债率")
    equityRatio: Optional[FinancialIndicatorItem] = Field(default=None, description="产权比率")
    interestCoverageRatio: Optional[FinancialIndicatorItem] = Field(default=None, description="利息保障倍数")
    cashShortTermDebtRatio: Optional[FinancialIndicatorItem] = Field(default=None, description="现金短债比(%)")
    cashCurrentLiabilitiesRatio: Optional[FinancialIndicatorItem] = Field(default=None, description="现金流动负债比")
    currentRatio: Optional[FinancialIndicatorItem] = Field(default=None, description="流动比率")


class ProfitableItem(BaseModel):
    grossProfitMargin: Optional[FinancialIndicatorItem] = Field(default=None, description="毛利率(%)")
    sellingExpensesRatio: Optional[FinancialIndicatorItem] = Field(default=None, description="销售费用率(%)")
    financialExpensesRatio: Optional[FinancialIndicatorItem] = Field(default=None, description="财务费用率(%)")
    administrativeExpensesRatio: Optional[FinancialIndicatorItem] = Field(default=None, description="管理费用率(%)")
    returnOnEquity: Optional[FinancialIndicatorItem] = Field(default=None, description="权益净利率(%)")
    netProfitMargin: Optional[FinancialIndicatorItem] = Field(default=None, description="营业净利率(%)")
    returnOnTotalAssets: Optional[FinancialIndicatorItem] = Field(default=None, description="总资产净利率(%)")


class OperationalItem(BaseModel):
    accReceTurTimes: Optional[FinancialIndicatorItem] = Field(default=None, description="应收账款周转率(次)")
    totAssTurTimes: Optional[FinancialIndicatorItem] = Field(default=None, description="总资产周转率(次)")
    stocksTurTimes: Optional[FinancialIndicatorItem] = Field(default=None, description="存货周转率(次)")


class TaxDataItem(BaseModel):
    date: Optional[Any] = Field(default=None, description="日期")
    hint_list: Optional[Any] = Field(default=None, description="提示")
    growthAbility: Optional[GrowthAbilityItem] = Field(default=None, description="成长能力")
    debtCapacity: Optional[DebtCapacityItem] = Field(default=None, description="偿债能力")
    operationalCapacity: Optional[OperationalItem] = Field(default=None, description="运营能力")
    profitability: Optional[ProfitableItem] = Field(default=None, description="盈利能力")


class SeasonalIndexItem(BaseModel):
    purSeasonalIndex: Optional[Any] = Field(default=None, description="采购季度指数")
    saleSeasonalIndex: Optional[Any] = Field(default=None, description="销售季度指数")
    timePeriod: Optional[Any] = Field(default=None, description="季度")


class IndustrySeasonalInfoItem(BaseModel):
    quarterData: List[SeasonalIndexItem] = Field(default_factory=list, description="行业季度指数")
    isSeasonalIndustry: Optional[Any] = Field(default=None, description="是否为行业季节性行业")
    hint: Optional[Any] = Field(default=None, description="分析结果")
    wordList: List[Any] = Field(default_factory=list, description="模块描述")
    industry: Optional[Any] = Field(default=None, description="企业行业")
    monthData: List[SeasonalIndexItem] = Field(default_factory=list, description="行业月度指数")


class LevelInfoItem(BaseModel):
    level: Optional[Any] = Field(default=None, description="等级")
    text: Optional[Any] = Field(default=None, description="文本")


class CompanyRatingItem(BaseModel):
    entFundIndex: Optional[Any] = Field(default=None, description="企业资金指数")
    innoAbilityIndex: Optional[Any] = Field(default=None, description="创新能力指数")
    perfCapaIndex: Optional[Any] = Field(default=None, description="绩效能力指数")
    grade: Optional[Any] = Field(default=None, description="综合评级")
    levelInfo: List[LevelInfoItem] = Field(default_factory=list, description="各级别描述")
    tag: List[Any] = Field(default_factory=list, description="企业标签")
    equInves_index: Optional[Any] = Field(default=None, description="股权投资指数")
    word: Optional[Any] = Field(default=None, description="模块描述")


class ShareholdersStabilityItem(BaseModel):
    result: Optional[Any] = Field(default=None, description="股东稳定性分析结果")
    hint: Optional[Any] = Field(default=None, description="分析结果")
    totalScore: Optional[Any] = Field(default=None, description="股东稳定性分析总分")
    word: Optional[Any] = Field(default=None, description="模块描述")


class EnterpriseQualityAnalysis(BaseModel):
    industrySeasonalInfo: Optional[IndustrySeasonalInfoItem] = Field(default=None, description="行业季节性分析")
    companyRating: Optional[CompanyRatingItem] = Field(default=None, description="企业优质性分析")
    shareholdersStability: Optional[ShareholdersStabilityItem] = Field(default=None, description="股东稳定性分析")


class EnterpriseValueAssessmentsItem(BaseModel):
    enterpriseValue: Optional[Any] = Field(default=None, description="价值分数")


class UnusualTransactionItem(BaseModel):
    hint: Optional[Any] = Field(default=None, description="提示")
    hintWords: Optional[Any] = Field(default=None, description="提示文字")


class EnterpriseRiskDisclosureItem(BaseModel):
    growthAbility: List[Any] = Field(default_factory=list, description="成长能力")
    earningQuality: List[Any] = Field(default_factory=list, description="盈利质量")
    enterpriseCredit: List[Any] = Field(default_factory=list, description="企业信用情况")
    unusualTransaction: List[UnusualTransactionItem] = Field(default_factory=list, description="异常交易")


class GradeCountItem(BaseModel):
    highRisk: Optional[Any] = Field(default=None, description="高风险数量")
    mediumRisk: Optional[Any] = Field(default=None, description="中风险数量")
    lowRisk: Optional[Any] = Field(default=None, description="低风险数量")


class RiskAssessItem(BaseModel):
    grade: Optional[Any] = Field(default=None, description="风险等级")
    firstRisk: Optional[Any] = Field(default=None, description="一级风险")
    secondRisk: Optional[Any] = Field(default=None, description="二级风险")


class AllRiskScanItem(BaseModel):
    result: Optional[Any] = Field(default=None, description="风险结果")
    backEndFieldName: Optional[Any] = Field(default=None, description="后端字段名")
    frontEndFieldName: Optional[Any] = Field(default=None, description="前端字段名")


class OverviewItem(BaseModel):
    gradeCount: Optional[GradeCountItem] = Field(default=None, description="风险等级数量")
    riskAssess: List[RiskAssessItem] = Field(default_factory=list, description="风险评级")
    allRiskScan: List[AllRiskScanItem] = Field(default_factory=list, description="风险项映射")
    overviewHint: Optional[Any] = Field(default=None, description="风险概要")


class TaxRiskAnalysisItem(BaseModel):
    overview: Optional[OverviewItem] = Field(default=None, description="风险项")


class FundsOccupancyRiskRatioItem(BaseModel):
    yearAgo1: Optional[Any] = Field(default=None, description="去年值")
    yearsAgo2: Optional[Any] = Field(default=None, description="前年值")
    yearsAgo3: Optional[Any] = Field(default=None, description="大前年值")


class FundsOccupancyRiskInfoItem(BaseModel):
    advPaymToOpeCosRatio: Optional[FundsOccupancyRiskRatioItem] = Field(default=None, description="预付账款/营业成本")
    othReceToTotAssRatio: Optional[FundsOccupancyRiskRatioItem] = Field(default=None, description="其他应收账款/总资产")


class FundsOccupancyRiskItem(BaseModel):  # 资金占用风险
    date: List[Any] = Field(default_factory=list, description="年份列表")
    info: List[FundsOccupancyRiskInfoItem] = Field(default_factory=list, description="数据")
    hintList: List[Any] = Field(default_factory=list, description="提示")


class CustomerChurnInfoItem(BaseModel):
    year: Optional[Any] = Field(default=None, description="年份")
    bigCusNumber: Optional[Any] = Field(default=None, description="大客户数量")
    bigCusLossNumber: Optional[Any] = Field(default=None, description="当年大客户流失数量")
    bigCusLossRateNumber: Optional[Any] = Field(default=None, description="大客户流失率")
    cusValInvAmt: Optional[Any] = Field(default=None, description="价值投资金额")
    cusValInvLossAmt: Optional[Any] = Field(default=None, description="当年价值投资金额")
    cusAmtLostRate: Optional[Any] = Field(default=None, description="价值投资金额丢失率")


class RiskAssessHintItem(BaseModel):
    fistHint: Optional[Any] = Field(default=None, description="提示文字")
    advice: Optional[Any] = Field(default=None, description="建议文字")
    isPrompt: Optional[Any] = Field(default=None, description="是否是风险")


class CustomerChurnInfo(BaseModel):  # 客户流失风险
    infoList: List[CustomerChurnInfoItem] = Field(default_factory=list, description="客户流式风险信息")
    riskAssess: List[RiskAssessHintItem] = Field(default_factory=list, description="风险提示")


class SupplierConcentrationInfoItem(BaseModel):
    year: Optional[Any] = Field(default=None, description="年份")
    sullierNum: Optional[Any] = Field(default=None, description="供应商数量")
    top50Num: Optional[Any] = Field(default=None, description="前50%采购额供应商数量")
    top70Num: Optional[Any] = Field(default=None, description="前70%采购额供应商数量")
    top90Num: Optional[Any] = Field(default=None, description="前90%采购额供应商数量")


class SupplierConcentrationInfo(BaseModel):  # 供应商集中风险
    infoList: List[SupplierConcentrationInfoItem] = Field(default_factory=list, description="供应商集中度分析")
    riskAssess: List[RiskAssessHintItem] = Field(default_factory=list, description="风险提示")


class ProductQualityInfoItem(BaseModel):
    goodType: Optional[Any] = Field(default=None, description=" 商品品类")
    good: Optional[Any] = Field(default=None, description="商品名称")
    amt: Optional[Any] = Field(default=None, description="红冲作废金额金额")
    rate: Optional[Any] = Field(default=None, description="红冲作废率")


class ProductQualityInfo(BaseModel):  # 供应商集中风险
    infoList: List[ProductQualityInfoItem] = Field(default_factory=list, description="供应商集中度分析")
    riskAssess: List[RiskAssessHintItem] = Field(default_factory=list, description="风险提示")


class Document(BaseModel):
    """政策依据"""
    name: Optional[Any] = Field(default="", description="政策依据名称")
    link: Optional[Any] = Field(default="", description="政策依据链接")


class PolicyResult(BaseModel):
    """政策结果"""
    hint: Optional[Any] = Field(default="", description="结果提示")
    status: Optional[Any] = Field(default=0, description="结果状态")


class IntellectualProperty(BaseModel):
    """知识产权"""
    trademarkNum: Optional[Any] = Field(default=0, description="有效商标数量")
    copyrightNum: Optional[Any] = Field(default=0, description="软件著作权数量")
    patentNum: Optional[Any] = Field(default=0, description="有效专利数量")


class BasePolicy(BaseModel):
    """基础政策信息"""
    endDate: Optional[Any] = Field(default="", description="政策结束日期")
    policyType: Optional[Any] = Field(default="", description="政策类型")
    projectId: Optional[Any] = Field(default="", description="政策ID")
    documents: List[Document] = Field(default_factory=list, description="政策依据列表")
    policyObject: Optional[Any] = Field(default="", description="政策对象")
    policyCondition: Optional[Any] = Field(default="", description="政策条件")
    beginDate: Optional[Any] = Field(default="", description="政策开始日期")
    policySupport: Optional[Any] = Field(default="", description="政策内容")
    policyHint: Optional[Any] = Field(default="", description="政策关键字")
    title: Optional[Any] = Field(default="", description="政策标题")


class SupportPolicy(BasePolicy):
    """扶持政策"""
    pass  # Inherits all fields from BasePolicy


class SpecializationPolicy(BasePolicy):
    """专精特新政策"""
    result: List[PolicyResult] = Field(default_factory=list, description="政策结果列表")


class HighTechPolicy(BasePolicy):
    """高新技术企业认定政策"""
    result: List[PolicyResult] = Field(default_factory=list, description="政策结果列表")
    intellectualProperty: Optional[IntellectualProperty] = Field(default=None, description="知识产权信息")


class TaxPolicy(BasePolicy):
    """税收优惠政策"""
    pass  # Inherits all fields from BasePolicy


class FiscalSubsidyInfo(BaseModel):
    """可匹配优惠政策（财政补贴报告）"""
    supportPolicy: List[SupportPolicy] = Field(default_factory=list, description="扶持政策列表")
    specializationPolicy: List[SpecializationPolicy] = Field(default_factory=list, description="专精特新政策列表")
    supportPolicyAmount: Optional[Any] = Field(default=0, description="扶持补贴匹配数")
    highTechPolicy: List[HighTechPolicy] = Field(default_factory=list, description="高新技术企业认定列表")
    companyName: Optional[Any] = Field(default="", description="公司名称")
    taxpayerId: Optional[Any] = Field(default="", description="公司税务号")
    taxPolicyAmount: Optional[Any] = Field(default=0, description="税收优惠匹配数")
    subsidyAmount: Optional[Any] = Field(default=0, description="补贴金额（万元）")  # Use float for monetary values
    highTechPolicyAmount: Optional[Any] = Field(default=0, description="高新技术企业认定匹配数")
    taxPolicy: List[TaxPolicy] = Field(default_factory=list, description="税收优惠政策列表")
    specializationPolicyAmount: Optional[Any] = Field(default=0, description="专精特新匹配数")


class ReportsItem(BaseModel):
    # panoramicReport: Optional[Any] = Field(default=None, description="企业全景报告")
    # taxRiskProfessionalReport: Optional[Any] = Field(default=None,
    #                                                  description="税务风险报告-税优版")
    # taxRisk2Report: Optional[Any] = Field(default=None, description="税务风险报告-通用版")
    tinvestAnalysisReport: Optional[Any] = Field(default=None, description="投资尽调pdf-doc")
    jindiaoCompanyAnalysisReport: Optional[Any] = Field(default=None,
                                                        description="企业尽调pdf-doc")
    # jindiaoSupplierAnalysisReport: Optional[Any] = Field(default=None,
    #                                                      description="供应商尽调pdf-doc")
    # financeReportAnalysisReport: Optional[Any] = Field(default=None,
    #                                                    description="获取融资服务报告")
    # fiscalSubsidiesAnalysisReport: Optional[Any] = Field(default=None,
    #                                                      description="可匹配优惠政策报告")
    # businessStrategyAnalysisReport: Optional[Any] = Field(default=None,
    #                                                       description="经营参谋报告")


# 清算信息
class ClearingInfoItem(BaseModel):
    member: Optional[Any] = Field(default=None, description="清算组成员")
    manager: Optional[Any] = Field(default=None, description="清算组负责人")


# 股权质押信息
class EquityPledgeItem(BaseModel):
    regNumber: Optional[Any] = Field(default=None, description="登记编号")
    pledgor: Optional[Any] = Field(default=None, description="出质人")
    pledgorNumber: Optional[Any] = Field(default=None, description="出质人证照/证件号")
    equityAmount: Optional[Any] = Field(default=None, description="出质股权数额(万股)")
    pledgee: Optional[Any] = Field(default=None, description="质权人")
    pledgeeNumber: Optional[Any] = Field(default=None, description="质权人证照/证件号")
    putDate: Optional[Any] = Field(default=None, description="股权出质设立登记日期")
    status: Optional[Any] = Field(default=None, description="状态")


# 动产抵押信息
class ChattelMortgageItem(BaseModel):
    regNo: Optional[Any] = Field(default=None, description="登记编号")
    regDate: Optional[Any] = Field(default=None, description="登记日期")
    department: Optional[Any] = Field(default=None, description="登记机关")
    amount: Optional[Any] = Field(default=None, description="被担保债权数额(万元)")
    scope: Optional[Any] = Field(default=None, description="担保范围")
    publishDate: Optional[Any] = Field(default=None, description="公示日期")


# 行政许可信息
class AdministrativeLicenseItem(BaseModel):
    docNo: Optional[Any] = Field(default=None, description="行政许可决定文书号")
    docName: Optional[Any] = Field(default=None, description="行政许可决定文书名称")
    endDate: Optional[Any] = Field(default=None, description="许可截止日期")
    department: Optional[Any] = Field(default=None, description="许可机关")
    startDate: Optional[Any] = Field(default=None, description="许可决定日期")
    docContent: Optional[Any] = Field(default=None, description="许可内容")


# 行政处罚信息
class AdministrativePenaltyItem(BaseModel):
    docNo: Optional[Any] = Field(default=None, description="行政处罚决定文书号")
    punishDate: Optional[Any] = Field(default=None, description="作出行政处罚决定日期")
    punishReason: Optional[Any] = Field(default=None, description="违法行为")
    punishResult: Optional[Any] = Field(default=None, description="行政处罚内容")


# 经营异常信息
class BusinessAbnormalitiesItem(BaseModel):
    date: Optional[Any] = Field(default=None, description="列入日期")
    reason: Optional[Any] = Field(default=None, description="列入经营异常名录原因")
    decisionOffice: Optional[Any] = Field(default=None, description="列入作出决定机关")
    removeDate: Optional[Any] = Field(default=None, description="移出日期")
    removeReason: Optional[Any] = Field(default=None, description="移出经营异常名录原因")
    removeDepartment: Optional[Any] = Field(default=None, description="移出作出决定机关")


# 严重违法失信信息
class SeriousViolationsItem(BaseModel):
    inReason: Optional[Any] = Field(default=None, description="列入严重违法失信企业名单原因")
    inDate: Optional[Any] = Field(default=None, description="列入日期")
    inDepartment: Optional[Any] = Field(default=None, description="列入作出决定机关")
    removeReason: Optional[Any] = Field(default=None, description="移出原因")
    removeDate: Optional[Any] = Field(default=None, description="移出日期")
    removeDepartment: Optional[Any] = Field(default=None, description="移出作出决定机关")


class BusinessRiskAnalysis(BaseModel):
    clearingInfo: Optional[ClearingInfoItem] = Field(default=None, description="清算信息")
    equityPledgeInfo: Optional[List[EquityPledgeItem]] = Field(default_factory=list, description="股权出质信息列表")
    chattelMortgageInfo: Optional[List[ChattelMortgageItem]] = Field(default_factory=list,
                                                                     description="动产抵押信息列表")
    administrativeLicenseInfo: Optional[List[AdministrativeLicenseItem]] = Field(default_factory=list,
                                                                                 description="行政许可信息列表")
    administrativePenaltyInfo: Optional[List[AdministrativePenaltyItem]] = Field(default_factory=list,
                                                                                 description="行政处罚信息列表")
    businessAbnormalitiesInfo: Optional[List[BusinessAbnormalitiesItem]] = Field(default_factory=list,
                                                                                 description="经营异常信息列表")
    seriousViolationsAndDishonestyInfo: Optional[List[SeriousViolationsItem]] = Field(default_factory=list,
                                                                                      description="严重违法失信信息列表")


class FinanceProductReport(BaseModel):
    code: Optional[Any] = Field(default=None, description="产品编码")
    productLogo: Optional[Any] = Field(default=None, description="产品Logo链接")
    maxLoan: Optional[Any] = Field(default=None, description="最大额度（万元）")
    hintWords: Optional[Any] = Field(default_factory=list, description="匹配提示")
    judgeState: Optional[Any] = Field(default=None, description="判断状态原始值（0=通过，-1=不通过，-2=未判断）")
    productName: Optional[Any] = Field(default=None, description="产品名称")
    linkUrl: Optional[Any] = Field(default=None, description="产品进件地址")
    evaluate: Optional[Any] = Field(default=None, description="预估额度（万元）或范围")
    interestRate: Optional[Any] = Field(default=None, description="产品利率范围（如 '5%-7%'）")
    interestRateTypeName: Optional[Any] = Field(default=None, description="利率类型（如年利率、月利率）")
    repayPeriod: Optional[Any] = Field(default=None, description="还款周期（月）")
    repayMethod: Optional[Any] = Field(default_factory=list, description="还款方式列表")


class FinanceMatchRecord(BaseModel):
    timeLimit: Optional[Any] = Field(default=None, description="时间范围")
    nonBankAuthorizeOrgCount: Optional[Any] = Field(default=None, description="非银行授权机构数")
    authorizeCount: Optional[Any] = Field(default=None, description="授权成功次数")
    authorizeTotalCount: Optional[Any] = Field(default=None, description="授权总次数")
    authorizeOrgCount: Optional[Any] = Field(default=None, description="授权机构数")
    companyName: Optional[Any] = Field(default=None, description="企业名称")
    bankAuthorizeOrgCount: Optional[Any] = Field(default=None, description="银行授权机构数")
    taxpayerId: Optional[Any] = Field(default=None, description="纳税人识别号")


class CreditRecord(BaseModel):
    declarationDate: Optional[Any] = Field(default=None, description="申报日期")
    bankName: Optional[Any] = Field(default=None, description="银行名称")
    status: Optional[Any] = Field(default=None, description="状态")
    bankProduct: Optional[Any] = Field(default=None, description="产品名称")
    applicationAmount: Optional[Any] = Field(default=None, description="授信额度")
    loanBalance: Optional[Any] = Field(default=None, description="贷款余额")
    loanAmount: Optional[Any] = Field(default=None, description="贷款金额")


class RiskProfessional(BaseModel):
    grade: Optional[Any] = Field(default=None, description="风险评级")
    primaryIndicator: Optional[Any] = Field(default=None, description="一级指标")
    secondaryIndicator: Optional[Any] = Field(default=None, description="二级指标")


class RiskAdjust(BaseModel):
    result: Optional[Any] = Field(default=None, description="风险等级")
    advice: Optional[Any] = Field(default=None, description="应对建议")
    exceptionalEvents: Optional[Any] = Field(default=None, description="异常事项")
    riskEven: Optional[Any] = Field(default=None, description="风险事项")


class TaxRiskSummaryItem(BaseModel):
    riskProfessional: Optional[List[RiskProfessional]] = Field(default=None, description="风险相关")
    riskAdjust: Optional[List[RiskAdjust]] = Field(default=None, description="风险建议")


class BidInfoItem(BaseModel):
    title: Optional[Any] = Field(None, description="公共标题")
    purchaser: Optional[Any] = Field(None, description="采购人")
    type: Optional[Any] = Field(None, description="公告类型")
    province: Optional[Any] = Field(None, description="省份地区")
    publishTime: Optional[Any] = Field(None, description="发布时间")


class BidInfoModel(BaseModel):
    bidTotal: Optional[Any] = Field(None, description="总招投标数量")
    bidInfoList: Optional[List[BidInfoItem]] = Field(None, description="招投标信息列表")


class CapitalActl(BaseModel):
    capitalActlMoney: Optional[Any] = Field(None, description="出资金额")
    time: Optional[Any] = Field(None, description="出资时间")
    percent: Optional[Any] = Field(None, description="占比")
    paymet: Optional[Any] = Field(None, description="实缴方式")


class Capital(BaseModel):
    capitalMoney: Optional[Any] = Field(None, description="出资金额")
    time: Optional[Any] = Field(None, description="出资时间")
    percent: Optional[Any] = Field(None, description="占比")
    paymet: Optional[Any] = Field(None, description="认缴方式")


class ShareHolder(BaseModel):
    shareHolder: Optional[Any] = Field(None, description="股东名称")
    capitalActl: List[CapitalActl] = Field([], description="实缴")
    capital: List[Capital] = Field([], description="认缴")


class ActualControllerPerson(BaseModel):
    actualControllerPersonName: Optional[Any] = Field(None, description="实际控制人姓名")
    ratio: Optional[Any] = Field(None, description="实际控制人占比")


class BusinessBasicInfoModel(BaseModel):
    companyName: Optional[Any] = Field(None, description="企业名称")
    logoUrl: Optional[Any] = Field(None, description="企业无水印logo链接")
    taxpayerIdentificationNumber: Optional[Any] = Field(None, description="税号")
    unifiedSocialCreditCode: Optional[Any] = Field(None, description="统一社会信用代码")
    formerNames: Optional[Any] = Field(None, description="曾用名")
    legalRepresentative: Optional[Any] = Field(None, description="法人名称")
    registeredCapital: Optional[Any] = Field(None, description="注册资金")
    establishmentDate: Optional[Any] = Field(None, description="成立日期")
    businessStartDate: Optional[Any] = Field(None, description="经营开始时间")
    enterpriseStatus: Optional[Any] = Field(None, description="企业状态")
    phoneNumber: Optional[Any] = Field(None, description="联系电话")
    email: Optional[Any] = Field(None, description="邮箱")
    websiteList: Optional[Any] = Field(None, description="网址")
    registrationAuthority: Optional[Any] = Field(None, description="登记机关")
    registeredAddress: Optional[Any] = Field(None, description="注册地址")
    paidInRegisteredCapital: Optional[Any] = Field(None, description="实收注册资本")
    shareHolders: List[ShareHolder] = Field([], description="股东信息")
    industry: Optional[Any] = Field(None, description="主营业务")
    mainBusinessPeriod: Optional[Any] = Field(None, description="经营期限")
    approvalDate: Optional[Any] = Field(None, description="工商年检日期")
    businessScope: Optional[Any] = Field(None, description="经营范围")
    actualControllerPerson: List[ActualControllerPerson] = Field([], description="实际控制人")
    staffSizeRange: Optional[Any] = Field(None, description="人员规模")
    businessTags: Optional[List[Any]] = Field(None, description="企业标签")
    enterpriseScorePermyriad: Optional[Any] = Field(None, description="企业评分")
    industryQualifications: Optional[List[Any]] = Field(default=[], description="行业资质")  # 新增字段


class TrademarkInfo(BaseModel):
    status: Optional[Any] = Field(None, description="状态")
    tmName: Optional[Any] = Field(None, description="商标名称")
    intCls: Optional[Any] = Field(None, description="国际分类")
    category: Optional[Any] = Field(None, description="商标流程")
    tmPic: Optional[Any] = Field(None, description="商标图片")
    appDate: Optional[Any] = Field(None, description="申请日期")


class PatentInfo(BaseModel):
    mainCatNum: Optional[Any] = Field(None, description="主分类号")
    pubNumber: Optional[Any] = Field(None, description="申请公布号")
    appNumber: Optional[Any] = Field(None, description="申请号")
    title: Optional[Any] = Field(None, description="名称")
    patentName: Optional[Any] = Field(None, description="专利")
    patentType: Optional[Any] = Field(None, description="专利类型")
    inventor: Optional[Any] = Field(None, description="发明人")
    agency: Optional[Any] = Field(None, description="代理机构")
    imgUrl: Optional[Any] = Field(None, description="图片URL")
    applicationPublishTime: Optional[Any] = Field(None, description="申请公布日")
    address: Optional[Any] = Field(None, description="地址")


class WebSiteInfo(BaseModel):
    examineDate: Optional[Any] = Field(None, description="检查时间")
    companyType: Optional[Any] = Field(None, description="公司类型")
    webName: Optional[Any] = Field(None, description="网站名称")
    ym: Optional[Any] = Field(None, description="域名")
    license: Optional[Any] = Field(None, description="许可证号")
    companyName: Optional[Any] = Field(None, description="公司名")


class ICPInfo(BaseModel):
    webSite: Optional[List[WebSiteInfo]] = Field(None, description="网站信息列表")


class WeChatAccountInfo(BaseModel):
    codeImg: Optional[Any] = Field(None, description="公众号二维码")
    publicNum: Optional[Any] = Field(None, description="微信公众号")
    title: Optional[Any] = Field(None, description="公众号名称")
    titleImgURL: Optional[Any] = Field(None, description="公众号logo")
    recommend: Optional[Any] = Field(None, description="功能介绍")


class IntellectualPropertyPledgeInfo(BaseModel):
    pledgorName: Optional[Any] = Field(None, description="出质人")
    iprName: Optional[Any] = Field(None, description="名称")
    pledgorType: Optional[Any] = Field(None, description="出质类型")
    pledgeRegPeriod: Optional[Any] = Field(None, description="质权登记期限")
    iprCertificateNum: Optional[Any] = Field(None, description="知识产权登记证号")
    pledgeeType: Optional[Any] = Field(None, description="质权人类型")


class CopyRegWorksInfo(BaseModel):
    regTime: Optional[Any] = Field(None, description="登记日期")
    authorNationality: Optional[Any] = Field(None, description="著作权人姓名/名称")
    publishTime: Optional[Any] = Field(None, description="发布日期")
    regNum: Optional[Any] = Field(None, description="登记号")
    finishTime: Optional[Any] = Field(None, description="创作完成日期")
    type: Optional[Any] = Field(None, description="作品类别")
    fullName: Optional[Any] = Field(None, description="作品名称")


class CopyRegInfo(BaseModel):
    regTime: Optional[Any] = Field(None, description="登记日期")
    publishTime: Optional[Any] = Field(None, description="首次发表日期")
    authorNationality: Optional[Any] = Field(None, description="著作权人")
    simpleName: Optional[Any] = Field(None, description="简称")
    regNum: Optional[Any] = Field(None, description="登记号")
    catNum: Optional[Any] = Field(None, description="分类号")
    fullName: Optional[Any] = Field(None, description="全称")
    version: Optional[Any] = Field(None, description="版本号")


class IntellectualPropertyModel(BaseModel):
    trademarkInfoList: Optional[List[TrademarkInfo]] = Field(None, description="商标信息")
    trademarkInfoCount: Optional[Any] = Field(None, description="商标数量")
    patentInfoList: Optional[List[PatentInfo]] = Field(None, description="专利信息")
    patentInfoCount: Optional[Any] = Field(None, description="专利数量")
    websiteRegistrationList: Optional[List[ICPInfo]] = Field(None, description="网站备案信息")
    websiteRegistrationCount: Optional[Any] = Field(None, description="网站备案数量")
    WeChatAccountList: Optional[List[WeChatAccountInfo]] = Field(None, description="微信公众号信息")
    WeChatAccountCount: Optional[Any] = Field(None, description="微信公众号数量")
    intellectualPropertyPledgeInfoList: Optional[List[IntellectualPropertyPledgeInfo]] = Field(None,
                                                                                               description="知识产权出质信息")
    intellectualPropertyPledgeCount: Optional[Any] = Field(None, description="知识产权出质数量")
    copyrightWorksList: Optional[List[CopyRegWorksInfo]] = Field(None, description="作品著作权信息")
    copyrightWorksCount: Optional[Any] = Field(None, description="作品著作权数量")
    softwareCopyrightList: Optional[List[CopyRegInfo]] = Field(None, description="软件著作权信息")
    softwareCopyrightCount: Optional[List[Any]] = Field(None, description="软件著作权数量")


class ChangeItem(BaseModel):
    changeDate: Optional[Any] = Field(None, description="变更日期")
    changeContent: Optional[Any] = Field(None, description="变更内容")


class PawnItem(BaseModel):
    pawnName: Optional[Any] = Field(None, description="名称")
    ownership: Optional[Any] = Field(None, description="所有权")
    detail: Optional[Any] = Field(None, description="详细")


class PeopleItem(BaseModel):
    peopleName: Optional[Any] = Field(None, description="抵押权人名称")
    licenseType: Optional[Any] = Field(None, description="抵押权人证照/证件类型")
    licenseNum: Optional[Any] = Field(None, description="证照/证件号码")


class MortgageItem(BaseModel):
    base: Optional[Any] = Field(None, description="省份简称")
    regNum: Optional[Any] = Field(None, description="登记编号")
    regDate: Optional[Any] = Field(None, description="登记日期")
    publishDate: Optional[Any] = Field(None, description="公示日期")
    status: Optional[Any] = Field(None, description="状态")
    regDepartment: Optional[Any] = Field(None, description="登记机关")
    type: Optional[Any] = Field(None, description="被担保债权种类")
    amount: Optional[Any] = Field(None, description="被担保债权数额")
    term: Optional[Any] = Field(None, description="债务人履行债务的期限")
    scope: Optional[Any] = Field(None, description="担保范围")
    cancelDate: Optional[Any] = Field(None, description="注销日期")
    cancelReason: Optional[Any] = Field(None, description="注销原因")
    changeList: Optional[List[ChangeItem]] = Field(None, description="变更")
    pawnList: Optional[List[PawnItem]] = Field(None, description="抵押物品")
    peopleList: Optional[List[PeopleItem]] = Field(None, description="抵押人")


class LiquidatingInfo(BaseModel):
    manager: Optional[Any] = Field(None, description="清算组负责人")
    member: Optional[Any] = Field(None, description="清算成员名称")


class BriefCancelInfo(BaseModel):
    companyName: Optional[Any] = Field(None, description="公司名称")
    regNum: Optional[Any] = Field(None, description="登记号码")
    creditCode: Optional[Any] = Field(None, description="统一社会信用代码")
    announcementTerm: Optional[Any] = Field(None, description="公告期")
    regAuthority: Optional[Any] = Field(None, description="登记机关")
    briefCancelResult: Optional[Any] = Field(None, description="简易注销结果")


class LandMortgageItem(BaseModel):
    landLoc: Optional[Any] = Field(None, description="地点")
    mortgageArea: Optional[Any] = Field(None, description="抵押面积（公顷）")
    endDate: Optional[Any] = Field(None, description="结束时间")
    landAministrativeArea: Optional[Any] = Field(None, description="行政区")
    mortgageToUser: Optional[Any] = Field(None, description="抵押土地用途")
    startDate: Optional[Any] = Field(None, description="开始时间")


class TaxNotifyItem(BaseModel):
    taxIdNumber: Optional[Any] = Field(None, description="纳税人识别号")
    newOwnTaxBalance: Optional[Any] = Field(None, description="当前新发生欠税余额")
    ownTaxAmount: Optional[Any] = Field(None, description="欠税金额")
    publishDate: Optional[Any] = Field(None, description="发布时间")
    ownTaxBalance: Optional[Any] = Field(None, description="欠税余额")
    type: Optional[Any] = Field(None, description="税务类型")
    personIdNumber: Optional[Any] = Field(None, description="证件号码")
    taxCategory: Optional[Any] = Field(None, description="欠税税种")
    taxpayerType: Optional[Any] = Field(None, description="纳税人类型")
    personIdName: Optional[Any] = Field(None, description="法人证件名称")
    name: Optional[Any] = Field(None, description="纳税人名称")
    location: Optional[Any] = Field(None, description="经营地点")
    department: Optional[Any] = Field(None, description="税务机关")
    regType: Optional[Any] = Field(None, description="注册类型")
    legalpersonName: Optional[Any] = Field(None, description="法人或负责人名称")


class IllegalItem(BaseModel):
    putReason: Optional[Any] = Field(None, description="列入原因")
    putDate: Optional[Any] = Field(None, description="列入时间")
    putDepartment: Optional[Any] = Field(None, description="决定列入机关")
    removeReason: Optional[Any] = Field(None, description="移出原因")
    removeDate: Optional[Any] = Field(None, description="移出时间")
    removeDepartment: Optional[Any] = Field(None, description="决定移出机关")
    type: Optional[Any] = Field(None, description="类别")
    fact: Optional[Any] = Field(None, description="违法事实")


class AbnormalItem(BaseModel):
    putReason: Optional[Any] = Field(None, description="列入原因")
    putDate: Optional[Any] = Field(None, description="列入时间")
    putDepartment: Optional[Any] = Field(None, description="决定列入机关")
    removeReason: Optional[Any] = Field(None, description="移出原因")
    removeDate: Optional[Any] = Field(None, description="移出时间")
    removeDepartment: Optional[Any] = Field(None, description="决定移出机关")


class TaxContraventionItem(BaseModel):
    publishTime: Optional[Any] = Field(None, description="发布时间")
    caseType: Optional[Any] = Field(None, description="案件性质")
    department: Optional[Any] = Field(None, description="所属税务机关")
    taxpayer_name: Optional[Any] = Field(None, description="纳税人名称")


class PunishItem(BaseModel):
    punishNumber: Optional[Any] = Field(None, description="行政处罚决定书文号")
    name: Optional[Any] = Field(None, description="公司名称")
    regNumber: Optional[Any] = Field(None, description="注册号")
    legalPersonName: Optional[Any] = Field(None, description="法定代表人（负责人）姓名")
    type: Optional[Any] = Field(None, description="违法行为类型")
    content: Optional[Any] = Field(None, description="行政处罚内容")
    departmentName: Optional[Any] = Field(None, description="作出行政处罚决定机关名称")
    decisionDate: Optional[Any] = Field(None, description="作出行政处罚决定日期")
    sourceName: Optional[Any] = Field(None, description="来源名称")


class EquityItem(BaseModel):
    regNumber: Optional[Any] = Field(None, description="登记编号")
    targetCompany: Optional[Any] = Field(None, description="出质股权标的企业")
    pledgor: Optional[Any] = Field(None, description="出质人")
    certifNumber: Optional[Any] = Field(None, description="出质人证照/证件号码")
    equityAmount: Optional[Any] = Field(None, description="出质股权数额")
    pledgee: Optional[Any] = Field(None, description="质权人")
    certifNumberR: Optional[Any] = Field(None, description="质权人证照/证件号码")
    regDate: Optional[Any] = Field(None, description="股权出质设立登记日期")
    putDate: Optional[Any] = Field(None, description="股权出质设立发布日期")
    cancelDate: Optional[Any] = Field(None, description="注销日期")
    cancelReason: Optional[Any] = Field(None, description="注销原因")


class MainSubsidiaryItem(BaseModel):
    alias: Optional[Any] = Field(None, description="简称")
    estiblishTime: Optional[Any] = Field(None, description="成立日期")
    regStatus: Optional[Any] = Field(None, description="经营状态")
    legalPersonName: Optional[Any] = Field(None, description="法定代表人")
    category: Optional[Any] = Field(None, description="行业")
    regCapital: Optional[Any] = Field(None, description="注册资本")
    name: Optional[Any] = Field(None, description="名称")


class PublicNoticeItem(BaseModel):
    publishOrgName: Optional[Any] = Field(None, description="发布机构")
    ownerCompanyName: Optional[Any] = Field(None, description="持票人")
    billType: Optional[Any] = Field(None, description="票据类型")
    billNum: Optional[Any] = Field(None, description="票号")
    drawCompanyName: Optional[Any] = Field(None, description="出票人")
    billAmt: Optional[Any] = Field(None, description="票面金额")
    exigentType: Optional[Any] = Field(None, description="处理类型")
    applyCompanyName: Optional[Any] = Field(None, description="申请人")
    publishDt: Optional[Any] = Field(None, description="公告日期")
    infoDetail: Optional[Any] = Field(None, description="公告内容")
    payCompanyName: Optional[Any] = Field(None, description="付款银行")


class ManageRiskModel(BaseModel):
    chattelMortgageInfoList: Optional[List[MortgageItem]] = Field(None, description="动产抵押")
    chattelMortgageInfoCount: Optional[Any] = Field(None, description="动产抵押数量")
    liquidatingInfo: Optional[LiquidatingInfo] = Field(None, description="清算信息")
    liquidatingCount: Optional[Any] = Field(None, description="清算数量")
    simpleCancellationInfoList: Optional[BriefCancelInfo] = Field(None, description="简易注销")
    simpleCancellationInfoCount: Optional[Any] = Field(None, description="简易注销数量")
    landMortgageInfoList: Optional[List[LandMortgageItem]] = Field(None, description="土地抵押")
    landMortgageInfoCount: Optional[Any] = Field(None, description="土地抵押数量")
    taxArrearsNoticeList: Optional[List[TaxNotifyItem]] = Field(None, description="欠税公告")
    taxArrearsNoticeCount: Optional[Any] = Field(None, description="欠税公告数量")
    seriousViolationsInfoList: Optional[List[IllegalItem]] = Field(None, description="严重违法")
    seriousViolationsInfoCount: Optional[Any] = Field(None, description="严重违法数量")
    businessAbnormalitiesInfoList: Optional[List[AbnormalItem]] = Field(None, description="经营异常")
    businessAbnormalitiesInfoCount: Optional[Any] = Field(None, description="经营异常数量")
    taxLawViolationsInfoList: Optional[List[TaxContraventionItem]] = Field(None, description="税收违法")
    taxLawViolationsInfoCount: Optional[Any] = Field(None, description="税收违法数量")
    administrativePenaltyInfoList: Optional[List[PunishItem]] = Field(None, description="行政处罚")
    administrativePenaltyInfoCount: Optional[Any] = Field(None, description="行政处罚数量")
    equityPledgeInfoList: Optional[List[EquityItem]] = Field(None, description="股权出质")
    equityPledgeInfoCount: Optional[Any] = Field(None, description="股权出质数量")
    mainSubsidiaryInfo: Optional[List[MainSubsidiaryItem]] = Field(None, description="主要子公司信息")
    publicNoticeInfoList: Optional[List[PublicNoticeItem]] = Field(None, description="公式催告")
    publicNoticeInfoCount: Optional[Any] = Field(None, description="公式催告数量")


class CaseIdentityItem(BaseModel):
    name: Optional[Any] = Field(None, description="案件身份名称")


class DishonestListItem(BaseModel):
    iName: Optional[Any] = Field(None, description="失信人名称")
    businessEntity: Optional[Any] = Field(None, description="法人、负责人姓名")
    gistId: Optional[Any] = Field(None, description="执行依据文号")
    areaName: Optional[Any] = Field(None, description="省份地区")
    cardNum: Optional[Any] = Field(None, description="身份证号")
    courtName: Optional[Any] = Field(None, description="法院")
    type: Optional[Any] = Field(None, description="类型")
    publishDate: Optional[Any] = Field(None, description="发布时间")
    performedPart: Optional[Any] = Field(None, description="以履行部分")
    staff: Optional[Any] = Field(None, description="法定负责人/主要负责人信息")
    gistUnit: Optional[Any] = Field(None, description="做出执行的依据单位")
    unpPerformPart: Optional[Any] = Field(None, description="未履行部分")
    duty: Optional[Any] = Field(None, description="生效法律文书确定的义务")
    performance: Optional[Any] = Field(None, description="履行情况")
    regdate: Optional[Any] = Field(None, description="立案时间")
    casecode: Optional[Any] = Field(None, description="案号")
    disrupttypename: Optional[Any] = Field(None, description="失信被执行人行为具体情形")


class ConsumptionRestrictionListItem(BaseModel):
    caseCode: Optional[Any] = Field(None, description="案件编号")
    qyInfo: Optional[Any] = Field(None, description="企业信息")
    cid: Optional[Any] = Field(None, description="企业id")
    qyInfoAlias: Optional[Any] = Field(None, description="企业信息简称")
    xName: Optional[Any] = Field(None, description="限制消费者名称")
    applicant: Optional[Any] = Field(None, description="申请人信息")
    caseCreateTime: Optional[Any] = Field(None, description="立案日期")
    publishDate: Optional[Any] = Field(None, description="发布日期")


class BankruptcyApplicantItem(BaseModel):
    name: Optional[Any] = Field(None, description="申请人名称")


class BankruptcyListItem(BaseModel):
    submitTime: Optional[Any] = Field(None, description="公开时间")
    respondent: Optional[Any] = Field(None, description="被申请人")
    caseNo: Optional[Any] = Field(None, description="案号")
    caseType: Optional[Any] = Field(None, description="案件类型")
    status: Optional[Any] = Field(None, description="案件状态")
    applicant: Optional[List[BankruptcyApplicantItem]] = Field(None, description="申请人信息")


class EndCaseListItem(BaseModel):
    caseCode: Optional[Any] = Field(None, description="案件编号")
    caseFinalTime: Optional[Any] = Field(None, description="终本日期")
    caseCreateTime: Optional[Any] = Field(None, description="立案时间")
    execCourtName: Optional[Any] = Field(None, description="执行法院")
    execMoney: Optional[Any] = Field(None, description="执行标的")
    noExecMoney: Optional[Any] = Field(None, description="未履行金额")
    zName: Optional[Any] = Field(None, description="被执行人名称")
    cid: Optional[Any] = Field(None, description="企业id")


class KtAnnouncementPlaintiffItem(BaseModel):
    name: Optional[Any] = Field(None, description="原告/公司名")


class KtAnnouncementDefendantItem(BaseModel):
    name: Optional[Any] = Field(None, description="被告/被上诉人")


class KtAnnouncementListItem(BaseModel):
    startDate: Optional[Any] = Field(None, description="开庭日期")
    plaintiff: Optional[List[KtAnnouncementPlaintiffItem]] = Field(None, description="原告")
    courtroom: Optional[Any] = Field(None, description="法庭")
    caseReason: Optional[Any] = Field(None, description="案由")
    court: Optional[Any] = Field(None, description="法院")
    litigant: Optional[Any] = Field(None, description="当事人")
    judge: Optional[Any] = Field(None, description="审判长/主审人")
    contractors: Optional[Any] = Field(None, description="承办部门")
    caseNo: Optional[Any] = Field(None, description="案号")
    defendant: Optional[List[KtAnnouncementDefendantItem]] = Field(None, description="被告")


class CourtAnnouncementListItem(BaseModel):
    bltnNo: Optional[Any] = Field(None, description="公告编号")
    bltnType: Optional[Any] = Field(None, description="公告类型")
    bltnTypeName: Optional[Any] = Field(None, description="公告类型名称")
    caseNo: Optional[Any] = Field(None, description="案件号")
    content: Optional[Any] = Field(None, description="案件内容")
    courtCode: Optional[Any] = Field(None, description="法院名")
    dealGrade: Optional[Any] = Field(None, description="处理等级")
    dealGradeName: Optional[Any] = Field(None, description="处理等级名称")
    judge: Optional[Any] = Field(None, description="法官")
    judgePhone: Optional[Any] = Field(None, description="法官电话")
    mobilePhone: Optional[Any] = Field(None, description="手机号")
    party1: Optional[Any] = Field(None, description="原告")
    party2: Optional[Any] = Field(None, description="当事人")
    province: Optional[Any] = Field(None, description="省份")
    publishDate: Optional[Any] = Field(None, description="刊登日期")
    reason: Optional[Any] = Field(None, description="原因")


class InquiryEvaluationEvaluationAgencyItem(BaseModel):
    orgName: Optional[Any] = Field(None, description="评估机构名称")


class InquiryEvaluationListItem(BaseModel):
    insertTime: Optional[Any] = Field(None, description="摇号日期")
    subjectName: Optional[Any] = Field(None, description="标的物名称")
    eName: Optional[Any] = Field(None, description="当事人姓名")
    caseNumber: Optional[Any] = Field(None, description="案号")
    evaluationAgency: Optional[List[InquiryEvaluationEvaluationAgencyItem]] = Field(None, description="评估机构")
    execCourtName: Optional[Any] = Field(None, description="执行法院")
    subjectType: Optional[Any] = Field(None, description="财产类型")
    eNameType: Optional[Any] = Field(None, description="类型")


class JudicialSaleListItem(BaseModel):
    scopeDate: Optional[Any] = Field(None, description="拍卖起止时间")
    targetObject: Optional[Any] = Field(None, description="拍卖标的")
    auctionType: Optional[Any] = Field(None, description="拍卖阶段")
    court: Optional[Any] = Field(None, description="法院")
    title: Optional[Any] = Field(None, description="公告标题")
    subTime: Optional[Any] = Field(None, description="公告日期")
    content: Optional[Any] = Field(None, description="竞买公告")
    startingPrice: Optional[Any] = Field(None, description="起拍价（元）")
    evaluationPrice: Optional[Any] = Field(None, description="评估价（元）")
    biddingInstructionsUrl: Optional[Any] = Field(None, description="竞买须知链接")
    itemFormUrl: Optional[Any] = Field(None, description="标的物介绍链接")
    itemAddressDetail: Optional[Any] = Field(None, description="标的物位置")


class FilingInformationListItem(BaseModel):
    caseNo: Optional[Any] = Field(None, description="案号")
    caseReason: Optional[Any] = Field(None, description="案由")
    startTime: Optional[Any] = Field(None, description="开始时间")
    court: Optional[Any] = Field(None, description="法院")
    department: Optional[Any] = Field(None, description="承办部门")
    area: Optional[Any] = Field(None, description="地区")
    assistant: Optional[Any] = Field(None, description="法官")
    juge: Optional[Any] = Field(None, description="法官助理")
    plaintiff: Optional[Any] = Field(None, description="公诉人/原告/上诉人/申请人")
    defendant: Optional[Any] = Field(None, description="被告人/被告/被上诉人/被申请人")
    litigant: Optional[Any] = Field(None, description="当事人")
    third: Optional[Any] = Field(None, description="第三人")
    filingDate: Optional[Any] = Field(None, description="立案时间")
    closeDate: Optional[Any] = Field(None, description="结案时间")
    caseStatus: Optional[Any] = Field(None, description="案件状态")
    caseType: Optional[Any] = Field(None, description="案件类型")
    createTime: Optional[Any] = Field(None, description="创建时间")
    source: Optional[Any] = Field(None, description="来源")
    content: Optional[Any] = Field(None, description="案件详情")


class SendAnnouncementListItem(BaseModel):
    title: Optional[Any] = Field(None, description="标题")
    court: Optional[Any] = Field(None, description="法院")
    content: Optional[Any] = Field(None, description="内容")
    startDate: Optional[Any] = Field(None, description="发布日期")


class LegalCaseModel(BaseModel):
    judicialAnalysis: Optional[List[JudicialAnalysisItem]] = Field(None, description="司法案件")
    judicialAnalysisCount: Optional[Any] = Field(None, description="司法案件数量")
    zhixingList: Optional[List[ExecutionEnforcementInfoItem]] = Field(None, description="被执行人")
    zhixingCount: Optional[Any] = Field(None, description="被执行人数量")
    dishonestList: Optional[List[DishonestListItem]] = Field(None, description="失信被执行人")
    dishonestCount: Optional[Any] = Field(None, description="失信被执行人信息数量")
    consumptionRestrictionList: Optional[List[ConsumptionRestrictionListItem]] = Field(None, description="限制消费令")
    consumptionRestrictionCount: Optional[Any] = Field(None, description="限制消费令数量")
    bankruptcyList: Optional[List[BankruptcyListItem]] = Field(None, description="破产重整")
    bankruptcyCount: Optional[Any] = Field(None, description="破产重整数量")
    terminatedCaseInfoList: Optional[List[EndCaseListItem]] = Field(None, description="终本案件")
    terminatedCaseInfoCount: Optional[Any] = Field(None, description="终本案件数量")
    courtHearingNoticeList: Optional[List[KtAnnouncementListItem]] = Field(None, description="开庭公告")
    courtHearingNoticeCount: Optional[Any] = Field(None, description="开庭公告数量")
    courtAnnouncementList: Optional[List[CourtAnnouncementListItem]] = Field(None, description="法院公告")
    courtAnnouncementCount: Optional[Any] = Field(None, description="法院公告数量")
    inquiryEvaluationList: Optional[List[InquiryEvaluationListItem]] = Field(None, description="询价评估")
    inquiryEvaluationCount: Optional[Any] = Field(None, description="询价评估数量")
    judicialSaleList: Optional[List[JudicialSaleListItem]] = Field(None, description="司法拍卖")
    judicialSaleCount: Optional[Any] = Field(None, description="司法拍卖数量")
    filingInformationList: Optional[List[FilingInformationListItem]] = Field(None, description="立案信息")
    filingInformationCount: Optional[Any] = Field(None, description="立案信息数量")
    sendAnnouncementList: Optional[List[SendAnnouncementListItem]] = Field(None, description="送达公告")
    sendAnnouncementCount: Optional[Any] = Field(None, description="送达公告数量")


class TaxInformationItems(BaseModel):
    taxRating: Optional[Any] = Field(default=None, description="税务评级")
    taxpayerType: Optional[Any] = Field(default=None, description="纳税人类型")
    cntOfPrev12mthsTaxarrearcase: Optional[Any] = Field(default=None, description="近12月欠税记录次数")
    curTaxTaAmtYdr: Optional[Any] = Field(default=None, description="当前欠税金额")
    las6mAllTaxLateFeeAmt: Optional[Any] = Field(default=None, description="近6个月滞纳金金额")
    las12mAllTaxLateFeeAmt: Optional[Any] = Field(default=None, description="近12个月滞纳金金额")
    las12mLateFeeTimes: Optional[Any] = Field(default=None, description="近12个月滞纳金次数")
    las12mVatTaxSalInc: Optional[Any] = Field(default=None, description="近12个月增值税收入")
    las15mVatTaxSalInc: Optional[Any] = Field(default=None, description="近15个月增值税收入")
    last12mTaxCit: Optional[Any] = Field(default=None, description="近12月纳税总额(元)")
    las24mthsTaxPaid: Optional[Any] = Field(default=None, description="近24个月纳税总额(元)")
    las12mTaxInc: Optional[Any] = Field(default=None, description="近12月增税应纳额(元)")
    taxPrev12mthsMthsZerodec: Optional[Any] = Field(default=None, description="近12月0申报月数(月)")
    taxPre12mthsMaxMthsinseriesZerodec: Optional[Any] = Field(default=None, description="近12月最长连续0纳税申报月数")


class TaxPenaltyItems(BaseModel):
    las3mTaxVioLawReguTimes: Optional[Any] = Field(default=None, description="近3月涉税违法次数")
    las6mTaxVioLawReguTimes: Optional[Any] = Field(default=None, description="近6月涉税违法次数")
    las12mTaxVioLawReguTimes: Optional[Any] = Field(default=None, description="近12月涉税违法次数")
    las24mTaxVioLawReguTimes: Optional[Any] = Field(default=None, description="近24月涉税违法次数")


class LateFeeInformationItems(BaseModel):
    las3mLateFeeTimes: Optional[Any] = Field(default=None, description="近3月滞纳金次数")
    las6mLateFeeTimes: Optional[Any] = Field(default=None, description="近6月滞纳金次数")
    las12mLateFeeTimes: Optional[Any] = Field(default=None, description="近12月滞纳金次数")
    las24mAllTaxLateFeeTimes: Optional[Any] = Field(default=None, description="近24月滞纳金次数")


class RecentThreeYearsItem(BaseModel):
    monthlyData: Optional[Any] = Field(default=None, description="近3年相关数据")
    yearlyTotals: Optional[Any] = Field(default=None, description="三年的各个总价")


class TaxInfoDataItem(BaseModel):
    taxInformation: Optional[TaxInformationItems] = Field(default=None, description="税务信息")
    lateFeeInformation: Optional[LateFeeInformationItems] = Field(default=None, description="滞纳金情况")
    taxPenaltyInformation: Optional[TaxPenaltyItems] = Field(default=None, description="税务处罚")
    recentThreeYearsTaxInfo: Optional[RecentThreeYearsItem] = Field(default=None, description="近三年纳税信息完税表")


class InvoiceInformationItems(BaseModel):
    fpMaxBilldtCu: Optional[Any] = Field(default=None, description="最近开票")
    las3mTaxSalIncMomRate: Optional[Any] = Field(default=None, description="近3个月开票环比增长率")
    las6mTaxSalIncMomRate: Optional[Any] = Field(default=None, description="近6个月开票环比增长率")
    las12mTaxSalIncMomRate: Optional[Any] = Field(default=None, description="近12个月开票环比增长率")
    las3mthsCusQty: Optional[Any] = Field(default=None, description="近3个月下游客户统计")
    las12mCusQtyList: Optional[Any] = Field(default=None, description="近12月下游客户数量")
    las12mVoidInvFolioRate: Optional[Any] = Field(default=None, description="近12月作废发票占比")
    fpPrev12mthsMaxMthsinseriesWoFp: Optional[Any] = Field(default=None, description="近12月最长连续无发票纳税申报月数")
    fpPrev12mthsMthsWoFp: Optional[Any] = Field(default=None, description="近12个月断票月数")
    fpPrev12mthsMaxconDayNoinvoice: Optional[Any] = Field(default=None,
                                                          description="近12个月最大连续未开票间隔天数（销项）")
    fpCurmthTotAmt: Optional[Any] = Field(default=None, description="近一个月开票总金额")
    fpPrev6mthsTotAmt: Optional[Any] = Field(default=None, description="近6个月开票总金额")
    fpPrev12mthsTotAmt: Optional[Any] = Field(default=None, description="近12个月开票总金额")
    fpPrev24mthsTotAmt: Optional[Any] = Field(default=None, description="近24个月开票总金额")
    fpPrev12mthsTotFpqty: Optional[Any] = Field(default=None, description="近12个月下游开票张数")
    las12mValInvAmtMomIncrRateMmv: Optional[Any] = Field(default=None, description="近12月月均开票金额增长率")
    las12mInRedInkInvAmtRate: Optional[Any] = Field(default=None, description="近12个月红冲金额占比")


class InvoiceDataItem(BaseModel):
    invoiceInformation: Optional[InvoiceInformationItems] = Field(default=None, description="发票信息")
    recentThreeYearsInvoiceInfo: Optional[RecentThreeYearsItem] = Field(default=None,
                                                                        description="近三年月开票销售额列表")


class SilverTaxInteractionVO(BaseModel):
    bankName: Optional[Any] = Field(default=None, description="银行名称"),  # 银行名称
    bankProductName: Optional[Any] = Field(default=None, description="银行产品名称"),  # 产品名称
    declarationDate: Optional[Any] = Field(default=None, description="申请（授信）日期"),  # 申请（授信）日期
    loanAmount: Optional[Any] = Field(default=None, description="贷款金额"),  # 贷款金额
    loanBalance: Optional[Any] = Field(default=None, description="贷款余额"),  # 贷款余额
    dateRange: Optional[Any] = Field(default=None, description="日期范围"),  # 日期范围


class SilverTaxInteractionItem(BaseModel):
    silverTaxInteractionResult: Optional[List[SilverTaxInteractionVO]] = Field(default=None,
                                                                               description=" 银税互动记录")  # 银税互动记录
    totalLoanAmount: Optional[Any] = Field(default=None, description="授信总额")  # 授信总额


class AuthInfoModel(BaseModel):
    # matchingPreferentialPolicies: Optional[FiscalSubsidyInfo] = Field(default=None, description=" 可匹配优惠政策")
    businessBasicInfo: Optional[BusinessBasicInfoModel] = Field(default=None, description="企业工商基本信息")
    intellectualProperty: Optional[IntellectualPropertyModel] = Field(default=None, description="知识产权")
    manageRisk: Optional[ManageRiskModel] = Field(default=None, description="经营风险")
    legalCase: Optional[LegalCaseModel] = Field(default=None, description="法律诉讼")
    historicalChangesMarketPosition: Optional[List[ChangeInformationItem]] = Field(default=None,
                                                                                   description="企业历史沿革")
    bidInfo: Optional[List[BidInfoModel]] = Field(default=None, description="招投标信息")
    basicInfo: Optional[BasicInfoModel] = Field(default=None, description="企业基本信息")
    taxInfo: Optional[TaxInfoDataItem] = Field(default=None, description="税收信息")
    invoiceInfo: Optional[InvoiceDataItem] = Field(default=None, description="发票信息")
    silverTaxInteraction: Optional[SilverTaxInteractionItem] = Field(default=None, description="银税互动")
    businessAnalysis: Optional[List[BusinessAnalysisItem]] = Field(default=None, description="企业经营情况分析")
    mainSubsidiaryInfo: Optional[List[SubsidiaryInfoItem]] = Field(default=None, description="主要子公司信息")
    equityFinancingInfo: Optional[List[EquityFinancingItem]] = Field(default=None, description="股权融资情况")
    topTenSuppliersInfo: Optional[List[SupplierInfoItem]] = Field(
        default=None, description="上游前十大供应商及客户信息")
    bottomTenCustomersInfo: Optional[List[CustomerInfoItem]] = Field(
        default=None, description="下游前十大销售商及客户信息")
    operatingCashFlow: Optional[List[CashFlowItem]] = Field(default=None, description="经营现金流")
    creditReportInfo: Optional[CreditReportItem] = Field(default=None, description="银行征信查询情况")
    creditCheckInfo: Optional[CreditInquiryItem] = Field(default=None, description="法律征信查询情况")
    enterpriseInnovationScore: Optional[Any] = Field(default=0, description="企业科创分")
    highTechCertifications: Optional[List[AccreditationItem]] = Field(default=None, description="高新证书/资质")  # 新增字段
    financialAnalysis: Optional[TaxDataItem] = Field(default=None, description="财务指标分析")  # 新增字段
    reports: Optional[Union[ReportsItem, None]] = Field(default=None, description="报告")


class ParseDocFileResponse(BaseModel):
    text: Optional[Any] = Field(default=None, description='文件内容')


class StandardResponseModels(BaseModel):
    code: Optional[Any] = Field(description="状态码")
    data: Optional[AuthInfoModel] = Field(..., description="数据内容，根据权限返回不同结构")
    authId: Optional[Any] = Field(default=None, description="权限")
    success: Optional[Any] = Field(default=None, description="正确错误")
