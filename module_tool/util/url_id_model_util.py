# URL到ID的映射
from utils.common_util import get_uuid

URL_TO_ID = {
    'https://api.wfq2020.com/wuneng-web-api/v2/api/originalfield/taxAnalysisBasic': 'RPA_001',
    'https://api.wfq2020.com/wuneng-web-api/v2/api/originalfield/noteAnalysisBasic': 'RPA_002',
    'https://api.wfq2020.com/mini-program-index-api/panoramic_report/report/panoramic_report/detail': 'ID_003',
    'https://api.enterpriseservice.cn/mini-program-index-api/invest_jindiao/report/invest_jindiao_analysis/detail': 'ID_004',
    'https://api.enterpriseservice.cn/mini-program-index-api/ai_tax/report/tax_risk_v2/pdf_detail': 'ID_005',
    'https://api.enterpriseservice.cn/mini-program-index-api/business_strategy/report/business_strategy_analysis': 'ID_006',
    'https://api.wfq2020.com/mini-program-index-api/fiscal_subsidies/report/fiscal_subsidies_analysic/v2/detail': 'ID_007',
    'https://api.wfq2020.com/wuneng-web-api/v2/api/qxb/forward/api-1140': 'RPA_008',
    'https://api.wfq2020.com/wuneng-web-api/v2/api/qxb/forward/api-1026': 'RPA_009',
    'https://api.wfq2020.com/wuneng-web-api/v2/api/qxb/forward/api-1020': 'RPA_010',
    'https://api.enterpriseservice.cn/mini-program-index-api/third_info/company_info': 'RPA_011',
    'http://open.api.tianyancha.com/services/open/m/certificate/2.0': 'TY_012',
    'https://api.enterpriseservice.cn/mini-program-index-api/third_info/qualification_info': 'RPA_013',
    'http://open.api.tianyancha.com/services/open/stock/list': 'TY_014',
    'https://api.enterpriseservice.cn/mini-program-index-api/third_info/company_financing': 'ID_016',
    'https://api.enterpriseservice.cn/mini-program-index-api/jindiao/report/jindiao_company_analysis/detail': 'ID_017',
    'http://open.api.tianyancha.com/services/open/jr/courtRegister/2.0': 'TY_018',
    'https://api.enterpriseservice.cn/mini-program-index-api/third_info/case_filing': 'RPA_019',
    'http://open.api.tianyancha.com/services/open/ps/news/2.0': 'TY_021',
    'https://api.wfq2020.com/wuneng-web-api/v2/api/qxb/forward/api-1057': 'RPA_022',
    'http://open.api.tianyancha.com/services/v4/open/human/zhixinginfo': 'TY_023',
    'https://api.enterpriseservice.cn/mini-program-index-api/third_info/defaulter_person_check': 'RPA_024',
    'http://open.api.tianyancha.com/services/open/ipr/score': 'JH_026',
    'https://api.wfq2020.com/wuneng-web-api/v2/api/tax/taxMerge/v3': 'RPA_027',
    'https://api.wfq2020.com/wuneng-web-api/v2/api/invoice/getInvoiceMergeList': 'RPA_028',
    'https://api.enterpriseservice.cn/mini-program-index-api/indexes/product_match_info': 'ID_029',
    'https://api.enterpriseservice.cn/mini-program-index-api/indexes/multipoint_info': 'ID_030',
    'https://api.enterpriseservice.cn/mini-program-index-api/indexes/company_basic_info': 'ID_031',
    'https://api.enterpriseservice.cn/mini-program-index-api/ai_tax/report/tax_risk_professional/pdf_detail': 'ID_032',
    'https://api.enterpriseservice.cn/mini-program-index-api/third_info/blur_basic_detail': 'RPA_033',
    'https://api.enterpriseservice.cn/mini-program-index-api/panoramic_report/report/panoramic_report/pdf': 'ID_034',
    'https://api.enterpriseservice.cn/mini-program-index-api/ai_tax/report/tax_risk_professional/pdf': 'ID_035',
    'https://api.enterpriseservice.cn/mini-program-index-api/ai_tax/report/tax_risk_v2/pdf': 'ID_036',
    'https://api.enterpriseservice.cn/mini-program-index-api/invest_jindiao/report/invest_jindiao_analysis/document': 'ID_037',
    'https://api.enterpriseservice.cn/mini-program-index-api/jindiao/report/jindiao_company_analysis/pdf': 'ID_038',
    'https://api.enterpriseservice.cn/mini-program-index-api/jindiao_supplier/report/jindiao_supplier_analysis/pdf': 'ID_039',
    'https://api.enterpriseservice.cn/mini-program-index-api/indexes/finance_report/pdf': 'ID_040',
    'https://api.enterpriseservice.cn/mini-program-index-api/fiscal_subsidies/report/fiscal_subsidies_analysis/document': 'ID_041',
    'https://api.enterpriseservice.cn/mini-program-index-api/business_strategy/report/business_strategy_analysis'
    '/qqqm_pdf': 'ID_042',
    'http://open.api.tianyancha.com/services/open/search/2.0': 'TY_043',
    'https://api.wfq2020.com/wuneng-web-api/v2/api/qxb/forward/api-1038': 'RPA_044',
    'http://open.api.tianyancha.com/services/open/ic/changeinfo/2.0': 'TY_015',
    'http://open.api.tianyancha.com/services/open/jr/judicialCase/2.0': 'TY_020',
    'http://open.api.tianyancha.com/services/open/ic/baseinfo/normal': 'TY_025',
    'http://open.api.tianyancha.com/services/open/ic/contact': 'TY_045',
    'http://open.api.tianyancha.com/services/open/ic/holder/2.0': 'TY_046',
    'http://open.api.tianyancha.com/services/open/ic/actualControl/3.0': 'TY_047',
    'http://open.api.tianyancha.com/services/open/cb/ipr/3.0': 'JH_048',
    'http://open.api.tianyancha.com/services/open/ipr/publicWeChat/2.0': 'TY_049',
    'http://open.api.tianyancha.com/services/v4/open/getPledgeReg': 'TY_050',
    'http://open.api.tianyancha.com/services/open/cb/ic/2.0': 'JH_051',
    'http://open.api.tianyancha.com/services/open/mr/landMortgage/2.0': 'TY_052',
    'http://open.api.tianyancha.com/services/open/mr/ownTax/2.0': 'TY_053',
    'http://open.api.tianyancha.com/services/open/mr/taxContravention/2.0': 'TY_054',
    'http://open.api.tianyancha.com/services/v4/open/publicNotice': 'TY_055',
    'http://open.api.tianyancha.com/services/open/cb/judicial/2.0': 'JH_056',
    'http://open.api.tianyancha.com/services/v4/open/human/consumptionRestriction': 'TY_057',
    'http://open.api.tianyancha.com/services/open/jr/bankruptcy/2.0': 'TY_058',
    'http://open.api.tianyancha.com/services/open/jr/endCase/2.0': 'TY_059',
    'http://open.api.tianyancha.com/services/open/mr/inquiryEvaluation/2.0': 'TY_060',
    'http://open.api.tianyancha.com/services/open/mr/judicialSale/3.0': 'TY_061',
    'http://open.api.tianyancha.com/services/open/m/bids/2.0': 'TY_062',
    'http://open.api.tianyancha.com/services/open/cd/findHistoryRongzi/2.0': 'TY_063',
    'https://api.wfq2020.com/wuneng-web-api/v2/api/huacheng/analysis': 'ID_064',
    'http://open.api.tianyancha.com/services/v4/open/logo': 'TY_065',
    'https://api.wfq2020.com/wuneng-web-api/v2/api/tax/analysis/service/01': 'ID_066',
    'http://open.api.tianyancha.com/services/open/ic/baseinfoV2/2.0': 'TY_067',

    'http://open.api.tianyancha.com/services/open/jr/zhixinginfo/2.0': 'TY_839',
    'http://open.api.tianyancha.com/services/open/jr/lawSuit/3.0': 'TY_1114',
    'http://open.api.tianyancha.com/services/open/stock/balanceSheet/2.0': 'TY_972',
    'http://open.api.tianyancha.com/services/open/stock/profit/2.0': 'TY_971',
    'http://open.api.tianyancha.com/services/open/mr/punishmentInfo/3.0': 'TY_1124',
    'http://open.api.tianyancha.com/services/open/mr/illegalinfo/2.0': 'TY_846',
    'http://open.api.tianyancha.com/services/open/mr/abnormal/2.0': 'TY_848',
    'http://open.api.tianyancha.com/services/v4/open/equityRatio': 'TY_453',
}

INITIAL_API_COST_DATA = [
    {
        'app_call_id': 'RPA_001',
        'url_name': '税据BASIC接口',
        'cost': 20
    },
    {
        'app_call_id': 'RPA_002',
        'url_name': '票据BASIC接口',
        'cost': 20
    },
    {
        'app_call_id': 'ID_003',
        'url_name': '企业全景报告接口-企业综合评级',
        'cost': 20
    },
    {
        'app_call_id': 'ID_004',
        'url_name': '投资尽调报告-企业价值评估',
        'cost': 20
    },
    {
        'app_call_id': 'ID_005',
        'url_name': '税务风险报告-通用版-税务风险分析',
        'cost': 20
    }, {
        'app_call_id': 'ID_006',
        'url_name': '经营参谋报告接口-大客户流失风险/供应商集中风险/产品/服务质量风险',
        'cost': 20
    }, {
        'app_call_id': 'ID_007',
        'url_name': '财政补贴报告接口-可匹配优惠政策',
        'cost': 20
    }, {
        'app_call_id': 'RPA_008',
        'url_name': '工商年报',
        'cost': 0.2
    }, {
        'app_call_id': 'RPA_009',
        'url_name': '实际控制人',
        'cost': 1
    }, {
        'app_call_id': 'RPA_010',
        'url_name': '实际受益人',
        'cost': 2
    }, {
        'app_call_id': 'RPA_011',
        'url_name': '查询三方公司相关信息',
        'cost': 0.1
    }, {
        'app_call_id': 'TY_012',
        'url_name': '天眼查资质证书',
        'cost': 0.15
    }, {
        'app_call_id': 'RPA_013',
        'url_name': '微风企查询资质证书',
        'cost': 0.15
    }, {
        'app_call_id': 'TY_014',
        'url_name': '上市公司',
        'cost': 0.15
    },
    {
        'app_call_id': 'TY_015',
        'url_name': '天眼查变更记录',
        'cost': 0.15
    }, {
        'app_call_id': 'ID_016',
        'url_name': '融资服务报告接口-股权融资情况',
        'cost': 20
    }, {
        'app_call_id': 'ID_017',
        'url_name': '企业尽调报告-供应商客户情况-三大报表',
        'cost': 20
    }, {
        'app_call_id': 'TY_018',
        'url_name': '天眼查立案查询',
        'cost': 0.15
    }, {
        'app_call_id': 'RPA_019',
        'url_name': '微风企查询立案信息',
        'cost': 0.15
    },
    {
        'app_call_id': 'TY_020',
        'url_name': '天眼查司法解析',
        'cost': 0.15
    },
    {
        'app_call_id': 'TY_021',
        'url_name': '天眼查新闻舆情',
        'cost': 0.15
    }, {
        'app_call_id': 'RPA_022',
        'url_name': '微风企舆情',
        'cost': 0.15
    }, {
        'app_call_id': 'TY_023',
        'url_name': '天眼查被执行人查询',
        'cost': 0.15
    }, {
        'app_call_id': 'RPA_024',
        'url_name': '微风企被执行人查询',
        'cost': 1

    },
    {
        'app_call_id': 'TY_025',
        'url_name': '天眼查企业工商信息',
        'cost': 0.15

    },
    {
        'app_call_id': 'JH_026',
        'url_name': '天眼查企业科创分',
        'cost': 0.3

    },
    {
        'app_call_id': 'RPA_027',
        'url_name': '微风企税务V3接口',
        'cost': 20

    },
    {
        'app_call_id': 'RPA_028',
        'url_name': '税票据分析接口-v2.24',
        'cost': 20

    },
    {
        'app_call_id': 'ID_029',
        'url_name': '融资服务报告-银行推荐',
        'cost': 20

    },
    {
        'app_call_id': 'ID_030',
        'url_name': '融资服务报告-融资匹配记录',
        'cost': 20

    },
    {
        'app_call_id': 'ID_031',
        'url_name': '融资服务报告-公司信贷记录',
        'cost': 20

    },
    {
        'app_call_id': 'ID_032',
        'url_name': '税务风险报告-税优版-税收风险',
        'cost': 20

    },
    {
        'app_call_id': 'RPA_033',
        'url_name': '微风企企业模糊查询',
        'cost': 0.5

    },
    {
        'app_call_id': 'ID_034',
        'url_name': '企业全景报告PDF',
        'cost': 20

    },
    {
        'app_call_id': 'ID_035',
        'url_name': '税务风险报告-税优版PDF',
        'cost': 20

    },
    {
        'app_call_id': 'ID_036',
        'url_name': '税务风险报告-通用版PDF',
        'cost': 20

    },
    {
        'app_call_id': 'ID_037',
        'url_name': '投资尽调报告PDF',
        'cost': 20

    },
    {
        'app_call_id': 'ID_038',
        'url_name': '企业尽调报告PDF',
        'cost': 20

    },
    {
        'app_call_id': 'ID_039',
        'url_name': '供应商尽调报告PDF',
        'cost': 20

    },
    {
        'app_call_id': 'ID_040',
        'url_name': '获取融资服务报告PDF',
        'cost': 20

    },
    {
        'app_call_id': 'ID_041',
        'url_name': '财政补贴文档报告PDF',
        'cost': 20

    },
    {
        'app_call_id': 'ID_042',
        'url_name': '经营参谋报告PDF',
        'cost': 20

    },
    {
        'app_call_id': 'TY_043',
        'url_name': '天眼查模糊搜索',
        'cost': 0.15

    },
    {
        'app_call_id': 'RPA_044',
        'url_name': '工商照面',
        'cost': 0.1

    },
    {
        'app_call_id': 'TY_045',
        'url_name': '联系人信息',
        'cost': 0.15

    }, {
        'app_call_id': 'TY_046',
        'url_name': '股东信息',
        'cost': 0.15

    }, {
        'app_call_id': 'TY_047',
        'url_name': '疑似实际控制人',
        'cost': 0.15

    }, {
        'app_call_id': 'JH_048',
        'url_name': '知识产权',
        'cost': 0.3

    }, {
        'app_call_id': 'TY_049',
        'url_name': '微信公众号信息',
        'cost': 0.15

    }, {
        'app_call_id': 'TY_050',
        'url_name': '知识产权出质',
        'cost': 0.15

    }, {
        'app_call_id': 'JH_051',
        'url_name': '工商信息',
        'cost': 0.3

    }, {
        'app_call_id': 'TY_052',
        'url_name': '土地抵押',
        'cost': 0.15

    }, {
        'app_call_id': 'TY_053',
        'url_name': '欠税公告',
        'cost': 0.15

    }, {
        'app_call_id': 'TY_054',
        'url_name': '税收违法',
        'cost': 0.15

    }, {
        'app_call_id': 'TY_055',
        'url_name': '公示催告',
        'cost': 0.15

    }, {
        'app_call_id': 'JH_056',
        'url_name': '司法风险',
        'cost': 0.3

    }, {
        'app_call_id': 'TY_057',
        'url_name': '限制消费令',
        'cost': 0.15

    }, {
        'app_call_id': 'TY_058',
        'url_name': '破产重整',
        'cost': 0.15

    }, {
        'app_call_id': 'TY_059',
        'url_name': '终本案件',
        'cost': 0.15

    }, {
        'app_call_id': 'TY_060',
        'url_name': '询价评估',
        'cost': 0.15

    }, {
        'app_call_id': 'TY_061',
        'url_name': '司法拍卖',
        'cost': 0.15

    }, {
        'app_call_id': 'TY_062',
        'url_name': '企业招投标信息',
        'cost': 0.15

    }, {
        'app_call_id': 'TY_063',
        'url_name': '融资历史',
        'cost': 0.15

    },
{
        'app_call_id': 'ID_064',
        'url_name': '税票分析接口-v2.24',
        'cost': 20

    }
        , {
        'app_call_id': 'TY_065',
        'url_name': '天眼查无水印logo',
        'cost': 0.15
    }
    , {
        'app_call_id': 'ID_066',
        'url_name': '税务分析',
        'cost': 20
    },
    {
        'app_call_id': 'TY_067',
        'url_name': '企业基本信息（含企业联系方式）',
        'cost': 0.15
    },
]
