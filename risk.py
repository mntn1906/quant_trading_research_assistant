"""Long-position risk and position-sizing calculations."""

from __future__ import annotations

import math


def risk_analysis_calculator(
    entry_price: float,
    stop_loss: float,
    target_price: float,
    maximum_cash_risk: float,
) -> dict:
    for name, value in {
        "entry_price": entry_price,
        "stop_loss": stop_loss,
        "target_price": target_price,
        "maximum_cash_risk": maximum_cash_risk,
    }.items():
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise ValueError(f"{name} must be numeric")
        if not math.isfinite(float(value)):
            raise ValueError(f"{name} must be finite")
        if float(value) <= 0:
            raise ValueError(f"{name} must be greater than zero")

    entry = float(entry_price)
    stop = float(stop_loss)
    target = float(target_price)
    cash_risk = float(maximum_cash_risk)

    if entry <= stop:
        raise ValueError("Entry price must be greater than stop-loss for a long position")
    if target <= entry:
        raise ValueError("Target price must be greater than entry price")

    risk_per_unit = entry - stop
    quantity = math.floor(cash_risk / risk_per_unit)
    if quantity < 1:
        raise ValueError("Maximum cash risk is too small to buy one unit")
    reward_per_unit = target - entry
    ratio = reward_per_unit / risk_per_unit

    return {
        "risk_per_unit": risk_per_unit,
        "potential_reward_per_unit": reward_per_unit,
        "risk_to_reward_ratio": ratio,
        "maximum_position_quantity": quantity,
        "total_planned_cash_risk": quantity * risk_per_unit,
        "disclaimer": "Educational calculation based on assumptions, not a trading recommendation.",
    }
