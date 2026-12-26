from __future__ import annotations
import numpy as np
from .loss_models import sample_severity


def simulate_annual_losses(
    *,
    n_simulations: int,
    frequency_lambda: float,
    severity_model: dict,
    seed: int,
    severity_multiplier: float = 1.0,
    frequency_bound: float | None = None,
) -> np.ndarray:
    """Compound Poisson losses, optionally coupled by a fixed thinning envelope.

    With the same seed/model/n/envelope, every candidate uses the same incident
    severities and uniforms. Thinning at lambda/bound preserves Poisson(lambda)
    marginals and nests incidents when frequency falls. This controls comparison
    noise; it does not make the fitted model or its tail empirically correct.
    """
    if type(n_simulations) is not int or n_simulations <= 0:
        raise ValueError("n_simulations must be positive")
    if not np.isfinite([frequency_lambda, severity_multiplier]).all() or frequency_lambda < 0 or severity_multiplier < 0:
        raise ValueError("frequency_lambda and severity_multiplier must be finite and non-negative")
    bound = frequency_lambda if frequency_bound is None else frequency_bound
    if not np.isfinite(bound) or bound < frequency_lambda:
        raise ValueError('frequency_bound must be finite and >= frequency_lambda')

    rng = np.random.default_rng(seed)
    counts = rng.poisson(float(bound), size=n_simulations)
    total_incidents = int(counts.sum())
    annual = np.zeros(n_simulations, dtype=float)
    if total_incidents == 0:
        return annual
    sev = sample_severity(severity_model, total_incidents, rng) * float(severity_multiplier)
    if frequency_bound is not None:
        sev = np.where(rng.random(total_incidents) < frequency_lambda / bound, sev, 0.)
    sim_index = np.repeat(np.arange(n_simulations), counts)
    annual = np.bincount(sim_index, weights=sev, minlength=n_simulations).astype(float)
    return annual


def comparison_frequency_bound(cfg: dict) -> float:
    """One envelope for all scenarios, strategies and configured OAT multipliers."""
    factors = cfg.get('sensitivity', {}).get('multipliers', [1.])
    if not factors or not np.isfinite(factors).all() or min(factors) < 0:
        raise ValueError('Sensitivity multipliers must be finite and non-negative')
    return float(cfg['frequency']['lambda'] *
                 max(s['frequency_multiplier'] for s in cfg['scenarios'].values()) * max(1., *factors))
