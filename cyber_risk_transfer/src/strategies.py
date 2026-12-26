from __future__ import annotations
import numpy as np
from .control import ControlTerms, apply_severity_control
from .insurance import PolicyTerms, apply_insurance


def apply_control(losses, effectiveness: float) -> np.ndarray:
    return apply_severity_control(losses, ControlTerms(severity_reduction=effectiveness))


def insurance_payout(losses, deductible: float, limit: float) -> np.ndarray:
    return apply_insurance(losses, PolicyTerms(0., deductible, limit)).payout


def strategy_costs(
    losses,
    *,
    control_effectiveness: float = 0.0,
    control_cost: float = 0.0,
    premium: float = 0.0,
    deductible: float = 0.0,
    limit: float = 0.0,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    control = ControlTerms(annual_cost=control_cost, severity_reduction=control_effectiveness)
    insured = apply_insurance(apply_severity_control(losses, control), PolicyTerms(premium, deductible, limit))
    costs = insured.residual_loss + control.annual_cost + premium
    return costs, insured.residual_loss, insured.payout


def total_cost(
    losses,
    *,
    control_effectiveness: float = 0.0,
    control_cost: float = 0.0,
    premium: float = 0.0,
    deductible: float = 0.0,
    limit: float = 0.0,
) -> np.ndarray:
    costs, _, _ = strategy_costs(
        losses,
        control_effectiveness=control_effectiveness,
        control_cost=control_cost,
        premium=premium,
        deductible=deductible,
        limit=limit,
    )
    return costs
