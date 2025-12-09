from typing import List, Dict, Tuple, Union

# 银行产品配置（单位：元）
PRODUCTS: List[Dict[str, Union[str, int]]] = [
    {"bank": "中信银行", "name": "新创信e贷（线上）", "limit": 3000000},
    {"bank": "中信银行", "name": "政采e贷（线上）", "limit": 10000000},
    {"bank": "北京银行", "name": "文旅e贷",       "limit": 20000000},
    {"bank": "北京银行", "name": "领航e贷",       "limit": 20000000},
    {"bank": "农业银行", "name": "微捷贷",        "limit": 3000000},
    {"bank": "农业银行", "name": "链捷贷",        "limit": 10000000},
]


def recommend_products_by_range(
    amount_range: Tuple[float, float],
    top_k: int = 2,
) -> Union[List[Dict[str, Union[str, int]]], str]:
    """
    根据额度区间推荐最接近的 top_k 个产品。
    - amount_range: (low, high)，单位：元，例如 (600000.0, 1200000.0)
    - 如果 high / low > 2（差距超过 100%），返回 "其他"
    - “最接近”用区间中点与产品额度的距离来衡量
    """

    low, high = amount_range

    # 异常或无意义情况处理
    if low <= 0 or high <= 0 or high < low:
        return "其他"


    # 以区间中点作为“目标额度”
    target = (low + high) / 2.0

    # 按额度与 target 的绝对差排序，取前 top_k 个
    sorted_products = sorted(
        PRODUCTS,
        key=lambda p: abs(p["limit"] - target),
    )

    return sorted_products[:top_k]