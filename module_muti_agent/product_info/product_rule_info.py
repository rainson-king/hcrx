# TODO
# 产品相应的信息应该从数据库中获取，目前没有结构化的数据和自动化处理流程

product_info_required = [
  {
    "bank_name": "北京银行",
    "product_name": "领航e贷",
    "p0_blockers": {
      "min_operating_years": 1,
      "allowed_reg_status": ["存续", "在业", "正常"],
      "block_reason": "需成立满1年；借款人及法体、实控人未列入失信被执行人；需为'专精特新'或'小巨人'等清单内企业"
    },
    "feature_tags": {
      "required": ["专精特新", "小巨人", "高新技术企业"],
      "preferred": ["科创企业"],
      "match_logic": "OR",
      "source_field": "tags"
    }
  },
  {
    "bank_name": "北京银行",
    "product_name": "文旅e贷",
    "p0_blockers": {
      "min_operating_years": 1,
      "allowed_reg_status": ["存续", "在业", "正常"],
      "block_reason": "需成立满1年；北京文旅局及相关部门提供的白名单企业；无不良信用记录"
    },
    "feature_tags": {
      "required": ["文旅企业", "文化产业", "旅游产业"],
      "preferred": ["白名单"],
      "match_logic": "AND",
      "source_field": "tags"
    }
  },
  {
    "bank_name": "北京银行",
    "product_name": "金粒e贷",
    "p0_blockers": {
      "min_operating_years": 1,
      "allowed_reg_status": ["存续", "在业", "正常"],
      "block_reason": "需成立满1年；纳税及知识产权信息良好；企业及关联人无失信记录；近2年不超3累6"
    },
    "feature_tags": {
      "required": ["纳税诚信", "知识产权"],
      "preferred": ["高新技术企业"],
      "match_logic": "OR",
      "source_field": "tags"
    }
  },
  {
    "bank_name": "北京银行",
    "product_name": "创新积分贷",
    "p0_blockers": {
      "min_operating_years": 1,
      "allowed_reg_status": ["存续", "在业", "正常"],
      "block_reason": "需成立满1年；应用'企业创新积分制'评价体系；特定高新区内企业"
    },
    "feature_tags": {
      "required": ["企业创新积分", "高新区企业"],
      "preferred": [],
      "match_logic": "AND",
      "source_field": "tags"
    }
  },
  {
    "bank_name": "北京银行",
    "product_name": "普惠贷",
    "p0_blockers": {
      "min_operating_years": 1,
      "allowed_reg_status": ["存续", "在业", "正常"],
      "block_reason": "需成立满1年；小微企业；非建筑业；近半年查询次数不超10次"
    },
    "feature_tags": {
      "required": ["小微企业"],
      "preferred": [],
      "match_logic": "AND",
      "source_field": "tags"
    }
  },
  {
    "bank_name": "北京银行",
    "product_name": "科创e贷",
    "p0_blockers": {
      "min_operating_years": 1,
      "allowed_reg_status": ["存续", "在业", "正常"],
      "block_reason": "需成立满1年；初创期科技型小微企业；企业信用记录良好"
    },
    "feature_tags": {
      "required": ["初创期", "科技型小微企业", "高新技术"],
      "preferred": [],
      "match_logic": "AND",
      "source_field": "tags"
    }
  },
  {
    "bank_name": "北京银行",
    "product_name": "抵押快贷",
    "p0_blockers": {
      "min_operating_years": 1,
      "allowed_reg_status": ["存续", "在业", "正常"],
      "block_reason": "需成立满1年；提供住宅、别墅、商用房等抵押物；无当前逾期"
    },
    "feature_tags": {
      "required": ["房产抵押", "有资产"],
      "preferred": [],
      "match_logic": "AND",
      "source_field": "tags"
    }
  },
  {
    "bank_name": "农业银行",
    "product_name": "微捷贷",
    "p0_blockers": {
      "min_operating_years": 1,
      "allowed_reg_status": ["存续", "在业", "正常"],
      "block_reason": "需依法设立经营情况良好；无不良信用记录；企业信用等级BBB-级以上或评分350分以上"
    },
    "feature_tags": {
      "required": ["信用贷", "纳税良好"],
      "preferred": ["小微企业"],
      "match_logic": "AND",
      "source_field": "tags"
    }
  },
  {
    "bank_name": "农业银行",
    "product_name": "链捷贷",
    "p0_blockers": {
      "min_operating_years": 1,
      "allowed_reg_status": ["存续", "在业", "正常"],
      "block_reason": "需核心企业推荐；获得农行短信息码；企业信用等级BBB-级以上或评分351分以上"
    },
    "feature_tags": {
      "required": ["供应链", "核心企业推荐"],
      "preferred": ["农户", "个体工商户", "小微企业"],
      "match_logic": "AND",
      "source_field": "tags"
    }
  },
  {
    "bank_name": "农业银行",
    "product_name": "快捷贷 (抵押e贷)",
    "p0_blockers": {
      "min_operating_years": 1,
      "allowed_reg_status": ["存续", "在业", "正常"],
      "block_reason": "需提供符合要求的房产抵押；信用记录良好；企业信用等级BBB-级以上或评分352分以上"
    },
    "feature_tags": {
      "required": ["房产抵押", "有资产"],
      "preferred": ["小微企业"],
      "match_logic": "AND",
      "source_field": "tags"
    }
  },
  {
    "bank_name": "农业银行",
    "product_name": "续捷e贷",
    "p0_blockers": {
      "min_operating_years": 1,
      "allowed_reg_status": ["存续", "在业", "正常"],
      "block_reason": "仅限符合新发放贷款条件的存量小微企业；解决“过桥”难题；企业信用等级BBB-级以上或评分353分以上"
    },
    "feature_tags": {
      "required": ["续贷", "无还本续贷"],
      "preferred": ["老客户"],
      "match_logic": "AND",
      "source_field": "tags"
    }
  },
  {
    "bank_name": "农业银行",
    "product_name": "简式贷",
    "p0_blockers": {
      "min_operating_years": 1,
      "allowed_reg_status": ["存续", "在业", "正常"],
      "block_reason": "需提供抵（质）押担保；用于生产经营过程中的流动资金；企业信用等级BBB-级以上或评分354分以上"
    },
    "feature_tags": {
      "required": ["流动资金", "抵押担保"],
      "preferred": [],
      "match_logic": "OR",
      "source_field": "tags"
    }
  },
  {
    "bank_name": "农业银行",
    "product_name": "科创贷",
    "p0_blockers": {
      "min_operating_years": 1,
      "allowed_reg_status": ["存续", "在业", "正常"],
      "block_reason": "纳入各级政府风险补偿基金支持范围；贷款家数（含农行）不超过4家；不涉及投资、房地产、金融行业"
    },
    "feature_tags": {
      "required": ["科创企业", "专精特新", "风险补偿基金"],
      "preferred": ["科技型中小企业"],
      "match_logic": "AND",
      "source_field": "tags"
    }
  },
  {
    "bank_name": "农业银行",
    "product_name": "工商置业贷",
    "p0_blockers": {
      "min_operating_years": 1,
      "allowed_reg_status": ["存续", "在业", "正常"],
      "block_reason": "需提供首付款证明材料；具有合法有效的物业购置合同；企业信用等级BBB-级以上或评分356分以上"
    },
    "feature_tags": {
      "required": ["购置房产", "商业用房"],
      "preferred": ["有资产"],
      "match_logic": "AND",
      "source_field": "tags"
    }
  },
  {
    "bank_name": "农业银行",
    "product_name": "工商租金贷",
    "p0_blockers": {
      "min_operating_years": 1,
      "allowed_reg_status": ["存续", "在业", "正常"],
      "block_reason": "需提供合法有效的物业租赁合同；出租方提供书面承诺；企业信用等级BBB-级以上或评分357分以上"
    },
    "feature_tags": {
      "required": ["支付租金", "租赁合同"],
      "preferred": [],
      "match_logic": "AND",
      "source_field": "tags"
    }
  },
  {
    "bank_name": "农业银行",
    "product_name": "工商经营贷",
    "p0_blockers": {
      "min_operating_years": 1,
      "allowed_reg_status": ["存续", "在业", "正常"],
      "block_reason": "用于企业经营中涉及的装修、维护、改造费用；企业信用等级BBB-级以上或评分358分以上"
    },
    "feature_tags": {
      "required": ["装修", "经营周转", "改造维护"],
      "preferred": [],
      "match_logic": "OR",
      "source_field": "tags"
    }
  },
  {
    "bank_name": "农业银行",
    "product_name": "银票通",
    "p0_blockers": {
      "min_operating_years": 1,
      "allowed_reg_status": ["存续", "在业", "正常"],
      "block_reason": "需提供拟质押的银行承兑汇票原件；具有真实的商品购销关系；企业信用等级BBB-级以上或评分359分以上"
    },
    "feature_tags": {
      "required": ["票据质押", "承兑汇票"],
      "preferred": [],
      "match_logic": "AND",
      "source_field": "tags"
    }
  },
  {
    "bank_name": "农业银行",
    "product_name": "智动贷",
    "p0_blockers": {
      "min_operating_years": 1,
      "allowed_reg_status": ["存续", "在业", "正常"],
      "block_reason": "正常经营生产过程中的资金流动周转；需抵押、质押或保证；企业信用等级BBB-级以上或评分360分以上"
    },
    "feature_tags": {
      "required": ["流动资金", "周转"],
      "preferred": ["自主循环"],
      "match_logic": "AND",
      "source_field": "tags"
    }
  },
  {
    "bank_name": "中国银行",
    "product_name": "企E贷·纳税信用类 (推测)",
    "p0_blockers": {
      "min_operating_years": 1,
      "allowed_reg_status": ["存续", "在业", "正常"],
      "block_reason": "成立1-2年以上；年销售>50万元，实缴税额>5000元；近2个月在他行申请不可超过2家（含本行），否则系统直拒；当前无司法诉讼"
    },
    "feature_tags": {
      "required": ["纳税A/B/M级", "线上办理"],
      "preferred": [],
      "match_logic": "AND",
      "source_field": "tags"
    }
  },
  {
    "bank_name": "中国银行",
    "product_name": "企E贷·结算类 (推测)",
    "p0_blockers": {
      "min_operating_years": 1,
      "allowed_reg_status": ["存续", "在业", "正常"],
      "block_reason": "需为中行白名单客户；在中行开户满1年；主要看结算量"
    },
    "feature_tags": {
      "required": ["白名单", "结算户"],
      "preferred": ["存量客户"],
      "match_logic": "AND",
      "source_field": "tags"
    }
  },
  {
    "bank_name": "中国银行",
    "product_name": "科创贷 (线下版)",
    "p0_blockers": {
      "min_operating_years": 2,
      "allowed_reg_status": ["存续", "在业", "正常"],
      "block_reason": "成立满2年；科创型企业；法人年龄20-65岁；近3个月查询不超6次"
    },
    "feature_tags": {
      "required": ["科创企业", "配偶免签"],
      "preferred": ["高新技术"],
      "match_logic": "AND",
      "source_field": "tags"
    }
  },
  {
    "bank_name": "中国银行",
    "product_name": "专精特新贷",
    "p0_blockers": {
      "min_operating_years": 1,
      "allowed_reg_status": ["存续", "在业", "正常"],
      "block_reason": "省级以上专精特新/小巨人/高企；近一年负债率<90%；近两年亏损比<40%；必须有研发费用支出"
    },
    "feature_tags": {
      "required": ["专精特新", "小巨人", "高新技术企业"],
      "preferred": ["研发投入"],
      "match_logic": "OR",
      "source_field": "tags"
    }
  },
  {
    "bank_name": "中国银行",
    "product_name": "北京创新积分贷 (京信贷)",
    "p0_blockers": {
      "min_operating_years": 1,
      "allowed_reg_status": ["存续", "在业", "正常"],
      "block_reason": "入选《北京市企业创新信用领跑企业名单》；近一年负债率<90%；近两年亏损比<40%；首贷户需征信显示贷款为0"
    },
    "feature_tags": {
      "required": ["北京企业", "创新领跑名单", "首贷"],
      "preferred": [],
      "match_logic": "AND",
      "source_field": "tags"
    }
  },
  {
    "bank_name": "中国银行",
    "product_name": "外贸贷/出口贷",
    "p0_blockers": {
      "min_operating_years": 2,
      "allowed_reg_status": ["存续", "在业", "正常"],
      "block_reason": "年出口额>500万美元；提供近2年海关数据；无外汇违规；近2年逾期不超6次；网贷不超过3笔"
    },
    "feature_tags": {
      "required": ["出口企业", "外贸", "海关数据"],
      "preferred": [],
      "match_logic": "AND",
      "source_field": "tags"
    }
  },
  {
    "bank_name": "北京农商银行",
    "product_name": "房抵e贷 (线上)",
    "p0_blockers": {
      "min_operating_years": 1,
      "allowed_reg_status": ["存续", "在业", "正常"],
      "block_reason": "经营满1年且近1年无变更；房产持有满1年；当前无逾期，近2年内无连3累6；非住宅抵押率不超过50%"
    },
    "feature_tags": {
      "required": ["房产抵押", "线上办理"],
      "preferred": ["小微企业", "住宅抵押"],
      "match_logic": "AND",
      "source_field": "tags"
    }
  },
  {
    "bank_name": "北京农商银行",
    "product_name": "房抵e贷 (线下)",
    "p0_blockers": {
      "min_operating_years": 0.5,
      "allowed_reg_status": ["存续", "在业", "正常"],
      "block_reason": "经营满6个月以上；房产持有满6个月；当前无逾期，近24个月累逾不超9，近12个月累逾不超6；非住宅抵押率不超过50%"
    },
    "feature_tags": {
      "required": ["房产抵押", "线下办理"],
      "preferred": ["长期贷款", "大额"],
      "match_logic": "AND",
      "source_field": "tags"
    }
  },
  {
    "bank_name": "北京农商银行",
    "product_name": "政采e贷 (线上)",
    "p0_blockers": {
      "min_operating_years": 1,
      "allowed_reg_status": ["存续", "在业", "正常"],
      "block_reason": "中标政府采购；与政府合作年限长于一年；无资产质量关注/不良类记录；无当前逾期"
    },
    "feature_tags": {
      "required": ["政府采购", "中标", "信用贷"],
      "preferred": [],
      "match_logic": "AND",
      "source_field": "tags"
    }
  },
  {
    "bank_name": "北京农商银行",
    "product_name": "科创e贷 (线上)",
    "p0_blockers": {
      "min_operating_years": 2,
      "allowed_reg_status": ["存续", "在业", "正常"],
      "block_reason": "持有'专精特新'证书；经营满2年；上年度净资产不能为负；无当前逾期及不良记录"
    },
    "feature_tags": {
      "required": ["专精特新", "科创企业", "信用贷"],
      "preferred": [],
      "match_logic": "AND",
      "source_field": "tags"
    }
  },
  {
    "bank_name": "北京农商银行",
    "product_name": "商票e贷 (线上)",
    "p0_blockers": {
      "min_operating_years": 0.5,
      "allowed_reg_status": ["存续", "在业", "正常"],
      "block_reason": "持有核心企业开具的商票；核心企业有准入额度；经营满6个月以上；无当前逾期"
    },
    "feature_tags": {
      "required": ["商票质押", "核心企业"],
      "preferred": [],
      "match_logic": "AND",
      "source_field": "tags"
    }
  },
  {
    "bank_name": "北京农商银行",
    "product_name": "订单e贷 (线上)",
    "p0_blockers": {
      "min_operating_years": 2,
      "allowed_reg_status": ["存续", "在业", "正常"],
      "block_reason": "核心企业推荐及有历史交易数据；持有核心企业未付款订单；成立满两年且纳税良好"
    },
    "feature_tags": {
      "required": ["订单融资", "供应链", "核心企业推荐"],
      "preferred": [],
      "match_logic": "AND",
      "source_field": "tags"
    }
  },
  {
    "bank_name": "北京农商银行",
    "product_name": "新创信e贷 (线上)",
    "p0_blockers": {
      "min_operating_years": 2,
      "allowed_reg_status": ["存续", "在业", "正常"],
      "block_reason": "核心企业（北京三甲医院、高校、军队等）推荐；经营满2年；实控人一年内未变更；有稳定合同"
    },
    "feature_tags": {
      "required": ["医院供应商", "高校供应商", "军队供应商", "核心企业推荐"],
      "preferred": ["小微企业"],
      "match_logic": "OR",
      "source_field": "tags"
    }
  }

]