# -*- coding: utf-8 -*-
"""
企业融资对话 - 意图识别结果的统一结构定义

用于约束 detect_intent(...) 返回的 data 结构，方便类型检查与后续维护。
"""

from __future__ import annotations

from typing import Any, Dict, Literal, TypedDict
from typing_extensions import NotRequired


# ===================== 二级意图（中文）枚举 =====================

AllowedIntentLiteral = Literal[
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
]


# ===================== detect_intent 返回结果结构 =====================

class IntentDetectionResult(TypedDict, total=False):
    """
    detect_intent(...) 返回的 data 统一结构。

    说明：
    - 其中 new_intent / final_intent / should_switch / confidence 是“核心字段”，
      detect_intent 会保证一定存在。
    - 其余字段为可选的补充信息（例如 ONNX 调用结果、LLM 解释等），你可以按需使用。
    """

    # ----- 核心字段（必有） -----
    new_intent: AllowedIntentLiteral
    """本轮根据对话判断得到的“即时主意图”（不考虑 previous_intent 继承逻辑）"""

    final_intent: AllowedIntentLiteral
    """综合 previous_intent + should_switch 后的最终主意图，用于实际路由"""

    should_switch: bool
    """
    是否建议从 previous_intent 切换到 new_intent：
    - true  表示切换到 new_intent
    - false 表示仍沿用 previous_intent（即视为上一轮意图的延续）
    """

    confidence: float
    """模型对 new_intent 判断的置信度，范围 [0.0, 1.0]"""

    # ----- 信息来源（必有，但取值有限） -----
    source: Literal["onnx_api", "llm"]
    """
    当前结果的主要来源：
    - "onnx_api" 表示由 ONNX 意图分类器高置信度直接给出
    - "llm"      表示由大模型判断（可能参考了 ONNX 低置信度建议）
    """

    # ----- 解释性字段（可选） -----
    reason: NotRequired[str]
    """简要说明为什么会得到这个意图判断（例如 ONNX 高置信度 / LLM 的解释等）"""

    # ----- ONNX 相关可选字段（仅在调用过 ONNX 服务时存在） -----

    onnx_intent_id: NotRequired[str]
    """ONNX 分类器内部使用的 intent_id，例如 "apply" / "eligibility" 等"""

    onnx_raw: NotRequired[Dict[str, Any]]
    """
    ONNX 接口返回的原始 JSON 数据，用于调试。
    典型结构：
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
    """

    onnx_suggest: NotRequired[Dict[str, Any]]
    """
    当 ONNX 置信度不足以直接采用时，保留一个“建议意图”供 LLM 参考，典型结构：
    {
        "onnx_intent_id": "...",
        "onnx_mapped_intent": "申请类",
        "onnx_confidence": 0.72
    }
    """

    # ----- 其他扩展字段（预留） -----
    # 例如你以后可以加：
    # - "debug_info": Dict[str, Any]
    # - "slot_hints": Dict[str, Any]
