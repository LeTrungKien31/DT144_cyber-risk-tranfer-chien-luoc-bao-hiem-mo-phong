from __future__ import annotations
from dataclasses import dataclass
import numpy as np


@dataclass(frozen=True)
class ControlTerms:
    annual_cost: float = 0.0
    frequency_reduction: float = 0.0
    severity_reduction: float = 0.0
    premium_discount_rate: float = 0.0

    def __post_init__(self) -> None:
        if not np.isfinite(self.annual_cost) or self.annual_cost < 0:
            raise ValueError("annual_cost must be non-negative")
        for name, value in (
            ("frequency_reduction", self.frequency_reduction),
            ("severity_reduction", self.severity_reduction),
            ("premium_discount_rate", self.premium_discount_rate),
        ):
            if not 0.0 <= value <= 1.0:
                raise ValueError(f"{name} must be in [0, 1]")


def controlled_frequency(base_lambda: float, control: ControlTerms) -> float:
    if not np.isfinite(base_lambda) or base_lambda < 0:
        raise ValueError("base_lambda must be non-negative")
    return float(base_lambda) * (1.0 - control.frequency_reduction)


def apply_severity_control(losses, control: ControlTerms) -> np.ndarray:
    values = np.asarray(losses, dtype=float)
    if np.any(~np.isfinite(values)) or np.any(values < 0):
        raise ValueError("losses must be finite and non-negative")
    return values * (1.0 - control.severity_reduction)


def discounted_premium(base_premium: float, control: ControlTerms) -> float:
    if not np.isfinite(base_premium) or base_premium < 0:
        raise ValueError("base_premium must be non-negative")
    return float(base_premium) * (1.0 - control.premium_discount_rate)
