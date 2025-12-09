from typing import Dict, List

from config.database import AsyncSessionLocal
from module_admin.service.report_template_service import ReportTemplateService
from module_agent.graph.financingagent.tools.custom_types.company import CompanyInfo
from module_agent.graph.financingagent.tools.custom_types.report_model import FinancingAmountOptions
from module_agent.graph.financingagent.tools.decorators import tools


class ToolsFun:
    '''
    工具函数类
    '''

    # 基础融资额度计算
    @classmethod
    # def base_financing_calculations(company_data: Optional[CompanyInfo] = None) -> List[float]:
    def base_financing_calculations(cls, tags_info: list) -> List[float]:
        """
        基础融资额度计算（非授权融资）

        Args:
            tags_info: 企业标签信息

        Returns:
            融资额度范围 [最小值, 最大值]
        """
        # 获取企业标签信息
        # tags_info = []
        # if company_data and company_data.business_basic_info:
        #     business_tags = company_data.business_basic_info.get('businessTags', [])
        #     if isinstance(business_tags, list):
        #         tags_info = business_tags

        # 融资额度匹配数据
        FUNDING_AMOUNT_MATCH_DATA = {
            "高新技术企业": 1500,
            "科技型中小企业": 1000,
            "科技型初创企业": 1000,
            "创新型中小企业": 1000,
            "民营科技企业": 1000,
            "小微企业": 800,
            "隐形冠军企业": 1000,
            "制造业单项冠军": 1000,
            "制造业单项冠军企业": 1000,
            "制造业单项冠军产品生产企业": 2000,
            "专精特新企业": 5000,
            "专精特新中小企业": 5000,
            "专精特新小巨人": 10000,
            "专精特新小巨人企业": 10000,
            "瞪羚企业": 1000,
            "牛羚企业": 1000,
            "雏鹰企业": 1000,
            "独角兽企业": 20000,
            "龙头企业": 2000,
            "火炬计划项目企业": 1000,
            "技术创新示范企业": 1000,
            "技术先进型服务企业": 1000,
            "创新型企业": 1000,
            "三同企业": 1000,
            "中国民营企业500强": 2000000,
            "中国民营企业500强(2023)": 2000000,
            "工程技术研究中心": 1000,
            "企业技术中心": 1000,
            "科技企业孵化器": 2000,
            "众创空间": 2000,
            "国家重点实验室": 2000,
            "重点实验室": 2000,
            "种子轮": 800,
            "天使轮": 1000,
            "Pre-A轮": 1500,
            "Pre-B轮": 2000,
            "Pre-C轮": 2500,
            "Pre-D轮": 2500,
            "Pre-F轮": 2500,
            "Pre-IPO": 3000,
            "A轮": 1500,
            "B轮": 2000,
            "C轮": 2500,
            "D轮及以上": 2500,
            "战略融资": 1500,
            "基石投资轮": 1500,
            "股权融资": 1500,
            "债权融资": 1000,
            "众筹融资": 1000,
            "并购融资": 2000,
            "国企": 10000,
            "国有独资": 10000,
            "国有全资": 10000,
            "国有控股": 10000,
            "国有资本": 10000,
            "国有资本（新）": 10000,
            "央企": 10000,
            "央企子公司": 5000,
            "市管国企": 5000,
            "省管国企": 5000,
            "假冒国企": 800,
            "A股(正常上市)": 200000,
            "A股(发行未上市)": 10000,
            "港股(正常上市)": 10000,
            "港股(发行未上市)": 5000,
            "科创板(正常上市)": 60000,
            "科创板(发行未上市)": 10000,
            "新三板(正常上市)": 5000,
            "新三板(发行未上市)": 1500,
            "新四板(正常上市)": 1500,
            "新四板(发行未上市)": 1000,
            "IPO上市": 2000,
            "IPO申报": 2000,
            "中概股": 5000,
            "中概股(正常上市)": 5000,
            "B股(正常上市)": 2000,
            "赴港上市(正常上市)": 5000,
        }

        base_amount = [0.0, 0.0]

        # 排除标签列表
        exclude_tags = [
            '国家机关', '律所', '严重违法', '税收违法', '冻结', '限制高消费', '限制出境',
            '被执行人', '失信被执行人', '停业', '已停工', '已歇业', '清算', '已清理',
            '已破产', '破产重整', '责令关闭', '吊销', '注销', '注销中', '待注销',
            '废止', '已解散', '已告解散', '撤销', '被撤销', '除名', '未登记',
            '未通过', '设立中', '成立中', '申请中', '已被接管'
        ]

        # 检查是否有排除标签
        if not tags_info or any(tag in tags_info for tag in exclude_tags):
            return base_amount

        try:
            # 根据企业标签计算基础额度
            for tag_name in tags_info:
                if tag_name in FUNDING_AMOUNT_MATCH_DATA:
                    tag_amount = FUNDING_AMOUNT_MATCH_DATA[tag_name]
                    if tag_amount > base_amount[1]:
                        base_amount[1] = tag_amount
        except Exception as e:
            print(f"基础融资额度计算错误: {e}")

        # 设置最小值为最大值的20%
        base_amount[0] = base_amount[1] * 0.2

        return base_amount

    @classmethod
    def detailed_financing_calculations(cls,
                                        company_info: CompanyInfo,
                                        options: FinancingAmountOptions) -> Dict[str, float]:
        fpPrev12mthsTotAmt = 0
        taxPrev6mthsAvgOrPm = 0
        mainBusinessChangeItems = False
        judicialAnalysisCount = False
        last12mTaxCit = 0
        taxRating = ""
        businessTags = []
        if company_info.invoice_info and company_info.invoice_info.get('invoiceInformation'):
            fpPrev12mthsTotAmt = company_info.invoice_info['invoiceInformation'].get('fpPrev12mthsTotAmt', 0.0)
        if company_info.operating_cash_flow and company_info.operating_cash_flow.get('cashFinancialIndicatorsAnalysis'):
            cash_flow_data = company_info.operating_cash_flow['cashFinancialIndicatorsAnalysis']
            if cash_flow_data and len(cash_flow_data) > 0:
                taxPrev6mthsAvgOrPm = cash_flow_data[0].get('taxPrev6mthsAvgOrPm', 0.0)
        # 工商变更扣分
        if company_info.basic_info and company_info.basic_info.get('mainBusinessChangeItems'):
            change_items = company_info.basic_info['mainBusinessChangeItems']
            if isinstance(change_items, list) and len(change_items) > 0:
                mainBusinessChangeItems = True
        if company_info.legalCase and company_info.legalCase.get('judicialAnalysisCount', 0) > 0:
            judicialAnalysisCount = False

        if company_info.tax_info and company_info.tax_info.get('taxInformation'):
            tax_info = company_info.tax_info['taxInformation']
            last12mTaxCit = tax_info.get('last12mTaxCit', 0.0)
            taxRating = tax_info.get('taxRating', '')
        if company_info.business_basic_info:
            businessTags = company_info.business_basic_info.get('businessTags', [])

        return cls.detailed_financing_calculationsNew(options, fpPrev12mthsTotAmt, taxPrev6mthsAvgOrPm,
                                                      mainBusinessChangeItems,
                                                      judicialAnalysisCount, last12mTaxCit, taxRating, businessTags)

    @classmethod
    def detailed_financing_calculationsNew(cls,
                                           options: FinancingAmountOptions,
                                           invoice_amount: float,
                                           cash_flow_amount: float,
                                           mainBusinessChangeItems: bool,
                                           judicialAnalysisCount: int,
                                           tax_amount: float,
                                           taxRating: str,
                                           businessTags: List[str]
                                           ) -> Dict[str, float]:
        """
        授权详细融资额度计算

        基于企业信息和评分选项计算详细的融资额度范围
         * 获取基础比率
         * - 批发零售、服务业、低端制造业、农林牧渔、建筑、教育培训、采矿业、仓储物流、租赁、房地产、文化、技术服务、金融等：30%。
         * - 高端制造业、科技（软件开发等）：50%。
         * businessBasicInfo.businessScope "一般项目：技术服务、技术开发、技术咨询、技术交流、技术转让、技术推广；软件开发；信息系统集成服务；网络与信息安全软件开发；消防技术服务；工程管理服务；信息技术咨
         *
         * - 特殊资质提升：
         * - 若企业拥有以下资质之一，比率可提升至 60%：
         * - 国家高新企业。
         * - 专精特新企业。
         * - 小巨人企业。
         * businessBasicInfo.businessTags
         * 工商变动 (我认为法人)
         * businessBasicInfo.mainBusinessChangeItems
         * 法律诉讼
         * legalCase
         */
        /**
         * ### 销售额认定
        - **优先级**：
          1. 税务开票收入。
          2. 财务报表中的销售收入。
          3. 客户自报销售额（需人工核定）。
        - **最终销售额**：取上述三种来源的最大值。

        ### 行业比率
        - **基础比率**：✅
          - 批发零售、服务业、低端制造业、农林牧渔、建筑、教育培训、采矿业、仓储物流、租赁、房地产、文化、技术服务、金融等：30%。
          - 高端制造业、科技（软件开发等）：50%。
        - **特殊资质提升**：✅
          - 若企业拥有以下资质之一，比率可提升至60%：
            - 国家高新企业。
            - 专精特新企业。
            - 小巨人企业。

        ### 负债调整
        - **负债类型**：
          - 法人大股东个人经营性负债。
          - 公司负债。
          - 对外或有负债（如征信中的对外担保和法院诉讼中的民间借贷被诉讼金额）。
        - **公式**：
          - 基础额度 = 销售额 × 行业比率 - 负债

        ### 综合得分调整
        - **评分维度**： ✅
          - **非财务因素（50分）**：
            - 经营情况（35分）：根据企业持续经营年限评分。 businessBasicInfo.mainBusinessPeriod
            - 融资能力（6分）：根据企业融资记录和能力评分。 equityFinancingInfo
            - 客户类型（5分）：根据主要客户质量和合作年限评分。 topTenSuppliersInfo bottomTenCustomersInfo
            - 信用状况（10分）：根据企业信用记录和银行融资记录评分。(legalCase.dishonestCount 失信执行人) financeMatchRecord(以往融资匹配记录)
            - 名单企业（8分）：根据企业是否纳入专精特新、高新企业等名单评分。 companyInfo.businessBasicInfo.businessTags
          - **财务因素（65分）**：
            - 营业收入（16分）：根据上一年度营业收入评分。   (经营 增长)
            - 盈利能力（16分）：根据企业净利润和盈利情况评分。 financialAnalysis.profitability.netProfitMargin
            - 营收增幅（10分）：根据企业营收增长情况评分。 (不太确定)financialAnalysis.growthAbility.totAssRoyRate
            - 资产负债率（8分）：根据企业资产负债率评分。financialAnalysis.debtCapacity.assetLiabilityRatio
            - 收入负债比（8分）：根据企业销售收入与负债比评分。 financialAnalysis.growthAbility.busIncYoyRate
            - 现金流（7分）：根据企业现金流量情况评分。 financialAnalysis.debtCapacity 可能需要AI
          - **附加项目（最高-20分）**：
            - 工商变动：-10分。 basicInfo.mainBusinessChangeItems.length
            - 法院诉讼：-10分。 legalCase.judicialAnalysisCount.length
        - **调整规则**：
          - 总得分在80分以上：基础额度 × 1.2。
          - 总得分在60-80分：基础额度 × 1.0。
          - 总得分在60分以下：基础额度 × 0.8。

        ### 纳税额度下限 ✅
        - **纳税等级系数**： taxInfo.taxInformation.taxRating
          - A级：40倍。
          - B级：30倍。
          - M级：20倍。
        - **公式**：
          - 纳税额度 = 年纳税额 × 纳税等级系数 taxInfo.taxInformation.last12mTaxCit 单位元

        6. 补充额度计算
        - 预估加额项：
          - 应收账款余额 × 10%。
          - 固定资产净值 × 10%。
        - 公式：
        - 补充额度 = 应收账款余额 × 10% + 固定资产净值 × 10%
        7. 最终融资额度
        - 公式：
        - 最终融资额度 = min(调整后基础额度 + 补充额度, 纳税额度)

        Args:
            options:                 融资额度计算选项
            invoice_amount:          近12个月开票总金额  0.0
            cash_flow_amount:        近6个月销售金额月均值
            mainBusinessChangeItems: 主营业务变更项
            judicialAnalysisCount:   法律诉讼分析数量
            tax_amount:              近12月纳税总额(元)
            taxRating:               税级: A B M C D
            businessTags:            专精特新标签信息

        Returns:
            融资额度范围 {"min": 最小值, "max": 最大值}
        """

        # 基础比率
        rate = 0.3

        # 基础额度计算 - 取发票信息和现金流的最大值
        cash_flow_amount = cash_flow_amount * 12

        # 基础额度 = 发票总额和现金流年化值的最大值
        base_amount = max(invoice_amount, cash_flow_amount)

        # 负债 (当前无可用信息)
        liability = 0.0

        # 综合得分计算
        score = 16.0  # 基础分
        score += options.businessConditionScore
        score += options.financingCapabilityScore
        score += options.customerTypeScore
        score += options.creditStatusScore
        score += options.listedCompaniesScore
        score += options.profitabilityScore
        score += options.revenueGrowthScore
        score += options.debtToAssetRatioScore
        score += options.incomeDebtRatioScore
        score += options.cashFlowScore

        # 工商变更扣分
        if mainBusinessChangeItems:
            score -= 10

        # 法律诉讼扣分
        if judicialAnalysisCount:
            score -= 10

        # 纳税额度计算
        tax_rating_multiplier = 1

        tax_rating = taxRating

        # 纳税等级系数
        tax_multipliers = {
            'A': 40,
            'B': 30,
            'M': 20
        }
        tax_rating_multiplier = tax_multipliers.get(tax_rating, 1)

        ratal = tax_amount * tax_rating_multiplier

        # 行业比率调整
        if options.companyType == 'B':
            rate = 0.5

        # 特殊资质提升
        business_tags = businessTags

        # 检查是否有特殊资质
        special_qualifications = ['高新企业国家级', '专精特新', '小巨人']
        has_special_qualification = any(
            any(qualification in tag for tag in business_tags)
            for qualification in special_qualifications
        )

        if has_special_qualification:
            rate = 0.6

        # 基础额度计算: 销售额 × 行业比率
        base_amount = base_amount * rate

        # 负债调整
        base_amount = base_amount - liability

        # 综合得分调整
        if score > 80:
            base_amount = base_amount * 1.2
        elif score > 60:
            base_amount = base_amount * 1.0
        else:
            base_amount = base_amount * 0.8

        # 最终融资额度计算
        final_base_amount = max(base_amount, ratal if ratal > 0 else base_amount)

        # 转换为万元并保留2位小数
        min_amount = round(final_base_amount / 10000, 2)
        max_amount = round(final_base_amount / 10000 + 60, 2)

        return {
            "min": min_amount,
            "max": max_amount
        }

    @classmethod
    def detailed_financing_calculations_bak(cls,
                                            company_info: CompanyInfo,
                                            options: FinancingAmountOptions
                                            ) -> Dict[str, float]:
        """
        详细融资额度计算

        基于企业信息和评分选项计算详细的融资额度范围

        Args:
            company_info: 企业信息
            options: 融资额度计算选项


    fpPrev12mthsTotAmt: number // 近12个月开票总金额  0.0
    taxPrev6mthsAvgOrPm: number // 近6个月销售金额月均值
    mainBusinessChangeItems:bool  //主营业务变更项
    judicialAnalysisCount: number // 法律诉讼分析数量
    last12mTaxCit: number // 近12月纳税总额(元)
    taxRating: string // 税级: A B M C D
    businessTags?: string[]  // 专精特新标签信息


        Returns:
            融资额度范围 {"min": 最小值, "max": 最大值}
        """

        # 基础比率
        rate = 0.3

        # 基础额度计算 - 取发票信息和现金流的最大值
        invoice_amount = 0.0
        if company_info.invoice_info and company_info.invoice_info.get('invoiceInformation'):
            invoice_amount = company_info.invoice_info['invoiceInformation'].get('fpPrev12mthsTotAmt', 0.0)

        cash_flow_amount = 0.0
        if company_info.operating_cash_flow and company_info.operating_cash_flow.get('cashFinancialIndicatorsAnalysis'):
            cash_flow_data = company_info.operating_cash_flow['cashFinancialIndicatorsAnalysis']
            if cash_flow_data and len(cash_flow_data) > 0:
                monthly_tax = cash_flow_data[0].get('taxPrev6mthsAvgOrPm', 0.0)
                cash_flow_amount = monthly_tax * 12

        # 基础额度 = 发票总额和现金流年化值的最大值
        base_amount = max(invoice_amount, cash_flow_amount, 0.0)

        # 负债 (当前无可用信息)
        liability = 0.0

        # 综合得分计算
        score = 16.0  # 基础分
        score += options.businessConditionScore
        score += options.financingCapabilityScore
        score += options.customerTypeScore
        score += options.creditStatusScore
        score += options.listedCompaniesScore
        score += options.profitabilityScore
        score += options.revenueGrowthScore
        score += options.debtToAssetRatioScore
        score += options.incomeDebtRatioScore
        score += options.cashFlowScore

        # 工商变更扣分
        if company_info.basic_info and company_info.basic_info.get('mainBusinessChangeItems'):
            change_items = company_info.basic_info['mainBusinessChangeItems']
            if isinstance(change_items, list) and len(change_items) > 0:
                score -= 10

        # 法律诉讼扣分
        if company_info.legalCase and company_info.legalCase.get('judicialAnalysisCount', 0) > 0:
            score -= 10

        # 纳税额度计算
        tax_amount = 0.0
        tax_rating_multiplier = 1

        if company_info.tax_info and company_info.tax_info.get('taxInformation'):
            tax_info = company_info.tax_info['taxInformation']
            tax_amount = tax_info.get('last12mTaxCit', 0.0)
            tax_rating = tax_info.get('taxRating', '')

            # 纳税等级系数
            tax_multipliers = {
                'A': 40,
                'B': 30,
                'M': 20
            }
            tax_rating_multiplier = tax_multipliers.get(tax_rating, 1)

        ratal = tax_amount * tax_rating_multiplier

        # 行业比率调整
        if options.companyType == 'B':
            rate = 0.5

        # 特殊资质提升
        business_tags = []
        if company_info.business_basic_info:
            tags = company_info.business_basic_info.get('businessTags', [])
            if isinstance(tags, list):
                business_tags = tags

        # 检查是否有特殊资质
        special_qualifications = ['高新企业国家级', '专精特新', '小巨人']
        has_special_qualification = any(
            any(qualification in tag for tag in business_tags)
            for qualification in special_qualifications
        )

        if has_special_qualification:
            rate = 0.6

        # 基础额度计算: 销售额 × 行业比率
        base_amount = base_amount * rate

        # 负债调整
        base_amount = base_amount - liability

        # 综合得分调整
        if score > 80:
            base_amount = base_amount * 1.2
        elif score > 60:
            base_amount = base_amount * 1.0
        else:
            base_amount = base_amount * 0.8

        # 最终融资额度计算
        final_base_amount = max(base_amount, ratal if ratal > 0 else base_amount)

        # 转换为万元并保留2位小数
        min_amount = round(final_base_amount / 10000, 2)
        max_amount = round(final_base_amount / 10000 + 60, 2)

        return {
            "min": min_amount,
            "max": max_amount
        }

#
# @tools
# async def query_report_template_data_tools(userId, companyName, companyCode, category):
#     '''
#     根据用户ID、公司名称、公司代码和报告类别，查询并返回对应的报告模板数据。
#          后台配置模版：https://admin.dev.22ies.com/reportTemplate/reportTemplate/index
#     Args:
#         userId (str): 当前操作用户的唯一标识符，用于权限验证和数据隔离。
#         companyName (str): 搜索关键字公司名称，用于精确查找。
#         companyCode (str): 公司id、注册号或社会统一信用代码，是查询的关键条件。
#         category (str): 所需报告模板的类别，只能包含这里面的值：“企业基本信息“ “企业股权结构图“ “经营风险数据“ “司法风险“ “企业资产信息“ “企业标信息“ “新闻舆情“
#
#     Returns:
#         str: 返回查询到的报告模板数据，通常是JSON格式的字符串或序列化后的数据。
#     '''
#     async with AsyncSessionLocal() as query_db:
#         result = await ReportTemplateService.query_report_template_data_req(query_db, userId, companyName, companyCode,
#                                                                             category)
#     return result
