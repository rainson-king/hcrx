#!/usr/bin/env python3
"""
ReportService类测试方法 - 单方法测试版本
通过IF判断方式分开，每次只测试一个方法的执行
"""

import asyncio
import json
import sys
from unittest.mock import Mock, AsyncMock, patch
from typing import Dict, Any, List, Optional

from module_agent.graph.financingagent.tools.custom_types.company import CompanyInfo
from module_agent.graph.financingagent.tools.custom_types.report_model import *
from module_agent.graph.financingagent.tools.prompts.generate_report import GenerateReportPrompt, business_report_prompt
# 导入必要的模块
from module_agent.graph.financingagent.tools.reportServer import ReportService


async def main():
    """示例使用"""
    # 创建报表服务
    report_service = ReportService()
    # 创建方法映射字典
    method_map = {
        "1": "generate_authed_financing_report",
        "2": "generate_unauthed_financing_report",
        "3": "generate_business_report",
        "4": "financing_business_risk",
        "5": "financing_business_analysis_summary",
        "6": "generate_agent_report",
        "7": "export_pdf",
        "8": "get_image_base64",
        "9": "update_financing_agent_other_report",
        "10": "add_job_to_queue",
        "11": "_get_llm",
        "12": "_get_structured_llm",
        "13": "_authed_financing_amount",
        "14": "_authed_financing_report_prompt_pre",
        "15": "_authed_financing_report_prompt",
        "16": "_business_report_prompt",
        "17": "_detailed_financing_calculations",
        "18": "_base_financing_calculations",
        "19": "_business_risk_para",
        "20": "_business_analysis_summary_para",
        "21": "analyze_company_info",
        "22": "analyze_company_info2",
        "23": "_structured_output",
        "24": "format_system_prompt",
        "25": "fail_generate_report_notice",
        "26": "get_financing_report_status",
        "27": "fetch_bank_info",
        "28": "generate_pdf",
        "29": "generate_content_pdf",
        "30": "merge_pdf_with_cover",
        "31": "export_pdf_file",
        "32": "generate_business_report_risk_analysis_new"
    }

    # 11. _get_llm - 获取LLM实例
    # 12. _get_structured_llm - 获取结构化LLM实例
    # 13. _authed_financing_amount - 授权融资金额提示词
    # 14. _authed_financing_report_prompt_pre - 授权融资报告预提示词
    # 15. _authed_financing_report_prompt - 授权融资报告提示词
    # 16. _business_report_prompt - 工商报告提示词
    # 17. _detailed_financing_calculations - 详细融资计算
    # 18. _base_financing_calculations - 基础融资计算
    # 19. _business_risk_para - 工商风险段落提示词
    # 20. _business_analysis_summary_para - 工商分析总结提示词
    # 21. analyze_company_info - 分析公司信息
    # 22. analyze_company_info2 - 分析公司信息(旧版)

    while True:
        try:
            # 获取命令行参数
            test_method = input("""请选择测试方法:
    1. generate_authed_financing_report - 生成授权融资报告
    2. generate_unauthed_financing_report - 生成未授权融资报告
    3. generate_business_report - 生成工商报告（工商报告分析）
    # 4. financing_business_risk - 生成工商风险报告
    # 5. financing_business_analysis_summary - 生成工商分析总结
    6. generate_agent_report - 生成Agent报告  ***会调用4和5
    7. export_pdf - 导出PDF
    8. get_image_base64 - 获取图片base64
    9. update_financing_agent_other_report - 更新融资代理报告
    10. add_job_to_queue - 添加任务到队列
    23. _structured_output - 结构化输出
    24. format_system_prompt - 格式化系统提示词
    25. fail_generate_report_notice - 失败生成报告通知
    26. get_financing_report_status - 获取融资报告状态
    27. fetch_bank_info - 获取银行信息
    28. generate_pdf - 生成PDF
    29. generate_content_pdf - 生成内容PDF
    30. merge_pdf_with_cover - 合并PDF
    31. export_pdf_file - 导出PDF文件到OSS
    32. generate_business_report_risk_analysis_new
    all - 测试所有方法
    请输入选项: """)
            companyInfo = {
                "taxRiskSummary": {
                    "riskProfessional": [
                        {
                            "grade": "低风险",
                            "primaryIndicator": "税务合规性",
                            "secondaryIndicator": "纳税记录"
                        },
                        {
                            "grade": "中风险",
                            "primaryIndicator": "发票管理",
                            "secondaryIndicator": "开票规范性"
                        }
                    ],
                    "riskAdjust": [
                        {
                            "result": "中风险",
                            "advice": "加强发票管理，规范开票流程",
                            "exceptionalEvents": "近3个月有发票作废记录",
                            "riskEvent": "发票管理不规范"
                        }
                    ]
                },
                "invoiceInfo": {
                    "invoiceInformation": {
                        "fpMaxBilldtCu": True,
                        "las3mTaxSalIncMomRate": 0.15,
                        "las6mTaxSalIncMomRate": 0.12,
                        "las12mTaxSalIncMomRate": 0.08,
                        "las3mthsCusQty": 25,
                        "las12mCusQtyList": 120,
                        "las12mVoidInvFolioRate": 0.02,
                        "fpPrev12mthsMaxMthsinseriesWoFp": 1,
                        "fpPrev12mthsMthsWoFp": 2,
                        "fpPrev12mthsMaxconDayNoinvoice": 15,
                        "fpCurmthTotAmt": 500000.0,
                        "fpPrev6mthsTotAmt": 2800000.0,
                        "fpPrev12mthsTotAmt": 5500000.0,
                        "fpPrev24mthsTotAmt": 10500000.0,
                        "fpPrev12mthsTotFpqty": 450,
                        "las12mValInvAmtMomIncrRateMmv": 0.05,
                        "las12mInRedInkInvAmtRate": 0.01
                    },
                    "recentThreeYearsInvoiceInfo": {
                        "monthlyData": {
                            "2023": {
                                "1": 450000.0,
                                "2": 420000.0,
                                "3": 480000.0,
                                "4": 520000.0,
                                "5": 550000.0,
                                "6": 580000.0,
                                "7": 600000.0,
                                "8": 620000.0,
                                "9": 650000.0,
                                "10": 680000.0,
                                "11": 700000.0,
                                "12": 720000.0
                            },
                            "2022": {
                                "1": 380000.0,
                                "2": 350000.0,
                                "3": 400000.0,
                                "4": 420000.0,
                                "5": 450000.0,
                                "6": 480000.0,
                                "7": 500000.0,
                                "8": 520000.0,
                                "9": 550000.0,
                                "10": 580000.0,
                                "11": 600000.0,
                                "12": 620000.0
                            },
                            "2021": {
                                "1": 300000.0,
                                "2": 280000.0,
                                "3": 320000.0,
                                "4": 350000.0,
                                "5": 380000.0,
                                "6": 400000.0,
                                "7": 420000.0,
                                "8": 450000.0,
                                "9": 480000.0,
                                "10": 500000.0,
                                "11": 520000.0,
                                "12": 550000.0
                            }
                        },
                        "yearlyTotals": {
                            "2023": 6850000.0,
                            "2022": 5200000.0,
                            "2021": 4350000.0
                        }
                    }
                },
                "taxInfo": {
                    "taxInformation": {
                        "taxRating": "A",
                        "taxpayerType": "一般纳税人",
                        "cntOfPrev12mthsTaxarrearcase": 0,
                        "curTaxTaAmtYdr": 0.0,
                        "las6mAllTaxLateFeeAmt": 0.0,
                        "las12mAllTaxLateFeeAmt": 0.0,
                        "las12mLateFeeTimes": 0,
                        "las12mVatTaxSalInc": 5500000.0,
                        "las15mVatTaxSalInc": 6800000.0,
                        "last12mTaxCit": 450000.0,
                        "las24mthsTaxPaid": 850000.0,
                        "las12mTaxInc": 480000.0,
                        "taxPrev12mthsMthsZerodec": 0,
                        "taxPre12mthsMaxMthsinseriesZerodec": 0
                    },
                    "lateFeeInformation": {
                        "las3mLateFeeTimes": 0,
                        "las6mLateFeeTimes": 0,
                        "las12mLateFeeTimes": 0,
                        "las24mAllTaxLateFeeTimes": 0
                    },
                    "taxPenaltyInformation": {
                        "las3mTaxVioLawReguTimes": 0,
                        "las6mTaxVioLawReguTimes": 0,
                        "las12mTaxVioLawReguTimes": 0,
                        "las24mTaxVioLawReguTimes": 0
                    },
                    "recentThreeYearsTaxInfo": {
                        "monthlyData": {
                            "2023": {
                                "1": 38000.0,
                                "2": 35000.0,
                                "3": 40000.0,
                                "4": 42000.0,
                                "5": 45000.0,
                                "6": 48000.0,
                                "7": 50000.0,
                                "8": 52000.0,
                                "9": 55000.0,
                                "10": 58000.0,
                                "11": 60000.0,
                                "12": 62000.0
                            }
                        },
                        "yearlyTotals": {
                            "2023": 550000.0,
                            "2022": 420000.0,
                            "2021": 350000.0
                        }
                    }
                },
                "enterpriseComprehensiveRating": {
                    "industrySeasonalInfo": {
                        "quarterData": [
                            {
                                "purSeasonalIndex": 1.2,
                                "saleSeasonalIndex": 1.1,
                                "timePeriod": 1
                            },
                            {
                                "purSeasonalIndex": 0.9,
                                "saleSeasonalIndex": 0.8,
                                "timePeriod": 2
                            }
                        ],
                        "isSeasonalIndustry": False,
                        "hint": "行业无明显季节性特征",
                        "wordList": ["稳定", "持续"],
                        "industry": "软件开发",
                        "monthData": [
                            {
                                "purSeasonalIndex": 1.0,
                                "saleSeasonalIndex": 1.0,
                                "timePeriod": 1
                            }
                        ]
                    },
                    "companyRating": {
                        "entFundIndex": "良好",
                        "innoAbilityIndex": "优秀",
                        "perfCapaIndex": "良好",
                        "grade": "A+",
                        "levelInfo": [
                            {
                                "level": "A+",
                                "text": "优秀企业"
                            }
                        ],
                        "tag": ["高科技", "创新型企业"],
                        "equInvesIndex": "中等",
                        "word": "优质"
                    },
                    "shareholdersStability": {
                        "result": "稳定",
                        "hint": "股东结构稳定",
                        "totalScore": 85,
                        "word": "稳定"
                    }
                },
                "enterpriseValueAssessments": {
                    "enterpriseValue": "5000万元"
                },
                "enterpriseRiskDisclosure": {
                    "overview": {
                        "gradeCount": {
                            "highRisk": "2",
                            "mediumRisk": "5",
                            "lowRisk": "15"
                        },
                        "riskAssess": [
                            {
                                "grade": "中风险",
                                "firstRisk": "经营风险",
                                "secondRisk": "客户集中度"
                            }
                        ],
                        "allRiskScan": [
                            {
                                "result": "正常",
                                "backEndFieldName": "tax_risk",
                                "frontEndFieldName": "税务风险"
                            }
                        ],
                        "overviewHint": "企业整体风险可控"
                    }
                },
                "taxRiskAnalysis": {
                    "enterpriseValue": "4800万元"
                },
                "fundsOccupancyRisk": {
                    "date": ["2023-12", "2023-06", "2023-01"],
                    "info": [
                        {
                            "advPaymToOpeCosRatio": {
                                "yearAgo1": "0.15",
                                "yearsAgo2": "0.12",
                                "yearsAgo3": "0.10"
                            },
                            "othReceToTotAssRatio": {
                                "yearAgo1": "0.08",
                                "yearsAgo2": "0.07",
                                "yearsAgo3": "0.06"
                            }
                        }
                    ],
                    "hintList": ["资金占用风险较低"]
                },
                "customerChurnInfo": {
                    "infoList": [
                        {
                            "year": "2023",
                            "bigCusNumber": "8",
                            "bigCusLossNumber": "1",
                            "bigCusLossRateNumber": "12.5%",
                            "cusValInvAmt": "500万元",
                            "cusValInvLossAmt": "50万元",
                            "cusAmtLostRate": "10%"
                        }
                    ],
                    "riskAssess": [
                        {
                            "fistHint": "客户流失率正常",
                            "advice": "继续保持客户关系维护",
                            "isPrompt": "否"
                        }
                    ]
                },
                "supplierConcentrationInfo": {
                    "infoList": [
                        {
                            "year": "2023",
                            "sullierNum": "45",
                            "top50Num": "22",
                            "top70Num": "31",
                            "top90Num": "40"
                        }
                    ],
                    "riskAssess": [
                        {
                            "fistHint": "供应商集中度适中",
                            "advice": "适当拓展供应商渠道",
                            "isPrompt": "否"
                        }
                    ]
                },
                "productQualityInfo": {
                    "infoList": [
                        {
                            "goodType": "软件产品",
                            "good": "企业管理软件",
                            "amt": "300万元",
                            "rate": "60%"
                        }
                    ],
                    "riskAssess": [
                        {
                            "fistHint": "产品质量稳定",
                            "advice": "持续优化产品质量",
                            "isPrompt": "否"
                        }
                    ]
                },
                "basicInfo": {
                    "companyName": "示例科技有限公司",
                    "establishmentDate": "2018-05-20",
                    "registeredCapital": "1000万元",
                    "paidInCapital": "800万元",
                    "legalRepresentative": "张三",
                    "shareHolders": [
                        {
                            "shareHolder": "张三",
                            "percentage": "60%"
                        },
                        {
                            "shareHolder": "李四",
                            "percentage": "40%"
                        }
                    ],
                    "registeredAddress": "北京市海淀区xx路xx号",
                    "mainBusiness": "软件开发和技术服务",
                    "businessLicenseExpiry": "2038-05-19",
                    "registrationAddress": "北京市海淀区xx路xx号",
                    "annualInspectionDate": "2024-03-15",
                    "businessScope": "软件开发、技术咨询、技术服务",
                    "actualMainBusiness": "企业管理软件开发",
                    "mainBusinessPeriod": "2018年至今",
                    "mainBusinessChanges": "无重大变更",
                    "mainBusinessChangeItems": [],
                    "financialManager": "王五",
                    "revenueLastTwoYears": {
                        "one": "800万元",
                        "tow": "650万元"
                    },
                    "yearsOfTaxation": "6年",
                    "taxPayable": "增值税、企业所得税",
                    "actualControllerPerson": "张三",
                    "actualManager": ["张三", "李四"],
                    "industryQualifications": ["高新技术企业", "软件企业"],
                    "listingStatus": "未上市"
                },
                "businessAnalysis": [
                    {
                        "productName": "企业管理软件",
                        "operatingYears": "6年",
                        "lastYearSalesRevenueAmount": "480万元",
                        "lastYearSalesRevenuePercentage": "60%",
                        "thisYearSalesRevenueAmount": "550万元",
                        "thisYearSalesRevenuePercentage": "65%"
                    }
                ],
                "JuTiProductYewu": {
                    "las12mSalAmtInclTaxRank2Gdsnm": "技术咨询服务"
                },
                "historicalChangesMarketPosition": [],
                "mainSubsidiaryInfo": [],
                "equityFinancingInfo": [
                    {
                        "round": "A轮",
                        "financingAmount": "1000万元",
                        "valuation": "5000万元",
                        "financingDate": "2022-03-15",
                        "title": "A轮融资",
                        "url": "http://example.com",
                        "companyShortName": "示例科技"
                    }
                ],
                "topTenSuppliersInfo": [
                    {
                        "supplierName": "核心供应商A",
                        "cooperationYears": "3年",
                        "settlementPeriod": "月结30天",
                        "supplyProducts": "服务器设备",
                        "lastYearSupplyNums": "50台",
                        "proportion": "15%",
                        "futureCooperationDirections": "长期合作",
                        "isRelation": "否",
                        "totalAmount": "150万元"
                    }
                ],
                "bottomTenCustomersInfo": [
                    {
                        "customerName": "重要客户B",
                        "cooperationYears": "2年",
                        "settlementPeriod": "月结60天",
                        "salesProducts": "企业管理软件",
                        "lastYearSaleNums": "10套",
                        "proportion": "12%",
                        "futureCooperationDirections": "续约合作",
                        "isRelation": "否",
                        "totalAmount": "120万元"
                    }
                ],
                "operatingCashFlow": {
                    "cashTotalMoney": 2500000.0,
                    "cashFinancialIndicatorsAnalysis": [
                        {
                            "taxPrev6mthsAvgCashToOrPct": 0.25,
                            "taxPrev6mthsAvgCash": 1800000.0,
                            "taxPrev6mthsAvgOrPm": 450000.0,
                            "taxPrev6mthsInputTaxYoyGrowthrt": 0.12,
                            "taxPrev6mthsVatPayableYoyGrowthrt": 0.15
                        }
                    ]
                },
                "taxRevenueInfo": [
                    {
                        "taxRating": "A",
                        "invoiceHistoryLast12Months": ["正常", "正常", "正常"],
                        "taxPaymentHistoryLast12Months": ["按时", "按时", "按时"]
                    }
                ],
                "creditReportInfo": {
                    "companyFinancingCreditSchemeConclusion": [
                        {
                            "type": "信用贷款",
                            "name": "企业信用贷",
                            "institution": "XX银行",
                            "creditLimit": "200万元",
                            "balanceAmount": "50万元",
                            "businessType": "流动资金贷款",
                            "releaseDate": "2023-06-01",
                            "currentStatus": "正常"
                        }
                    ],
                    "personFinancingCreditSchemeConclusion": []
                },
                "creditCheckInfo": {
                    "courtSearchInfo": {
                        "filingInformation": [],
                        "judicialAnalysis": [],
                        "newsSentiment": []
                    },
                    "executionEnforcementInfo": [],
                    "businessRegistrationInfo": {
                        "staffSizeRange": "50-100人",
                        "businessStartDate": "2018-05-20",
                        "legalPersonType": "自然人",
                        "stockName": "",
                        "companyId": "123456789",
                        "isMicroEnterprise": "否",
                        "previousStockName": "",
                        "registrationNumber": "123456789",
                        "enterpriseScorePermyriad": "850",
                        "registeredCapital": "1000万元",
                        "companyName": "示例科技有限公司",
                        "registrationAuthority": "北京市市场监督管理局",
                        "registeredAddress": "北京市海淀区xx路xx号",
                        "industry": "软件和信息技术服务业",
                        "approvalDate": "2018-05-20",
                        "socialSecurityEmployees": "68",
                        "enterpriseTags": "高新技术企业",
                        "taxpayerIdentificationNumber": "91110108MA01XXXXXX",
                        "businessScope": "软件开发、技术咨询、技术服务",
                        "englishName": "Example Technology Co., Ltd.",
                        "shortName": "示例科技",
                        "organizationCode": "MA01XXXXXX",
                        "enterpriseStatus": "在营",
                        "establishmentDate": "2018-05-20",
                        "updateDate": "2024-01-15",
                        "stockType": "",
                        "legalRepresentative": "张三",
                        "businessEndDate": "",
                        "paidInRegisteredCapital": "800万元",
                        "companyType": "有限责任公司",
                        "formationType": "民营企业",
                        "provinceAbbreviation": "京",
                        "unifiedSocialCreditCode": "91110108MA01XXXXXX",
                        "formerNames": "",
                        "formerNameList": [],
                        "cancellationDate": "",
                        "cancellationReason": "",
                        "revocationDate": "",
                        "revocationReason": "",
                        "nationalEconomicIndustryClassificationCategory": "软件和信息技术服务业",
                        "nationalEconomicIndustryClassificationMajorCategory": "信息传输、软件和信息技术服务业",
                        "nationalEconomicIndustryClassificationIntermediateCategory": "软件开发",
                        "nationalEconomicIndustryClassificationMinorCategory": "应用软件开发"
                    }
                },
                "financialStatementData": [],
                "recentFinancialStatements": {
                    "assetLiability": [],
                    "incomeStatement": [],
                    "cashFlowStatement": []
                },
                "enterpriseInnovationScore": "85",
                "highTechCertifications": [
                    {
                        "certificateNumber": "GR202311001234",
                        "UUID": "123e4567-e89b-12d3-a456-426614174000",
                        "certificateType": "高新技术企业证书",
                        "issueDate": "2023-08-15",
                        "expiryDate": "2026-08-14",
                        "details": []
                    }
                ],
                "financialAnalysis": {
                    "date": ["2023-12", "2023-09", "2023-06", "2023-03"],
                    "growthAbility": {
                        "busIncYoyRate": {"value": 0.15, "trend": "上升"},
                        "totAssRoyRate": {"value": 0.12, "trend": "上升"}
                    },
                    "debtCapacity": {
                        "netAssetsYoY": {"value": 0.18, "trend": "上升"},
                        "assetLiabilityRatio": {"value": 0.45, "trend": "稳定"},
                        "equityRatio": {"value": 0.82, "trend": "稳定"},
                        "interestCoverageRatio": {"value": 8.5, "trend": "良好"},
                        "cashShortTermDebtRatio": {"value": 1.2, "trend": "良好"},
                        "cashCurrentLiabilitiesRatio": {"value": 0.35, "trend": "正常"},
                        "currentRatio": {"value": 1.8, "trend": "良好"}
                    },
                    "operationalCapacity": {
                        "accReceTurTimes": {"value": 6.5, "trend": "良好"},
                        "returnOnTotalAssets": {"value": 0.15, "trend": "良好"},
                        "grossProfitMargin": {"value": 0.42, "trend": "稳定"}
                    },
                    "profitability": {
                        "sellingExpensesRatio": {"value": 0.12, "trend": "合理"},
                        "financialExpensesRatio": {"value": 0.03, "trend": "合理"},
                        "administrativeExpensesRatio": {"value": 0.08, "trend": "合理"},
                        "returnOnEquity": {"value": 0.18, "trend": "良好"},
                        "netProfitMargin": {"value": 0.15, "trend": "良好"}
                    }
                },
                "financeMatchRecord": [
                    {
                        "timeLimit": "2023年",
                        "nonBankAuthorizeOrgCount": 2,
                        "authorizeCount": 3,
                        "authorizeTotalCount": 5,
                        "authorizeOrgCount": 4,
                        "companyName": "示例科技有限公司",
                        "bankAuthorizeOrgCount": 2,
                        "taxpayerId": "91110108MA01XXXXXX"
                    }
                ],
                "businessRisk": {
                    "clearingInfo": {
                        "member": "",
                        "manager": ""
                    },
                    "equityPledgeInfo": [],
                    "chattelMortgageInfo": [],
                    "administrativeLicenseInfo": [],
                    "administrativePenaltyInfo": [],
                    "businessAbnormalitiesInfo": [],
                    "seriousViolationsAndDishonestyInfo": []
                },
                "reports": {
                    "panoramicReport": "http://example.com/reports/panoramic",
                    "taxRiskProfessionalReport": "http://example.com/reports/tax-risk",
                    "taxRisk2Report": "http://example.com/reports/tax-risk2",
                    "tinvestAnalysisReport": "http://example.com/reports/invest-analysis",
                    "jindiaoCompanyAnalysisReport": "http://example.com/reports/company-analysis",
                    "jindiaoSupplierAnalysisReport": "http://example.com/reports/supplier-analysis",
                    "financeReportAnalysisReport": "http://example.com/reports/finance-analysis",
                    "fiscalSubsidiesAnalysisReport": "http://example.com/reports/subsidies-analysis",
                    "businessStrategyAnalysisReport": "http://example.com/reports/strategy-analysis"
                },
                "businessBasicInfo": {
                    "companyName": "示例科技有限公司",
                    "taxpayerIdentificationNumber": "91110108MA01XXXXXX",
                    "unifiedSocialCreditCode": "91110108MA01XXXXXX",
                    "formerNames": "",
                    "legalRepresentative": "张三",
                    "registeredCapital": 10000000,
                    "establishmentDate": "2018-05-20",
                    "businessStartDate": "2018-05-20",
                    "enterpriseStatus": "在营",
                    "phoneNumber": "010-12345678",
                    "email": "contact@example.com",
                    "websiteList": "www.example.com",
                    "registrationAuthority": "北京市市场监督管理局",
                    "registeredAddress": "北京市海淀区xx路xx号",
                    "paidInRegisteredCapital": 8000000,
                    "shareHolders": [
                        {
                            "shareHolder": "张三"
                        },
                        {
                            "shareHolder": "李四"
                        }
                    ],
                    "industry": "软件和信息技术服务业",
                    "mainBusinessPeriod": "2018年至今",
                    "approvalDate": "2024-03-15",
                    "businessScope": "软件开发、技术咨询、技术服务",
                    "actualControllerPerson": [
                        {
                            "actualControllerPersonName": "张三",
                            "ratio": 0.6
                        }
                    ],
                    "staffSizeRange": "50-100人",
                    "enterpriseScorePermyriad": 850,
                    "industryQualifications": [],
                    "listingStatus": "未上市",
                    "businessTags": ["专精特新", "高新技术"]
                },
                "intellectualProperty": {
                    "trademarkInfoList": [
                        {
                            "status": "已注册",
                            "tmName": "示例科技",
                            "intCls": "9",
                            "category": "商标注册",
                            "tmPic": "http://example.com/trademark.jpg",
                            "appDate": "2020-06-15"
                        }
                    ],
                    "trademarkInfoCount": 1,
                    "patentInfoList": [
                        {
                            "mainCatNum": "G06F",
                            "pubNumber": "CN123456789A",
                            "appNumber": "202010123456.7",
                            "title": "一种企业管理软件系统",
                            "patentName": "企业管理软件系统",
                            "patentType": "发明专利",
                            "inventor": "张三",
                            "agency": "XX专利代理有限公司",
                            "imgUrl": "http://example.com/patent.jpg",
                            "applicationPublishTime": "2021-08-20",
                            "address": "北京市"
                        }
                    ],
                    "patentInfoCount": 1,
                    "websiteRegistrationList": [
                        {
                            "webSite": [
                                {
                                    "examineDate": "2023-05-10",
                                    "companyType": "企业",
                                    "webName": "示例科技官网",
                                    "ym": "example.com",
                                    "license": "京ICP备12345678号",
                                    "companyName": "示例科技有限公司"
                                }
                            ]
                        }
                    ],
                    "websiteRegistrationCount": 1,
                    "WeChatAccountList": [
                        {
                            "codeImg": "http://example.com/wechat-qr.jpg",
                            "publicNum": "example-tech",
                            "title": "示例科技",
                            "titleImgURL": "http://example.com/wechat-logo.jpg",
                            "recommend": "提供最新的技术资讯和服务"
                        }
                    ],
                    "WeChatAccountCount": 1,
                    "intellectualPropertyPledgeInfoList": [],
                    "intellectualPropertyPledgeCount": 0,
                    "copyRegWorksList": [],
                    "copyrightWorksCount": 0,
                    "softwareCopyrightList": [
                        {
                            "regTime": "2022-03-15",
                            "publishTime": "2022-03-10",
                            "authorNationality": "中国",
                            "simpleName": "示例软件",
                            "regNum": "2022SR1234567",
                            "catNum": "G06F",
                            "fullName": "示例科技企业管理软件V1.0",
                            "version": "V1.0"
                        }
                    ],
                    "softwareCopyrightCount": 1
                },
                "manageRisk": {
                    "moreList": [],
                    "moreCount": 0,
                    "liquidatingInfo": {
                        "manager": "",
                        "member": ""
                    },
                    "liquidatingCount": 0,
                    "briefCancel": {
                        "companyName": "",
                        "regNum": "",
                        "creditCode": "",
                        "announcementTerm": "",
                        "regAuthority": "",
                        "briefCancelResult": ""
                    },
                    "briefCancelCount": 0,
                    "landMortgage": [],
                    "landMortgageCount": 0,
                    "taxNotify": [],
                    "taxNotifyCount": 0,
                    "illegalList": [],
                    "illegalListCount": 0,
                    "abnormalList": [],
                    "abnormalListCount": 0,
                    "taxContravention": [],
                    "taxContraventionCount": 0,
                    "punishList": [],
                    "punishListCount": 0,
                    "equityList": [],
                    "equityListCount": 0,
                    "mainSubsidiaryInfo": [],
                    "publicNotice": [],
                    "publicNoticeCount": 0
                },
                "legalCase": {
                    "judicialAnalysis": [],
                    "judicialAnalysisCount": 0,
                    "zhixingList": [],
                    "zhixingCount": 0,
                    "dishonestList": [],
                    "dishonestCount": 0,
                    "consumptionRestrictionList": [],
                    "consumptionRestrictionCount": 0,
                    "bankruptcyList": [],
                    "bankruptcyCount": 0,
                    "terminatedCaseInfoList": [],
                    "terminatedCaseInfoCount": 0,
                    "courtHearingNoticeList": [],
                    "courtHearingNoticeCount": 0,
                    "courtAnnouncementList": [],
                    "courtAnnouncementCount": 0,
                    "inquiryEvaluationList": [],
                    "inquiryEvaluationCount": 0,
                    "judicialSaleList": [],
                    "judicialSaleCount": 0,
                    "filingInformationList": [],
                    "filingInformationCount": 0,
                    "sendAnnouncementList": [],
                    "sendAnnouncementCount": 0
                },
                "bidInfo": {
                    "bidTotal": "0",
                    "bidInfoList": []
                },
                "silverTaxInteraction": None
            }
            # 如果输入的是数字，转换为对应的方法名
            if test_method in method_map:
                test_method = method_map[test_method]
            if test_method in ["generate_authed_financing_report", "all"]:
                # 测试生成授权融资报告
                print("\n测试生成授权融资报告...")
                report_dto = GenerateReportNeedType(
                    reportId="test_report_id",
                    payload={
                        "companyInfo": companyInfo
                    }
                )
                result = await report_service.generate_authed_financing_report(report_dto)
                print("授权融资报告生成结果:", result)
            if test_method in ["generate_unauthed_financing_report", "all"]:
                # 测试生成未授权融资报告
                print("\n测试生成未授权融资报告...")
                report_dto = GenerateReportNeedType(
                    reportId="test_report_id",
                    payload={
                        "companyInfo": {
                            "uscc": "91131024MA7M0GX625",
                            "companyName": "测试公司"
                        }
                    }
                )
                await report_service.generate_unauthed_financing_report(report_dto)
                print("未授权融资报告生成完成")
            if test_method in ["generate_business_report", "all"]:
                # 测试生成工商报告
                print("\n测试生成工商报告...")
                report_dto = GenerateReportNeedType(
                    reportId="test_report_id",
                    payload={
                        "companyInfo": companyInfo
                    }
                )
                await report_service.generate_business_report_risk_analysis(report_dto)
                print("工商报告生成完成")
            if test_method in ["financing_business_risk", "all"]:
                # 测试生成工商风险报告
                print("\n测试生成工商风险报告...")
                report_dto = GenerateReportNeedType(
                    reportId="test_report_id",
                    payload={
                        "company_Info": companyInfo
                    }
                )
                result = await report_service.financing_business_risk(report_dto)
                print("工商风险报告生成结果:", result)
            if test_method in ["financing_business_analysis_summary", "all"]:
                # 测试生成工商分析总结
                print("\n测试生成工商分析总结...")
                report_dto = GenerateReportNeedType(
                    reportId="test_report_id",
                    payload={
                        "companyInfo": {
                            "uscc": "91131024MA7M0GX625",
                            "companyName": "测试公司"
                        }
                    }
                )
                result = await report_service.financing_business_analysis_summary(report_dto)
                print("工商分析总结生成结果:", result)
            if test_method in ["generate_agent_report", "all"]:
                # 测试生成agent报告
                print("\n测试生成Agent报告...")
                report_dto = GenerateAgentReportDto(
                    reportId="test_report_id",
                    type=GenerateAgentReportTypeEnum.FinancingBusinessRisk,
                    payload={
                        "companyInfo": companyInfo
                    }
                )
                result = await report_service.generate_agent_report(report_dto)
                print("Agent报告生成结果:", result)
            if test_method in ["export_pdf", "all"]:
                # 测试导出PDF
                print("\n测试导出PDF...")
                pdf_data = {
                    "url": "http://example.com/report",
                    "companyName": "测试公司"
                }
                output_path = await report_service.export_pdf(pdf_data)
                print("PDF导出路径:", output_path)
            if test_method in ["get_image_base64", "all"]:
                # 测试获取图片base64
                print("\n测试获取图片base64...")
                base64_data = await report_service.get_image_base64("test.png")
                print("图片base64数据:", base64_data[:50] + "...")
            if test_method in ["update_financing_agent_other_report", "all"]:
                # 测试更新融资代理报告
                print("\n测试更新融资代理报告...")
                payload = GenerateFinancingAgentOtherReportPayloadDto(
                    url="http://example.com/report"
                )
                result = await report_service.update_financing_agent_other_report("test_report_id", payload)
                print("更新结果:", result)
            if test_method in ["add_job_to_queue", "all"]:
                # 测试添加任务到队列
                print("\n测试添加任务到队列...")
                payload = {
                    "report": {
                        "id": "test_report_id",
                        "companyInfo": {
                            "uscc": "91131024MA7M0GX625",
                            "companyName": "测试公司"
                        }
                    }
                }
                await report_service.add_job_unauthed_financing_report(payload)
                await report_service.add_job_authed_financing_report(payload)
                await report_service.add_job_business_report(payload)
                print("任务添加完成")
            # 私有方法测试
            if test_method in ["_get_llm", "all"]:
                # 测试获取LLM实例
                print("\n测试获取LLM实例...")
                llm = report_service._get_llm()
                print("LLM实例:", type(llm))
            if test_method in ["_get_structured_llm", "all"]:
                # 测试获取结构化LLM实例
                print("\n测试获取结构化LLM实例...")
                structured_llm = report_service._get_structured_llm()
                print("结构化LLM实例:", type(structured_llm))
            if test_method in ["_authed_financing_amount", "all"]:
                # 测试授权融资金额提示词
                print("\n测试授权融资金额提示词...")
                company = {
                    "uscc": "91131024MA7M0GX625",
                    "companyName": "测试公司"
                }
                prompts = report_service._authed_financing_amount(company)
                print("授权融资金额提示词:", prompts)
            if test_method in ["_authed_financing_report_prompt_pre", "all"]:
                # 测试授权融资报告预提示词
                print("\n测试授权融资报告预提示词...")
                company = {
                    "uscc": "91131024MA7M0GX625",
                    "companyName": "测试公司"
                }
                financing_amount = {"min": 100000, "max": 200000}
                prompts = report_service._authed_financing_report_prompt_pre(company, financing_amount)
                print("授权融资报告预提示词:", prompts)
            if test_method in ["_authed_financing_report_prompt", "all"]:
                # 测试授权融资报告提示词
                print("\n测试授权融资报告提示词...")
                company = {
                    "uscc": "91131024MA7M0GX625",
                    "companyName": "测试公司"
                }
                financing_amount = {"min": 100000, "max": 200000}
                prompts = report_service._authed_financing_report_prompt(company, financing_amount)
                print("授权融资报告提示词:", prompts)
            if test_method in ["_business_report_prompt", "all"]:
                # 测试工商报告提示词
                print("\n测试工商报告提示词...")
                company = {
                    "uscc": "91131024MA7M0GX625",
                    "companyName": "测试公司"
                }
                # prompts = report_service._business_report_prompt(company)
                prompts = business_report_prompt(CompanyInfo.from_api_response(company))
                print("工商报告提示词:", prompts)
            if test_method in ["_detailed_financing_calculations", "all"]:
                # 测试详细融资计算
                print("\n测试详细融资计算...")
                company = {
                    "uscc": "91131024MA7M0GX625",
                    "companyName": "测试公司"
                }
                financing_amount = FinancingAmountOptions.from_dict({"min": 100000, "max": 200000})
                result = report_service._detailed_financing_calculations(company, financing_amount)
                print("详细融资计算结果:", result)
            if test_method in ["_business_risk_para", "all"]:
                # 测试工商风险段落提示词
                print("\n测试工商风险段落提示词...")
                company = {
                    "uscc": "91131024MA7M0GX625",
                    "companyName": "测试公司",
                    "manageRisk": ["风险1", "风险2", "风险3"]
                }
                prompts = report_service._business_risk_para(company)
                print("工商风险段落提示词:", prompts)
            if test_method in ["_business_analysis_summary_para", "all"]:
                # 测试工商分析总结提示词
                print("\n测试工商分析总结提示词...")
                company = {
                    "uscc": "91131024MA7M0GX625",
                    "companyName": "测试公司",
                    "manageRisk": ["风险1", "风险2", "风险3"],
                    "legalCase": ["案例1", "案例2", "案例3"],
                    "intellectualProperty": ["知识产权1", "知识产权2", "知识产权3"],
                    "businessBasicInfo": ["基础信息1", "基础信息2", "基础信息3"]
                }
                prompts = report_service._business_analysis_summary_para(company)
                print("工商分析总结提示词:", prompts)
            if test_method in ["analyze_company_info", "all"]:
                # 测试分析公司信息
                print("\n测试分析公司信息...")
                prompts = [
                    GenerateReportPrompt(
                        key="test",
                        systemPrompt="测试提示词",
                        userMessage="测试消息",
                        outputScheme="string"
                    )
                ]
                result = await report_service._analyze_company_info(
                    model=report_service.agent_llm,
                    prompts=prompts
                )
                print("分析公司信息结果:", result)
            if test_method in ["analyze_company_info2", "all"]:
                # 测试分析公司信息(旧版)
                print("\n测试分析公司信息(旧版)...")
                prompts = [
                    GenerateReportPrompt(
                        key="test",
                        systemPrompt="测试提示词",
                        userMessage="测试消息",
                        outputScheme="string"
                    )
                ]
                result = await report_service._analyze_company_info(model=report_service.agent_llm, prompts=prompts)
                print("分析公司信息结果(旧版):", result)
            if test_method in ["_structured_output", "all"]:
                # 测试结构化输出
                print("\n测试结构化输出...")
                prompts = [
                    GenerateReportPrompt(
                        key="test",
                        systemPrompt="测试提示词",
                        userMessage="测试消息",
                        outputScheme="string"
                    )
                ]
                result = await report_service._structured_output(
                    model=report_service.agent_llm,
                    prompts=prompts
                )
                print("结构化输出结果:", result)
            if test_method in ["format_system_prompt", "all"]:
                # 测试格式化系统提示词
                print("\n测试格式化系统提示词...")
                result = report_service.format_system_prompt(
                    prefix="测试前缀",
                    suffix="测试后缀"
                )
                print("格式化系统提示词结果:", result)
            if test_method in ["fail_generate_report_notice", "all"]:
                # 测试失败生成报告通知
                print("\n测试失败生成报告通知...")
                await report_service.fail_generate_report_notice("测试备注", "test_report_id")
                print("失败生成报告通知完成")
            if test_method in ["get_financing_report_status", "all"]:
                # 测试获取融资报告状态
                print("\n测试获取融资报告状态...")
                result = report_service.get_financing_report_status(
                    FinancingReportStatusEnum.UnAuthSuccess_AuthSuccess,
                    True,
                    FinancingReportBaseStatusEnum.Success
                )
                print("融资报告状态:", result)
            if test_method in ["fetch_bank_info", "all"]:
                # 测试获取银行信息
                print("\n测试获取银行信息...")
                result = await report_service.fetch_bank_info()
                print("银行信息:", result)
            if test_method in ["generate_pdf", "all"]:
                # 测试生成PDF
                print("\n测试生成PDF...")
                data = {
                    "output": "/tmp",
                    "url": "http://example.com"
                }
                result = await report_service.generate_pdf(data)
                print("PDF生成结果:", result)
            if test_method in ["generate_content_pdf", "all"]:
                # 测试生成内容PDF
                print("\n测试生成内容PDF...")
                data = {
                    "output": "/tmp",
                    "url": "http://example.com",
                    "companyName": "测试公司"
                }
                result = await report_service.generate_content_pdf(data)
                print("内容PDF生成结果:", result)
            if test_method in ["merge_pdf_with_cover", "all"]:
                # 测试合并PDF
                print("\n测试合并PDF...")
                result = await report_service.merge_pdf_with_cover(
                    cover_pdf_path="/tmp/cover.pdf",
                    catelog_pdf_path="/tmp/catelog.pdf",
                    content_pdf_path="/tmp/content.pdf",
                    last_page_pdf_path="/tmp/last.pdf",
                    output_pdf_path="/tmp/output.pdf"
                )
                print("PDF合并结果:", result)
            if test_method in ["export_pdf_file", "all"]:
                # 测试导出PDF文件到OSS
                print("\n测试导出PDF文件到OSS...")
                data = {
                    "url": "http://example.com/report",
                    "companyName": "测试公司",
                    "token": "test_token"
                }
                result = await report_service.export_pdf_file(data)
                print("PDF文件导出结果:", result)
            if test_method in ["generate_business_report_risk_analysis_new", "all"]:
                print("\ngenerate_business_report_risk_analysis_new...")
                data = {"report_id": "d61bebaccaac11f0beb2d41b812e337e",
                        "user_id": "b324e344b92c11f098bcba0f8879d54f",
                        "session_id": "d6863337ca9911f081abd41b812e337e",
                        "message_id": "d1a71ad4caac11f099bad41b812e337e"}
                result = await report_service.generate_business_report_risk_analysis_new(data)
                result = await report_service.test()
                print(result)
                print("测试结果:", result)
        except Exception as e:
            print(f"测试失败: {e}")


if __name__ == "__main__":
    asyncio.run(main())
