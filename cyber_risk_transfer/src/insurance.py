from __future__ import annotations
from dataclasses import dataclass
import numpy as np


@dataclass(frozen=True)
class PolicyTerms:
    premium: float
    deductible: float
    coverage_limit: float
    coinsurance: float = 1.0

    def __post_init__(self) -> None:
        if any(not np.isfinite(v) or v < 0 for v in (self.premium, self.deductible, self.coverage_limit)):
            raise ValueError("premium, deductible and coverage_limit must be non-negative")
        if not 0.0 <= self.coinsurance <= 1.0:
            raise ValueError("coinsurance must be in [0, 1]")


@dataclass(frozen=True)
class InsuranceResult:
    gross_loss: np.ndarray
    payout: np.ndarray
    residual_loss: np.ndarray
    limit_hit: np.ndarray


def apply_insurance(losses, policy: PolicyTerms) -> InsuranceResult:
    gross = np.asarray(losses, dtype=float)
    if np.any(~np.isfinite(gross)) or np.any(gross < 0):
        raise ValueError("losses must be finite and non-negative")

    after_deductible = np.maximum(gross - policy.deductible, 0.0)
    capped = np.minimum(after_deductible, policy.coverage_limit)
    payout = policy.coinsurance * capped
    residual = gross - payout
    limit_hit = after_deductible > policy.coverage_limit
    return InsuranceResult(gross, payout, residual, limit_hit)


def coverage_summary(result: InsuranceResult) -> dict[str, float]:
    gross_total = float(result.gross_loss.sum())
    payout_total = float(result.payout.sum())
    if gross_total > 0:
        coverage_ratio = payout_total / gross_total
        coverage_gap_ratio = 1.0 - coverage_ratio
    else:
        coverage_ratio = 0.0
        coverage_gap_ratio = 0.0
    return {
        "coverage_ratio": float(coverage_ratio),
        "coverage_gap_ratio": float(coverage_gap_ratio),
        "limit_hit_rate": float(np.mean(result.limit_hit)) if result.limit_hit.size else 0.0,
    }
