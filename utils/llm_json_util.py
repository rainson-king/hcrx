import json
import re
from typing import Any, Optional, Tuple


# 适配老版本：对未使用 with_structured_output 的 JSON 结果进行解析。
class LLMJsonError(Exception):
    """Raised when no valid JSON can be recovered from an LLM response."""


_CODE_FENCE_RE = re.compile(r"```(?:json|JSON)?\s*([\s\S]*?)\s*```", re.MULTILINE)

_SMART_QUOTES_TABLE = str.maketrans(
    {
        "“": '"',
        "”": '"',
        "„": '"',
        "‟": '"',
        "‘": "'",
        "’": "'",
        "‚": "'",
        "‛": "'",
    }
)


def _strip_bom(s: str) -> str:
    return s.lstrip("\ufeff")


def _strip_code_fence(s: str) -> str:
    m = _CODE_FENCE_RE.search(s)
    return m.group(1) if m else s


def _normalize_quotes(s: str) -> str:
    # 仅把智能引号替换为标准引号；不改其它字符
    return s.translate(_SMART_QUOTES_TABLE)


def _remove_trailing_commas(s: str) -> str:
    """
    移除对象或数组中 结尾处多余的逗号，不影响字符串内部内容。
    用简易状态机：跟踪是否在字符串里和转义状态，只在 } ] 前清理逗号。
    """
    out = []
    in_str = False
    escape = False
    i = 0
    while i < len(s):
        ch = s[i]

        if in_str:
            out.append(ch)
            if escape:
                escape = False
            elif ch == "\\":
                escape = True
            elif ch == '"':
                in_str = False
            i += 1
            continue

        # 非字符串状态
        if ch == '"':
            in_str = True
            out.append(ch)
            i += 1
            continue

        # 检测 pattern: 逗号 + 可选空白 + 右括号/右花括号
        if ch == ",":
            j = i + 1
            while j < len(s) and s[j] in " \t\r\n":
                j += 1
            if j < len(s) and s[j] in "]}":
                # 跳过这个逗号（不写入 out）
                i += 1
                continue

        out.append(ch)
        i += 1
    return "".join(out)


def _first_top_level_json_span(s: str, prefer: str = "object") -> Optional[Tuple[int, int]]:
    """
    在原始文本中定位第一个顶层 JSON 片段的 (start, end) 下标，忽略字符串中的括号。
    prefer: "object" 优先找 {...}；"array" 优先找 [...]
    """
    targets = [("{", "}"), ("[", "]")]
    if prefer == "array":
        targets.reverse()

    for open_ch, close_ch in targets:
        depth = 0
        start = -1
        in_str = False
        escape = False

        for i, ch in enumerate(s):
            if in_str:
                if escape:
                    escape = False
                elif ch == "\\":
                    escape = True
                elif ch == '"':
                    in_str = False
                continue

            if ch == '"':
                in_str = True
                continue

            if ch == open_ch:
                if depth == 0:
                    start = i
                depth += 1
            elif ch == close_ch:
                if depth > 0:
                    depth -= 1
                    if depth == 0 and start != -1:
                        return (start, i + 1)

    return None


def _try_json_loads(s: str) -> Optional[Any]:
    try:
        return json.loads(s)
    except Exception:
        return None


def parse_llm_json(text: Any, prefer: str = "object") -> Any:
    """
    更专业的 LLM JSON 解析：
    1) 已是 dict/list 直接返回
    2) 标准 json.loads 成功则返回
    3) 尝试从 ```json 代码块``` 提取后再 parse
    4) 做温和修复（智能引号 → 标准引号；移除结尾多余逗号；去 BOM）
    5) 若仍失败，源码级扫描首个顶层 JSON 片段并尝试 parse
    全部失败则抛 LLMJsonError
    """
    # 1) 已是对象/数组
    if isinstance(text, (dict, list)):
        return text

    if not isinstance(text, str):
        raise LLMJsonError("Unsupported input type; expected str/dict/list.")

    candidates = []

    s0 = _strip_bom(text).strip()
    candidates.append(s0)

    # 2) 代码块中的内容
    s_code = _strip_code_fence(s0).strip()
    if s_code and s_code != s0:
        candidates.append(s_code)

    # 3) 温和修复版本
    s_norm = _normalize_quotes(s_code)
    s_norm = _remove_trailing_commas(s_norm)
    if s_norm and s_norm not in candidates:
        candidates.append(s_norm)

    # 4) 直接试所有候选
    for cand in candidates:
        obj = _try_json_loads(cand)
        if obj is not None:
            return obj

    # 5) 源码扫描首个顶层 JSON 片段
    span = _first_top_level_json_span(s_norm or s_code or s0, prefer=prefer)
    if span:
        frag = (s_norm or s_code or s0)[span[0] : span[1]].strip()
        obj = _try_json_loads(frag)
        if obj is not None:
            return obj

    # 6) 仍失败
    raise LLMJsonError("Unable to recover valid JSON from LLM response.")


def extract_llm_json_str(text: Any, prefer: str = "object") -> str:
    """
    解析并返回干净 JSON 字符串（与 parse_llm_json 一致，但输出 str）。
    """
    obj = parse_llm_json(text, prefer=prefer)
    return json.dumps(obj, ensure_ascii=False, separators=(",", ":"))


__all__ = [
    "LLMJsonError",
    "parse_llm_json",
    "extract_llm_json_str",
]

