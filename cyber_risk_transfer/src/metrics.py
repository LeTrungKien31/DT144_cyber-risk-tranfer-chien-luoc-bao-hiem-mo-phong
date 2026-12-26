from __future__ import annotations
import numpy as np


def _validate(values, level):
    x = np.asarray(values, dtype=float)
    if x.ndim != 1 or x.size == 0 or not np.isfinite(x).all():
        raise ValueError("values must be a non-empty finite vector")
    if not 0 < level < 1:
        raise ValueError("level must be between 0 and 1")
    return x


def var(values, level: float = 0.95) -> float:
    """Linear sample quantile (retained for compatibility)."""
    x = _validate(values, level)
    return float(np.quantile(x, level))


def cvar(values, level: float = 0.95) -> float:
    """Empirical Expected Shortfall: integral of empirical quantiles / (1-level).

    Average exactly the worst (1-level)*n observations, weighting the boundary
    observation fractionally. Ties/zero mass cannot enlarge the tail.
    """
    x = np.sort(_validate(values, level))[::-1]
    mass = (1.0 - level) * len(x)
    whole = int(np.floor(mass))
    fraction = mass - whole
    total = float(x[:whole].sum())
    if whole < len(x):
        total += fraction * float(x[whole])
    return total / mass


def summarize_costs(costs, baseline_expected: float, residual_losses=None) -> dict[str, float]:
    x = np.asarray(costs, dtype=float)
    residual = x if residual_losses is None else np.asarray(residual_losses, dtype=float)
    denom = float(baseline_expected) if baseline_expected > 0 else np.nan
    return {
        "expected_cost": float(x.mean()),
        "std_cost": float(x.std(ddof=1)),
        "var95": var(x, 0.95),
        "cvar95": cvar(x, 0.95),
        "var99": var(x, 0.99),
        "cvar99": cvar(x, 0.99),
        "residual_risk": float(residual.mean() / denom) if np.isfinite(denom) else np.nan,
    }


def summarize_payout_tail(payouts, premium: float) -> dict[str, float]:
    """Tail-risk proxy for the paper's solvency challenge.

    This is not a full insurer balance-sheet solvency model. It summarizes the
    simulated payout distribution and a simple payout/premium loss-ratio proxy.
    """
    x = np.asarray(payouts, dtype=float)
    if x.size == 0:
        raise ValueError("payouts must not be empty")
    if np.any(~np.isfinite(x)) or np.any(x < 0):
        raise ValueError("payouts must be finite and non-negative")
    if not np.isfinite(premium) or premium < 0:
        raise ValueError("premium must be non-negative")
    return {
        "mean_payout": float(x.mean()),
        "payout_var95": var(x, 0.95),
        "payout_cvar95": cvar(x, 0.95),
        "payout_var99": var(x, 0.99),
        "payout_cvar99": cvar(x, 0.99),
        "loss_ratio_proxy": float(x.mean() / premium) if premium > 0 else float("nan"),
    }
