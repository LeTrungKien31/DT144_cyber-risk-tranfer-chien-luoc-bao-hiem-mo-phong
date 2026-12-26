"""Regression checks for paired experiments, not independent claims inference."""
from copy import deepcopy
from pathlib import Path
import numpy as np
import pandas as pd
import pytest
import yaml
from src.simulation import simulate_annual_losses


def test_common_poisson_stream_nests_lower_frequency_and_severity():
    args = dict(n_simulations=5000, severity_model={'distribution': 'gamma', 'shape': 2., 'scale': 3.},
                seed=42, frequency_bound=3.)
    high = simulate_annual_losses(**args, frequency_lambda=2.)
    low = simulate_annual_losses(**args, frequency_lambda=.5)
    controlled = simulate_annual_losses(**args, frequency_lambda=.5, severity_multiplier=.6)
    assert np.all(low <= high)
    np.testing.assert_allclose(controlled, low * .6)
    np.testing.assert_array_equal(high, simulate_annual_losses(**args, frequency_lambda=2.))


@pytest.mark.parametrize('rate,bound', [(1., .5), (1., float('inf')), (float('nan'), 2.)])
def test_invalid_poisson_envelope_is_rejected(rate, bound):
    with pytest.raises(ValueError):
        simulate_annual_losses(n_simulations=10, frequency_lambda=rate, frequency_bound=bound,
                               severity_model={'distribution': 'gamma', 'shape': 2., 'scale': 3.}, seed=1)


def test_thinning_preserves_compound_poisson_moments():
    # Gamma(2,3): E[X]=6, E[X^2]=54. At lambda=.8, E[S]=4.8, Var[S]=43.2.
    losses = simulate_annual_losses(n_simulations=300000, frequency_lambda=.8, frequency_bound=2.,
                                   severity_model={'distribution': 'gamma', 'shape': 2., 'scale': 3.}, seed=91)
    assert losses.mean() == pytest.approx(4.8, rel=.015)
    assert losses.var() == pytest.approx(43.2, rel=.025)


def test_paired_comparison_uses_seed_differences():
    from src.analysis import paired_strategy_comparisons
    rows = []
    for seed, baseline, control in [(1, 10., 8.), (2, 100., 97.), (3, 1000., 996.)]:
        for strategy, cost in [('self_retain', baseline), ('control', control)]:
            rows.append(dict(model='baseline', distribution='gamma', scenario='low',
                             seed=seed, strategy=strategy, expected_cost=cost, cvar95=cost*2))
    result = paired_strategy_comparisons(pd.DataFrame(rows))
    row = result[result.metric == 'expected_cost'].iloc[0]
    assert row.mean_difference == -3.
    assert row.sd_difference == 1.
    assert row.ci95_half_width == pytest.approx(2.4841377117)
    assert row.ci95_upper < 0
    with pytest.raises(ValueError):
        paired_strategy_comparisons(pd.DataFrame(rows[:-1]))


def test_convergence_keeps_all_models_seeds_and_sizes():
    from src.studies import convergence
    cfg = yaml.safe_load(Path('config/scenarios.yaml').read_text(encoding='utf-8'))
    cfg = deepcopy(cfg)
    cfg['convergence'] = {'sample_sizes': [20, 40]}
    cfg['scenarios'] = {'low': cfg['scenarios']['low']}
    models = [{'distribution': 'gamma', 'shape': 2., 'scale': 3.},
              {'distribution': 'lognormal', 'mu': 1., 'sigma': .3}]
    result = convergence(cfg, models)
    assert len(result) == 2 * 2 * 3 * 4
    assert set(result.n_simulations) == {20, 40}
    assert set(result.seed) == {42, 123, 2026}
    assert np.isfinite(result.expected_cost).all()
    cfg['convergence']['sample_sizes'] = [20, 20]
    with pytest.raises(ValueError):
        convergence(cfg, models)
