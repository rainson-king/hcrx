from typing import Any, Dict, Optional, List, Tuple
import os
import httpx


def _build_company_summary(preview: Dict[str, Any]) -> str:
    """
    根据提取好的 preview 字段，生成用于融资/风控场景的中文描述文案。
    仅在字段存在时拼接，避免出现 None。
    """
    parts: List[str] = []

    name = preview.get("name")
    reg_status = preview.get("regStatus")
    industry = preview.get("industry")

    if name:
        base = f"企业名称：{name}"
        if reg_status:
            base += f"，当前状态：{reg_status}"
        if industry:
            base += f"，所属行业：{industry}"
        parts.append(base + "。")

    # 注册资本 & 实缴资本
    reg_cap = preview.get("regCapital")
    reg_cap_cur = preview.get("regCapitalCurrency")
    actual_cap = preview.get("actualCapital")
    actual_cap_cur = preview.get("actualCapitalCurrency")

    if reg_cap:
        s = f"注册资本：{reg_cap}"
        if reg_cap_cur:
            s += f"（币种：{reg_cap_cur}）"
        parts.append(s + "。")

    if actual_cap:
        s = f"实缴资本：{actual_cap}"
        if actual_cap_cur:
            s += f"（币种：{actual_cap_cur}）"
        s += "，一定程度上反映了股东真实出资与资金实力。"
        parts.append(s)

    # 综合评分
    score = preview.get("percentileScore")
    if score is not None:
        parts.append(f"平台综合评分（percentileScore）：{score}，可作为基础信用与经营情况的参考指标。")

    # 员工规模
    staff_range = preview.get("staffNumRange")
    staff_num = preview.get("socialStaffNum")
    if staff_range or staff_num is not None:
        s = "员工规模："
        if staff_range:
            s += f"{staff_range}"
        if staff_num is not None:
            s += ("；" if staff_range else "") + f"参保人数约 {staff_num} 人"
        s += "，用于评估企业实际运营规模与用工稳定性。"
        parts.append(s)

    # 小微企业（兼容多种取值）
    is_micro = preview.get("isMicroEnt")
    if is_micro is not None:
        truthy = {1, True, "1", "是", "Y", "y", "yes", "Yes"}
        falsy = {0, False, "0", "否", "N", "n", "no", "No"}
        if is_micro in truthy:
            parts.append("企业类型：符合小微企业特征，可关注相关贴息、担保、普惠金融等政策工具。")
        elif is_micro in falsy:
            parts.append("企业类型：非小微企业，可参考常规模块或中大型企业融资产品。")

    # 行业分层
    layer_parts = [x for x in (preview.get("industryBig"),
                               preview.get("industryMiddle"),
                               preview.get("industrySmall")) if x]
    if layer_parts:
        parts.append("行业分层：" + " / ".join(layer_parts) + "，便于进行精细化行业准入与风险分层管理。")

    # 标签
    tags = preview.get("tagsAll") or []
    tag_names: List[str] = []
    if isinstance(tags, list) and tags:
        for t in tags:
            if isinstance(t, dict) and "name" in t:
                tag_names.append(str(t.get("name")))
            else:
                tag_names.append(str(t))
    if tag_names:
        parts.append("行业/风险标签：" + "、".join(tag_names) + "。")

    # 经营范围
    scope = preview.get("businessScope")
    if scope:
        parts.append(f"经营范围摘要：{scope}（用于判断主营业务合规性及与申报融资项目的一致性）。")

    return " ".join(parts) if parts else "未获取到足够的公司关键信息，请检查企业代码或接口返回。"


async def async_get_company_baseinfo(
    company_code: str,
    *,
    base_url: str = "http://open.api.tianyancha.com/services/open/ic/baseinfoV2/2.0",
    timeout: float = 10.0,
    client: Optional["httpx.AsyncClient"] = None,
) -> Tuple[Optional[Dict[str, Any]], Optional[str], Optional[str]]:
    """
    天眼查 baseinfoV2 异步查询。
    返回: (preview, industry, summary)
      - 成功: (preview_dict, industry_str或None, 中文摘要)
      - 失败: (None, None, None)
    """
    # token 优先级：参数 > 环境变量；缺失则失败
    token = "cbe408f0-a5ff-4ef7-a400-35577bf51bb2"
    if not token:
        return None, None, None

    created_client = False
    if client is None:
        client = httpx.AsyncClient(timeout=timeout)
        created_client = True

    try:
        resp = await client.get(
            base_url,
            params={"keyword": company_code},
            headers={"Authorization": token},
        )
        if not (200 <= resp.status_code < 300):
            return None, None, None

        try:
            raw = resp.json()
        except Exception:
            return None, None, None

        if not isinstance(raw, dict) or raw.get("error_code") != 0:
            return None, None, None

        result = raw.get("result") or {}
        industry_all = result.get("industryAll") or {}
        raw_tags = result.get("tags")

        if isinstance(raw_tags, list):
            tags_all = raw_tags
        elif isinstance(raw_tags, str):
            tags_all = [t for t in raw_tags.split(";") if t]
        else:
            tags_all = []

        # 组装预览字段（只保留你关心的）
        preview: Dict[str, Any] = {
            "name": result.get("name"),
            "id": result.get("id"),
            "creditCode": result.get("creditCode"),
            "regNumber": result.get("regNumber"),
            "regStatus": result.get("regStatus"),
            "regCapital": result.get("regCapital"),
            "regCapitalCurrency": result.get("regCapitalCurrency"),
            "actualCapital": result.get("actualCapital"),
            "actualCapitalCurrency": result.get("actualCapitalCurrency"),
            "percentileScore": result.get("percentileScore"),
            "staffNumRange": result.get("staffNumRange"),
            "socialStaffNum": result.get("socialStaffNum"),
            "industry": result.get("industry"),
            "isMicroEnt": result.get("isMicroEnt"),
            "businessScope": result.get("businessScope"),
            "estiblishTime": result.get("estiblishTime"),
            "industryBig": industry_all.get("categoryBig"),
            "industryMiddle": industry_all.get("categoryMiddle"),
            "industrySmall": industry_all.get("categorySmall"),
            "tagsAll": tags_all if isinstance(tags_all, list) else [],
        }

        industry = preview.get("industry")
        summary = _build_company_summary(preview)
        return preview, industry, summary

    except Exception:
        return None, None, None

    finally:
        if created_client:
            await client.aclose()
