from __future__ import annotations
import numpy as np
import pandas as pd
from scipy.stats import t


def aggregate_seed_results(results: pd.DataFrame) -> pd.DataFrame:
    metrics = [m for m in ["expected_cost", "cvar95", "var95", "residual_risk", "mean_residual_loss", "mean_payout", "coverage_ratio", "coverage_gap_ratio", "payout_cvar95", "loss_ratio_proxy"] if m in results.columns]
    group_cols = [c for c in ["model", "distribution", "scenario", "strategy"] if c in results.columns]
    rows = []
    for keys, g in results.groupby(group_cols, dropna=False):
        if not isinstance(keys, tuple):
            keys = (keys,)
        row = dict(zip(group_cols, keys))
        n = len(g)
        for metric in metrics:
            vals = pd.to_numeric(g[metric], errors="coerce").dropna().to_numpy(dtype=float)
            mean = float(vals.mean()) if len(vals) else np.nan
            sd = float(vals.std(ddof=1)) if len(vals) > 1 else 0.0
            ci95 = float(t.ppf(.975, len(vals) - 1) * sd / np.sqrt(len(vals))) if len(vals) > 1 else np.nan
            row[f"{metric}_mean"] = mean
            row[f"{metric}_sd"] = sd
            row[f"{metric}_ci95"] = ci95
        row["n_runs"] = n
        rows.append(row)
    return pd.DataFrame(rows)


def choose_best_strategy(aggregated: pd.DataFrame, metric: str = "expected_cost_mean") -> pd.DataFrame:
    if metric not in aggregated.columns:
        raise ValueError(f"metric {metric!r} not found")
    scope = [c for c in ["model", "scenario"] if c in aggregated.columns]
    idx = aggregated.groupby(scope, dropna=False)[metric].idxmin()
    return aggregated.loc[idx].sort_values(scope).reset_index(drop=True)


def paired_strategy_comparisons(results: pd.DataFrame, baseline: str = 'self_retain') -> pd.DataFrame:
    """Strategy minus self-retention, paired by independent simulation seed.

    Student-t intervals are conditional Monte Carlo diagnostics, not claims-data
    inference. Each metric/comparison has an unadjusted interval (no familywise
    significance assertion). Missing or duplicated pairs are errors.
    """
    scope = [c for c in ['model', 'distribution', 'scenario'] if c in results]
    if results.duplicated(scope + ['seed', 'strategy']).any():
        raise ValueError('Duplicate strategy/seed pairs')
    rows = []
    metrics = [m for m in ['expected_cost', 'cvar95', 'residual_risk'] if m in results]
    for keys, group in results.groupby(scope, dropna=False):
        if not isinstance(keys, tuple):
            keys = (keys,)
        reference = group[group.strategy == baseline].set_index('seed')
        for name, candidate in group[group.strategy != baseline].groupby('strategy'):
            candidate = candidate.set_index('seed')
            if reference.empty or set(candidate.index) != set(reference.index):
                raise ValueError('Every strategy needs exactly the same baseline seed pairs')
            for metric in metrics:
                diff = candidate[metric] - reference[metric]
                if not np.isfinite(diff).all():
                    raise ValueError('Paired metrics must be finite')
                n = len(diff)
                mean, sd = float(diff.mean()), float(diff.std(ddof=1)) if n > 1 else 0.
                half = float(t.ppf(.975, n-1) * sd / np.sqrt(n)) if n > 1 else np.nan
                rows.append(dict(zip(scope, keys), strategy=name, baseline=baseline, metric=metric,
                                 n_pairs=n, mean_difference=mean, sd_difference=sd,
                                 ci95_half_width=half, ci95_lower=mean-half, ci95_upper=mean+half))
    return pd.DataFrame(rows)
