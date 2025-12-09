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
    subsidiaryName: Optional[Any] = Field(default=None, description="子公司名称")
    equityRatio: Optional[Any] = Field(default=None, description="股权比例")
    contributionForm: Optional[Any] = Field(default=None, description="出资形式")
    mainBusiness: Optional[Any] = Field(default=None, description="主营业务")


class JuTiProductYewuInfo(BaseModel):
    las12mSalAmtInclTaxRank2Gdsnm: Optional[Any] = Field(default=None, description="近12个月销售金额rank2商品名称")


class NewsItems(BaseModel):
    title: Optional[Any] = Field(default=None, description="新闻标题")
    url: Optional[Any] = Field(default=None, description="新闻链接")


class EquityFinancingItem(BaseModel):
    round: Optional[Any] = Field(default=None, description="融资轮次")
    financingAmount: Optional[Any] = Field(default=None, description="融资金额，可能未披露具体金额")
    currency: Optional[Any] = Field(default=None, description="融资币种")
    valuation: Optional[Any] = Field(default=None, description="估值，通常不会直接披露")
    investors: Optional[List[Any]] = Field(default=None, description="投资方，列举一些可能的投资方")
    financingDate: Optional[Any] = Field(default=None, description="融资日期，具体月份日期待定")
    news: Optional[List[NewsItems]] = Field(default=None, description="新闻")
    companyShortName: Optional[Any] = Field(default=None, description="公司简称")
    companyDesc: Optional[Any] = Field(default=None, description="公司简介")
    status: Optional[Any] = Field(default=None, description="运营状态")
    website: Optional[Any] = Field(default=None, description="网站 ")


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
    productName: Optional[Any] = Field(default=None, description="产品名称")
    operatingYears: Optional[Any] = Field(default=None, description="经营年限")
    lastYearSalesRevenueAmount: Optional[Any] = Field(default=None, description="上年销售收入(金额)")
    lastYearSalesRevenuePercentage: Optional[Any] = Field(default=None, description="上年销售收入(占比)")
    thisYearSalesRevenueAmount: Optional[Any] = Field(default=None, description="本年1-X月销售收入(金额)")
    thisYearSalesRevenuePercentage: Optional[Any] = Field(default=None, description="本年1-X月销售收入(占比)")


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
    panoramicReport: Optional[Any] = Field(default=None, description="企业全景报告")
    taxRiskProfessionalReport: Optional[Any] = Field(default=None,
                                                     description="税务风险报告-税优版")
    taxRisk2Report: Optional[Any] = Field(default=None, description="税务风险报告-通用版")
    tinvestAnalysisReport: Optional[Any] = Field(default=None, description="投资尽调pdf-doc")
    jindiaoCompanyAnalysisReport: Optional[Any] = Field(default=None,
                                                        description="企业尽调pdf-doc")
    jindiaoSupplierAnalysisReport: Optional[Any] = Field(default=None,
                                                         description="供应商尽调pdf-doc")
    financeReportAnalysisReport: Optional[Any] = Field(default=None,
                                                       description="获取融资服务报告")
    fiscalSubsidiesAnalysisReport: Optional[Any] = Field(default=None,
                                                         description="可匹配优惠政策报告")
    businessStrategyAnalysisReport: Optional[Any] = Field(default=None,
                                                          description="经营参谋报告")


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


class AuthInfoModel(BaseModel):
    enterpriseComprehensiveRating: Optional[EnterpriseQualityAnalysis] = Field(default=None,
                                                                               description="企业综合评级信息")
    businessRisk: Optional[BusinessRiskAnalysis] = Field(default=None, description="经营风险分析")
    financeProductReport: Optional[List[FinanceProductReport]] = Field(default=list, description="产品银行推荐")
    financeMatchRecord: Optional[List[FinanceMatchRecord]] = Field(default=list, description="以往融资匹配记录")
    creditRecord: Optional[List[CreditRecord]] = Field(default=list, description="公司信贷记录")
    taxRiskSummary: Optional[TaxRiskSummaryItem] = Field(default=list, description="税收风险")
    enterpriseValueAssessments: Optional[EnterpriseValueAssessmentsItem] = Field(default=None,
                                                                                 description="企业价值评估")
    enterpriseRiskDisclosure: Optional[TaxRiskAnalysisItem] = Field(default=None, description="税务风险分析")
    taxRiskAnalysis: Optional[EnterpriseValueAssessmentsItem] = Field(default=None, description="税务风险及建议")
    fundsOccupancyRisk: Optional[FundsOccupancyRiskItem] = Field(default=None, description="税务风险及建议")
    customerChurnInfo: Optional[CustomerChurnInfo] = Field(default=None, description="大客户流失风险")
    supplierConcentrationInfo: Optional[SupplierConcentrationInfo] = Field(default=None, description="供应商集中风险")
    productQualityInfo: Optional[ProductQualityInfo] = Field(default=None, description="产品/服务质量风险")
    matchingPreferentialPolicies: Optional[FiscalSubsidyInfo] = Field(default=None, description=" 可匹配优惠政策")
    basicInfo: Optional[BasicInfoModel] = Field(default=None, description="企业基本信息")
    businessAnalysis: Optional[List[BusinessAnalysisItem]] = Field(default=None, description="企业经营情况分析")
    JuTiProductYewu: Optional[JuTiProductYewuInfo] = Field(default=None, description="具体产品业务")
    historicalChangesMarketPosition: Optional[List[ChangeInformationItem]] = Field(default=None,
                                                                                   description="企业历史沿革")
    mainSubsidiaryInfo: Optional[List[SubsidiaryInfoItem]] = Field(default=None, description="主要子公司信息")
    equityFinancingInfo: Optional[List[EquityFinancingItem]] = Field(default=None, description="股权融资情况")
    topTenSuppliersInfo: Optional[List[SupplierInfoItem]] = Field(
        default=None, description="上游前十大供应商及客户信息")
    bottomTenCustomersInfo: Optional[List[CustomerInfoItem]] = Field(
        default=None, description="下游前十大销售商及客户信息")
    operatingCashFlow: Optional[List[CashFlowItem]] = Field(default=None, description="经营现金流")
    taxRevenueInfo: Optional[List[TaxRevenueItem]] = Field(
        default=None, description="去年以及近期公司纳税收入纳税情况")
    creditReportInfo: Optional[CreditReportItem] = Field(default=None, description="银行征信查询情况")
    creditCheckInfo: Optional[CreditInquiryItem] = Field(default=None, description="法律征信查询情况")
    financialStatementData: Optional[List[FinancialReportItem]] = Field(
        default=None, description="财务报表数据")  # 修改为 FinancialReportItem
    recentFinancialStatements: Optional[ThreeYearFinancialReportsItem] = Field(
        default=None, description="三年当期近期财务报表")
    enterpriseInnovationScore: Optional[Any] = Field(default=0, description="企业科创分")
    highTechCertifications: Optional[List[AccreditationItem]] = Field(default=None, description="高新证书/资质")  # 新增字段
    financialAnalysis: Optional[TaxDataItem] = Field(default=None, description="财务指标分析")  # 新增字段
    reports: Optional[Union[ReportsItem, None]] = Field(default=None, description="报告")


class ParseDocFileResponse(BaseModel):
    text: Optional[Any] = Field(default=None, description='文件内容')


class StandardResponseModel(BaseModel):
    code: Optional[Any] = Field(description="状态码")
    data: Optional[AuthInfoModel] = Field(..., description="数据内容，根据权限返回不同结构")
    authId: Optional[Any] = Field(default=None, description="权限")
    success: Optional[Any] = Field(default=None, description="正确错误")
