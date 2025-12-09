from datetime import datetime
from typing import List, Dict
import json
import asyncio

from module_muti_agent.product_info.product_details import product_info

async def get_operating_years(establish_timestamp_ms):
    """计算经营年限"""
    if not establish_timestamp_ms:
        return 0
    establish_date = datetime.fromtimestamp(establish_timestamp_ms / 1000)
    now = datetime.now()
    years = (now - establish_date).days / 365.0
    return years

async def check_semantic_match(required_tag, company):
    """
    语义匹配逻辑
    """
    # 构建企业全量文本画像
    company_text = (
        str(company.get('name', '')) + 
        str(company.get('tags', '')) + 
        str(company.get('industry', '')) + 
        str(company.get('businessScope', '')) + 
        str(company.get('regLocation', '')) +
        str(company.get('city', ''))
    ).lower()
    
    req = required_tag.lower()
    
    # 1. 直接文本匹配
    if req in company_text:
        return True
        
    # 2. 逻辑推断: 科技/科创
    if req in ['科创企业', '科技型小微', '高新技术', '科技型小微企业']:
        tech_keywords = ['软件', '信息技术', '人工智能', '研发', '技术开发', '区块链', 'data', 'technology']
        for kw in tech_keywords:
            if kw in company_text:
                return True
                
    # 3. 逻辑推断: 小微企业
    if req in ['小微企业', '小微']:
        if company.get('isMicroEnt') == 1 or '小微' in str(company.get('tags', '')):
            return True
            
    # 4. 逻辑推断: 北京本地
    if req in ['北京企业']:
        if '北京' in str(company.get('city', '')) or '北京' in str(company.get('regLocation', '')):
            return True
            
    # 5. 逻辑推断: 信用贷 (默认无抵押偏好即匹配)
    if req == '信用贷':
        return True 
        
    return False

def format_products_for_llm(products: List[Dict], max_items: int = 5) -> str:
    """
    把产品列表压缩成给 LLM 看的自然语言说明。
    只保留对决策有帮助的核心字段，并控制整体长度。
    """
    if not products:
        return "当前没有匹配到任何融资产品。"

    blocks = []
    for idx, p in enumerate(products[:max_items], start=1):
        bank = (p.get("bank") or "").strip() or "某银行"
        name = p.get("product_name") or p.get("product") or "未命名产品"
        score = p.get("score")
        max_amount = p.get("max_amount") or "-"
        rate = p.get("interest_rate") or "-"
        term = p.get("loan_term") or "-"
        target = (p.get("target_customer") or "").strip()
        conditions = (p.get("conditions") or "").strip()
        guarantee = (p.get("guarantee_method") or "").strip()
        special = (p.get("special_policy") or "").strip()

        # 适当截断特别长的字段，避免 prompt 过长
        def shorten(text: str, max_len: int = 120) -> str:
            text = text.replace("\n", "；").replace("  ", " ")
            return text if len(text) <= max_len else text[:max_len].rstrip("；、，。") + "..."

        target_s = shorten(target, 80) if target else ""
        cond_s = shorten(conditions, 120) if conditions else ""
        special_s = shorten(special, 80) if special else ""

        # 匹配分可有可无，看你后面 prompt 里是否用到
        score_part = f"（内部匹配分：{score}）" if score is not None else ""

        block_lines = [
            f"{idx}. {bank} 的「{name}」{score_part}",
            f"   参考额度：{max_amount}；参考利率：{rate}；贷款期限：{term}",
        ]
        if target_s:
            block_lines.append(f"   适用客户：{target_s}")
        if cond_s:
            block_lines.append(f"   主要准入条件：{cond_s}")
        if guarantee:
            block_lines.append(f"   担保方式：{guarantee}")
        if special_s:
            block_lines.append(f"   产品特点：{special_s}")

        blocks.append("\n".join(block_lines))

    header = "【候选融资产品简要说明】\n下面是系统筛选出的若干贷款产品，请在这些信息基础上帮我挑选最合适的 1–2 个：\n"
    return header + "\n\n".join(blocks)


async def calculate_relevance_score(product, company):
    """
    计算匹配分数
    """
    score = 100
    
    # --- A. P0 Blockers (硬性拦截) ---
    # 1. 经营年限 (estiblishTime)
    op_years = await get_operating_years(company.get('estiblishTime'))
    min_years = product['p0_blockers']['min_operating_years']
    if op_years < min_years:
        return -1, f"经营年限不足 (需{min_years}年，实际{op_years:.1f}年)"
    
    # 2. 经营状态 (regStatus)
    current_status = company.get('regStatus', '')
    if current_status not in product['p0_blockers']['allowed_reg_status']:
        return -1, f"经营状态不符 ({current_status})"
        
    # --- B. 特征匹配评分 (Soft Scoring) ---
    req_tags = product['feature_tags']['required']
    match_logic = product['feature_tags']['match_logic']
    
    matched_req_count = 0
    missing_req_tags = []
    
    for tag in req_tags:
        if await check_semantic_match(tag, company):
            matched_req_count += 1
        else:
            missing_req_tags.append(tag)
            
    # 逻辑判定与扣分
    if match_logic == 'AND':
        if matched_req_count < len(req_tags):
            score -= 60 
            # 关键资质缺失严重扣分
            if any(t in ['专精特新', '小巨人', '高新技术企业', '核心企业推荐', '房产抵押'] for t in missing_req_tags):
                score -= 100 
    elif match_logic == 'OR':
        if matched_req_count == 0:
            score -= 50
            if any(t in ['专精特新', '小巨人'] for t in req_tags):
                 score -= 50
    
    # 加分项
    score += matched_req_count * 10
    
    # 优选标签
    for tag in product['feature_tags']['preferred']:
        if await check_semantic_match(tag, company):
            score += 5
            
    # 额外行业加分
    prod_name = product['product_name']
    company_industry = str(company.get('industry', ''))
    if any(k in prod_name for k in ['科创', '创新', '数据', 'e贷']):
        if '软件' in company_industry or '信息技术' in company_industry:
            score += 5
            
    # 额外本地银行加分
    company_city = str(company.get('city', ''))
    if product['bank_name'] == '北京银行' and '北京' in company_city:
        score += 5
        
    return score, "匹配成功"

async def rank_products_by_relevance(products_data, company_data):
    """
    根据企业信息和产品数据，返回按匹配分数排序的前3个产品
    """
    ranked_products = []

    for p in products_data:
        score, reason = await calculate_relevance_score(p, company_data)
        if score > 0:
            ranked_products.append({
                'bank': p['bank_name'],
                'product': p['product_name'],
                'score': score,
                'reason': reason
            })

    ranked_products.sort(key=lambda x: x['score'], reverse=True)
    top_5 = ranked_products[:5]
    final_results = fetch_product_details(top_5, product_info)
    products_for_llm = format_products_for_llm(final_results)
    print(products_for_llm)
    product_names = []
    for p in final_results:
        name = p.get("product") or ""
        if name:
            product_names.append(name)
    names_str = "、".join(product_names)
    print(names_str)

    return top_5, final_results, products_for_llm, names_str


def fetch_product_details(query_list, source_data):
    final_results = []

    for query in query_list:
        # 3.1 数据清洗（去除空格，统一格式）
        q_bank = query['bank'].strip()
        q_product = query['product'].strip()
        
        # 提取核心产品名（去除括号内的内容，如 " (线上)"，以便进行模糊匹配）
        # 例如："科创贷 (线下版)" -> "科创贷"
        q_product_core = q_product.split('(')[0].split('（')[0].strip()

        matched_item = None

        for item in source_data:
            s_bank = item['bank'].strip()
            s_product = item['product_name'].strip()
            
            # 逻辑 A: 银行名一致 + 产品名包含核心词
            # (处理 " 北京银行" 和 "科创贷 (线下版)" vs "科创贷/科技贷")
            if q_bank == s_bank and q_product_core in s_product:
                matched_item = item
                break
            
            # 逻辑 B: 特殊情况处理 - 银行名不一致但产品名高度独特
            # (处理你输入中 "北京农商银行" 但数据库是 "北京银行" 的 "新创信e贷" 情况)
            if q_product_core in s_product and len(q_product_core) > 4:
                # 如果产品名很长且匹配，即使银行名不对也暂时认为是同一产品
                matched_item = item
                break
                
            # 逻辑 C: 尝试反向匹配 (数据库名在查询名中)
            if q_bank == s_bank and s_product in q_product:
                matched_item = item
                break

        if matched_item:
            # 合并两个字典的信息
            # 把数据库里的详细信息加到查询结果中
            merged_info = {**query, **matched_item} 
            final_results.append(merged_info)
        else:
            # 如果没找到，保留原信息并标记
            query['details'] = "未在数据库中找到对应详细信息"
            final_results.append(query)

    return final_results

