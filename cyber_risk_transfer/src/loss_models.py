from __future__ import annotations
import math
import numpy as np
from scipy import stats


def _clean(losses) -> np.ndarray:
    x = np.asarray(losses, dtype=float)
    x = x[np.isfinite(x) & (x > 0)]
    if x.size < 20:
        raise ValueError("at least 20 positive losses are required")
    return x


def _aic(loglik: float, k: int) -> float:
    return float(2 * k - 2 * loglik)


def fit_candidate_distributions(losses) -> dict:
    x = _clean(losses)
    rows = []

    shape, loc, scale = stats.lognorm.fit(x, floc=0)
    ll = float(np.sum(stats.lognorm.logpdf(x, shape, loc=0, scale=scale)))
    rows.append({
        "distribution": "lognormal",
        "aic": _aic(ll, 2),
        "sigma": float(shape),
        "mu": float(math.log(scale)),
    })

    a, loc, scale = stats.gamma.fit(x, floc=0)
    ll = float(np.sum(stats.gamma.logpdf(x, a, loc=0, scale=scale)))
    rows.append({
        "distribution": "gamma",
        "aic": _aic(ll, 2),
        "shape": float(a),
        "scale": float(scale),
    })

    b, loc, scale = stats.pareto.fit(x, floc=0)
    ll = float(np.sum(stats.pareto.logpdf(x, b, loc=0, scale=scale)))
    rows.append({
        "distribution": "pareto",
        "aic": _aic(ll, 2),
        "shape": float(b),
        "scale": float(scale),
    })

    rows.sort(key=lambda r: r["aic"])
    return {"candidates": rows, "best": dict(rows[0])}


def sample_severity(model: dict, size: int, rng: np.random.Generator) -> np.ndarray:
    dist = model["distribution"].lower()
    if size <= 0:
        return np.empty(0, dtype=float)
    if dist == "lognormal":
        return rng.lognormal(mean=float(model["mu"]), sigma=float(model["sigma"]), size=size)
    if dist == "gamma":
        return rng.gamma(shape=float(model["shape"]), scale=float(model["scale"]), size=size)
    if dist == "pareto":
        return (rng.pareto(a=float(model["shape"]), size=size) + 1.0) * float(model["scale"])
    raise ValueError(f"unsupported distribution: {dist}")
