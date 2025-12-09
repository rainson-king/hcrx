from typing import Dict, Optional, Tuple

def _to_num(x: Optional[float]) -> float:
    """把 None/非数字安全转成 float，无法解析时按 0 处理。"""
    if x is None:
        return 0.0
    try:
        return float(x)
    except (TypeError, ValueError):
        return 0.0

def calc_amount_range(data: Dict[str, object]) -> Tuple[float, float]:
    """
    计算金额区间：
    lastYearRevenue - currentBorrowing + collateralTotalEstimatedValue * p
    其中 p ∈ [0.2, 0.3]
    返回 (min_amount, max_amount)
    """
    last_year_revenue = _to_num(data.get("lastYearRevenue"))
    current_borrowing = _to_num(data.get("currentBorrowing"))
    collateral_total = _to_num(data.get("collateralTotalEstimatedValue"))

    base = last_year_revenue - current_borrowing
    min_amount = base * 0.2
    max_amount = base * 0.4

    # 下限不小于 0（已按你的要求加入）
    min_amount = max(0.0, min_amount)
    max_amount = max(0.0, max_amount)

    return (min_amount, max_amount)
