#!/usr/bin/env python
# -*- coding: utf-8 -*-

"""
NLU - 意图识别模块

两阶段策略：
1）先调用 ONNX 意图分类服务（结构化分类器）
   - 若置信度 >= INTENT_API_THRESHOLD，则直接采用 ONNX 结果
2）否则调用大模型（LLM）做兜底判断

最终统一返回 IntentDetectionResult（见 nlu.intent_schema）。
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional, Union

import httpx
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import BaseMessage, SystemMessage

from module_muti_agent.nlu.prompts_intent import INTENT_DETECTION_PROMPT

from module_muti_agent.utils.dialog_utils import (
    format_history_for_prompt,
)
from module_muti_agent.nlu.intent_result_schema import (
    IntentDetectionResult,
    AllowedIntentLiteral,
)

from module_muti_agent.utils.nlu_utils import convert_to_bert_format
# ==============================================================
# 外部 ONNX 意图服务配置
# ==============================================================

# 你的 ONNX FastAPI 服务地址
INTENT_API_BASE = "http://js1.blockelite.cn:25594"
INTENT_API_PATH = "/predict"

# 置信度阈值：>= 该值则直接采用 ONNX 结果，不再调用大模型兜底
INTENT_API_THRESHOLD: float = 1.1

# ==============================================================
# 当前体系下的“二级中文意图”全集（与 AllowedIntentLiteral 保持一致）
# ==============================================================

ALLOWED_INTENTS: set[AllowedIntentLiteral] = {
    "申请类",
    "资格类",
    "额度测算类",
    "风险与复杂条件",
    "置换类",
    "产品要素咨询",
    "办理流程与材料",
    "方案对比",
    "企业价值评估",
    "政府补贴与政策查询",
    "行业融资环境咨询",
    "推销 / 广告 / 合作",
    "非企业融资相关 / 恶意骚扰",
    "转人工",
    "生成报告",
    "更换企业"
}

# ==============================================================
# ONNX intent_id → 二级中文意图映射
# ==============================================================

# 键是 ONNX 分类器返回的 intent_id（apply / eligibility / ...）
# 值是当前体系的 AllowedIntentLiteral
ONNX_INTENT_TO_HIGHLEVEL: Dict[str, AllowedIntentLiteral] = {
    # Level1: LoanApplicationAndEligibility
    "apply": "申请类",
    "eligibility": "资格类",
    "amount": "额度测算类",
    "risk_and_conditions": "风险与复杂条件",
    "refinance": "置换类",

    # Level1: ProductAndProcessInfo
    "product_info": "产品要素咨询",
    "process_info": "办理流程与材料",
    "plan_compare": "方案对比",

    # Level1: EnterpriseDiagnosticsAndTools
    "tool_value": "企业价值评估",
    "tool_subsidy": "政府补贴与政策查询",
    "industry_env": "行业融资环境咨询",

    # Level1: NonTargetUser
    "non_target_sales": "推销 / 广告 / 合作",
    "non_target": "非企业融资相关 / 恶意骚扰",
}


# ==============================================================
# 工具函数
# ==============================================================


def _normalize_previous_intent(previous_intent: str) -> str:
    """
    只接受 ALLOWED_INTENTS 中的值，其他情况一律视为 ""（无历史主意图）。
    """
    if previous_intent in ALLOWED_INTENTS:
        return previous_intent
    return ""


from typing import List, Union, Dict, Any, Optional

from langchain_core.messages import BaseMessage  # 如果你没用 langchain，可以删掉这个 import



async def _call_intent_api(text: str) -> Optional[Dict[str, Any]]:
    """
    调用外部 ONNX 意图识别服务：
    POST {INTENT_API_BASE}{INTENT_API_PATH}
    body: {"text": text}

    期望返回:
        {
          "text": "...",
          "intent": {
              "intent_id": "...",
              "intent_zh": "...",
              "level1_en": "...",
              "level1_zh": "...",
              "name_en": "...",
              "confidence": 0.93
          }
        }

    请求 / 解析失败时返回 None（交给大模型兜底）。
    """
    url = f"{INTENT_API_BASE}{INTENT_API_PATH}"

    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            resp = await client.post(url, json={"text": text})
        resp.raise_for_status()
        data = resp.json()
        return data
    except Exception as e:
        # 不抛错，记录日志即可，后续走 LLM 兜底
        print(f"[detect_intent] intent_api error: {e}")
        return None


# ==============================================================
# 主函数：ONNX 优先 + LLM 兜底
# ==============================================================


async def detect_intent(
    llm: BaseChatModel,
    messages: List[Union[BaseMessage, Dict[str, Any], str]],
    previous_intent: str,
) -> IntentDetectionResult:
    """
    企业融资对话 - 意图识别：

    1）优先调用 ONNX API（结构化分类器）：
        - 若调用成功且 confidence >= INTENT_API_THRESHOLD：
            直接采用 ONNX 结果，不再调用大模型
    2）否则调用大模型（LLM）做兜底判断（使用 INTENT_DETECTION_PROMPT）

    返回统一结构 IntentDetectionResult（见 nlu.intent_schema）。
    """

    normalized_prev_intent = _normalize_previous_intent(previous_intent)
    api_suggest: Optional[Dict[str, Any]] = None
    onnx_resp: Optional[Dict[str, Any]] = None

    # ================== 1. 先尝试调用 ONNX API ==================

    latest_utt = convert_to_bert_format(messages)
    if latest_utt:
        onnx_resp = await _call_intent_api(latest_utt)
        if onnx_resp and isinstance(onnx_resp, dict):
            intent_block = onnx_resp.get("intent") or {}
            onnx_intent_id = (intent_block.get("intent_id") or "").strip()
            onnx_conf_raw = intent_block.get("confidence", 0.0)

            try:
                onnx_conf = float(onnx_conf_raw)
            except (TypeError, ValueError):
                onnx_conf = 0.0

            # 将 ONNX intent_id 映射为当前体系的“二级中文意图”
            mapped_intent: AllowedIntentLiteral
            mapped_intent = ONNX_INTENT_TO_HIGHLEVEL.get(
                onnx_intent_id, "非企业融资相关 / 恶意骚扰"
            )
            if mapped_intent not in ALLOWED_INTENTS:
                mapped_intent = "非企业融资相关 / 恶意骚扰"

            # 1.1 置信度足够高 → 直接采用 ONNX 结果，不再走 LLM
            if onnx_conf >= INTENT_API_THRESHOLD:
                should_switch = (
                    not normalized_prev_intent
                    or normalized_prev_intent != mapped_intent
                )
                final_intent: AllowedIntentLiteral
                if normalized_prev_intent and not should_switch:
                    final_intent = normalized_prev_intent  # 视为上一轮意图延续
                else:
                    final_intent = mapped_intent

                result: IntentDetectionResult = {
                    "source": "onnx_api",
                    "onnx_raw": onnx_resp,
                    "onnx_intent_id": onnx_intent_id,
                    "new_intent": mapped_intent,
                    "final_intent": final_intent,
                    "should_switch": should_switch,
                    "confidence": onnx_conf,
                    "reason": (
                        f"ONNX 意图分类器高置信度预测 "
                        f"(intent_id={onnx_intent_id}, mapped={mapped_intent}, conf={onnx_conf:.3f})"
                    ),
                }
                return result

            # 1.2 置信度不够，高概率“有点像但没把握”，记录下来，后面 LLM 兜底时参考
            api_suggest = {
                "onnx_intent_id": onnx_intent_id,
                "onnx_mapped_intent": mapped_intent,
                "onnx_confidence": onnx_conf,
            }

    # ================== 2. 置信度不足 / API 不可用 → 走大模型兜底 ==================
    # 把对话历史渲染成 prompt 字符串

    prompt = INTENT_DETECTION_PROMPT.format(
        dialogue=messages,
        previous_intent = previous_intent
    )


    structured_llm = llm.with_structured_output(
        method="json_mode",
    )
    data: Dict[str, Any] = await structured_llm.ainvoke(
        [SystemMessage(content=prompt)]
    )
    print("[detect_intent][llm]", data, "previous_intent=", normalized_prev_intent)

    # 挂上 ONNX 调用信息，便于上层调试（可选）
    data.setdefault("source", "llm")
    if onnx_resp is not None:
        data.setdefault("onnx_raw", onnx_resp)
    if api_suggest is not None:
        data.setdefault("onnx_suggest", api_suggest)

    # 2.1 处理 new_intent（必须落在 ALLOWED_INTENTS 中）
    new_intent_raw = (data.get("new_intent") or "").strip()
    new_intent: AllowedIntentLiteral
    if new_intent_raw in ALLOWED_INTENTS:
        new_intent = new_intent_raw  # type: ignore[assignment]
    else:
        new_intent = "非企业融资相关 / 恶意骚扰"
    data["new_intent"] = new_intent

    # 2.2 处理 confidence
    conf_raw = data.get("confidence", 0.0)
    try:
        confidence = float(conf_raw)
    except (TypeError, ValueError):
        confidence = 0.0
    confidence = max(0.0, min(1.0, confidence))
    data["confidence"] = confidence

    # 2.3 处理 should_switch
    switch_raw = data.get("should_switch", False)
    if isinstance(switch_raw, str):
        s = switch_raw.strip().lower()
        should_switch = s in {"true", "1", "yes", "y", "是", "对", "切换"}
    else:
        should_switch = bool(switch_raw)
    data["should_switch"] = should_switch

    # 2.4 计算 final_intent
    if normalized_prev_intent and not should_switch:
        final_intent = normalized_prev_intent  # 延续上一轮
    else:
        final_intent = new_intent
    data["final_intent"] = final_intent

    # 类型断言：保证返回符合 IntentDetectionResult
    result_llm: IntentDetectionResult = data  # type: ignore[assignment]
    return result_llm
