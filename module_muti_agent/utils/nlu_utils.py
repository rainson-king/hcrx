import re
from typing import List, Tuple

# 1. 定义更全的前缀（包含中文全角冒号和英文半角冒号）
USER_PREFIXES = (
    "用户：", "用户:", "user:", "User:", "human:", "Human:", 
    "You:", "you:", "Me:", "me:"
)
ASSISTANT_PREFIXES = (
    "助手：", "助手:", "assistant:", "Assistant:", "ai:", "AI:", 
    "Bot:", "bot:"
)

def _clean_prefix(text: str, prefixes: tuple) -> str:
    """辅助函数：去除匹配到的前缀"""
    for p in prefixes:
        if text.startswith(p):
            return text[len(p):].strip()
    return text

def convert_to_bert_format(raw_text: str, max_history: int = 5) -> str:
    """
    输入：原始多轮对话文本
    输出：符合 BERT 输入要求的拼接字符串
    """
    if not raw_text:
        return ""

    user_utts: List[str] = []
    
    # 按行切分，兼容各种换行符
    lines = raw_text.strip().splitlines()
    
    for line in lines:
        s = line.strip()
        if not s:
            continue
            
        # 1. 如果是助手发言，直接跳过
        if s.startswith(ASSISTANT_PREFIXES):
            continue
            
        # 2. 匹配用户前缀
        if s.startswith(USER_PREFIXES):
            content = _clean_prefix(s, USER_PREFIXES)
            if content:
                user_utts.append(content)
        else:
            # 3. 既不是助手前缀，也不是用户前缀（例如脏数据 "<class...>"）
            # 建议：严格模式下跳过，或者你可以选择保留
            # 这里为了安全，跳过不带前缀的行，防止混入 log 信息
            pass

    if not user_utts:
        print("警告：未提取到任何有效用户消息！")
        return ""

    # --- 按照你的要求进行拼接 ---
    
    # 取出最后一句作为“最新提问”
    current = user_utts[-1]
    
    # 取出前面的作为“历史”（限制 max_history 条）
    if len(user_utts) > 1:
        history = user_utts[:-1][-max_history:]
    else:
        history = []

    # 严格的格式逻辑
    if history:
        merged = "\n".join(history) + "\n[SEP]\n" + current
    else:
        merged = "\n[SEP]\n" + current

    return merged