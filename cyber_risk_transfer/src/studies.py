"""Controlled sensitivity, component ablation, and budgeted grid optimization."""
from __future__ import annotations
from copy import deepcopy
import time
import json
import numpy as np
import pandas as pd
from scipy.stats import t
from .experiment import _control_from_strategy, _policy_from_strategy
from .control import controlled_frequency, discounted_premium
from .insurance import apply_insurance
from .metrics import summarize_costs
from .simulation import simulate_annual_losses, comparison_frequency_bound


def evaluate(cfg, model, scenario_name, strategy, seeds=None, *, frequency_factor=1., severity_factor=1.):
    scenario = cfg['scenarios'][scenario_name]
    frequency = cfg['frequency']['lambda'] * scenario['frequency_multiplier'] * frequency_factor
    severity = scenario['severity_multiplier'] * severity_factor
    control = _control_from_strategy(strategy)
    premium = discounted_premium(strategy.get('premium', 0.), control)
    policy = _policy_from_strategy(strategy, premium)
    rows = []
    for seed in cfg['experiment']['seeds'] if seeds is None else seeds:
        started = time.perf_counter()
        common = dict(n_simulations=cfg['experiment']['n_simulations'], severity_model=model, seed=seed,
                      frequency_bound=comparison_frequency_bound(cfg))
        baseline = simulate_annual_losses(**common, frequency_lambda=frequency, severity_multiplier=severity)
        annual = simulate_annual_losses(**common, frequency_lambda=controlled_frequency(frequency, control),
                                        severity_multiplier=severity * (1 - control.severity_reduction))
        insured = apply_insurance(annual, policy)
        fixed = control.annual_cost + premium
        costs = insured.residual_loss + fixed
        rows.append(dict(scenario=scenario_name, seed=seed, fixed_cost=fixed,
                         **summarize_costs(costs, float(baseline.mean()), insured.residual_loss),
                         elapsed_seconds=time.perf_counter() - started))
    return rows


def sensitivity(cfg, model):
    rows = []
    base = cfg['strategies']['control_plus_insurance']
    for scenario in cfg['scenarios']:
        for parameter in cfg['sensitivity']['parameters']:
            for factor in cfg['sensitivity']['multipliers']:
                strategy = deepcopy(base)
                kwargs = {}
                if parameter in ('frequency', 'severity'):
                    kwargs[parameter + '_factor'] = factor
                elif parameter == 'effectiveness':
                    for key in ('control_frequency_reduction', 'control_severity_reduction'):
                        strategy[key] = min(1., base[key] * factor)
                else:
                    strategy[parameter] *= factor
                for row in evaluate(cfg, model, scenario, strategy, **kwargs):
                    rows.append(dict(parameter=parameter, multiplier=factor, **row))
    return pd.DataFrame(rows)


def ablation(cfg, model):
    base = cfg['strategies']['control_plus_insurance']
    variants = {'full': {}, 'without_frequency_effect': {'control_frequency_reduction': 0.},
                'without_severity_effect': {'control_severity_reduction': 0.},
                'without_insurance': {'premium': 0., 'limit': 0., 'premium_discount_rate': 0.},
                'without_premium_discount': {'premium_discount_rate': 0.}}
    rows = []
    for scenario in cfg['scenarios']:
        for name, overrides in variants.items():
            for row in evaluate(cfg, model, scenario, {**base, **overrides}):
                rows.append(dict(variant=name, **row))
    return pd.DataFrame(rows)


def optimization(cfg, model):
    opt = cfg['optimization']
    budget, weight = float(opt['budget']), float(opt['risk_weight'])
    if not np.isfinite([budget, weight]).all() or budget < 0 or weight < 0:
        raise ValueError('Optimization budget and risk_weight must be finite and non-negative')
    evaluation_seeds = opt['evaluation_seeds']
    if len(evaluation_seeds) < 3 or len(set(evaluation_seeds)) != len(evaluation_seeds) or set(evaluation_seeds) & set(cfg['experiment']['seeds']):
        raise ValueError('Optimization evaluation seeds must be >=3 distinct seeds separate from selection seeds')
    base = cfg['strategies']['control_plus_insurance']
    rows, policies = [], {}
    for intensity in opt['control_intensities']:
        for coverage in opt['coverage_multipliers']:
            if not np.isfinite([intensity, coverage]).all() or not 0 <= intensity <= 1 or coverage < 0:
                raise ValueError('Invalid optimization bounds')
            strategy = deepcopy(base)
            for key in ('control_cost', 'control_frequency_reduction', 'control_severity_reduction', 'premium_discount_rate'):
                strategy[key] *= intensity
            strategy['premium'] *= coverage
            strategy['limit'] *= coverage
            control = _control_from_strategy(strategy)
            fixed = control.annual_cost + discounted_premium(strategy['premium'], control)
            if fixed > budget:
                continue
            policies[intensity, coverage] = strategy
            for scenario in cfg['scenarios']:
                for row in evaluate(cfg, model, scenario, strategy):
                    rows.append(dict(control_intensity=intensity, coverage_multiplier=coverage,
                                     objective=row['expected_cost'] + weight * row['cvar95'], **row))
    if not rows:
        raise ValueError('No feasible optimization candidate within budget')
    runs = pd.DataFrame(rows)
    means = runs.groupby(['scenario', 'control_intensity', 'coverage_multiplier'], as_index=False).objective.mean()
    best = means.loc[means.groupby('scenario').objective.idxmin()].copy()
    for index, row in best.iterrows():
        strategy = policies[row.control_intensity, row.coverage_multiplier]
        validation = pd.DataFrame(evaluate(cfg, model, row.scenario, strategy, evaluation_seeds))
        best.loc[index, 'evaluation_metrics_json'] = json.dumps(validation.to_dict('records'))
        for metric in ('expected_cost', 'cvar95'):
            vals = validation[metric]
            best.loc[index, 'evaluation_' + metric] = vals.mean()
            best.loc[index, 'evaluation_' + metric + '_ci95'] = t.ppf(.975, len(vals)-1) * vals.std(ddof=1) / np.sqrt(len(vals))
        best.loc[index, 'fixed_cost'] = validation.fixed_cost.iloc[0]
        best.loc[index, 'budget'] = budget
        best.loc[index, 'evaluation_seeds'] = ','.join(map(str, evaluation_seeds))
    return runs, best.reset_index(drop=True)


def convergence(cfg, models):
    """Sample-size diagnostics, retaining every predeclared model/seed/strategy.

    Sizes are NOT independent replications: seeds repeat across sizes. Do not
    pool their rows into one confidence interval or claim convergence by fiat.
    """
    sizes = cfg['convergence']['sample_sizes']
    if not sizes or len(set(sizes)) != len(sizes) or any(type(n) is not int or n < 2 for n in sizes):
        raise ValueError('Convergence sample sizes must be distinct integers >= 2')
    rows = []
    for model in models:
        for size in sizes:
            setting = deepcopy(cfg)
            setting['experiment']['n_simulations'] = size
            for scenario in cfg['scenarios']:
                for name, strategy in cfg['strategies'].items():
                    for row in evaluate(setting, model, scenario, strategy):
                        rows.append(dict(distribution=model['distribution'], n_simulations=size,
                                         strategy=name, **row))
    return pd.DataFrame(rows)
