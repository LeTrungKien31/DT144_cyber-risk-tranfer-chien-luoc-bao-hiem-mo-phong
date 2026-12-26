import copy
import numpy as np
import pandas as pd
import pytest
from scipy.stats import t
from src.metrics import cvar, var
from src.analysis import aggregate_seed_results
from src.data import load_loss_column
from src.experiment import run_experiment, save_experiment


def test_expected_shortfall_handles_mass_at_zero_and_fractional_tail():
    assert cvar([0] * 99 + [100], .95) == pytest.approx(20)
    assert cvar([0, 10, 20], .5) == pytest.approx(50 / 3)


@pytest.mark.parametrize('values,level', [([np.nan], .95), ([np.inf], .95), ([1], 1), ([1], 0)])
def test_risk_metrics_reject_invalid_inputs(values, level):
    with pytest.raises(ValueError):
        var(values, level)


def test_three_run_interval_uses_student_t():
    df = pd.DataFrame({'model': ['baseline'] * 3, 'scenario': ['low'] * 3,
                       'strategy': ['self_retain'] * 3, 'expected_cost': [9., 10., 11.]})
    result = aggregate_seed_results(df).iloc[0]
    assert result.expected_cost_ci95 == pytest.approx(t.ppf(.975, 2) / np.sqrt(3))


def test_missing_explicit_input_does_not_fall_back_to_demo():
    with pytest.raises(FileNotFoundError):
        run_experiment('config/scenarios.yaml', 'does-not-exist.csv')


def test_headerless_input_keeps_first_record(tmp_path):
    path = tmp_path / 'headerless.csv'
    pd.DataFrame([[1] * 14] * 20).to_csv(path, header=False, index=False)
    assert len(load_loss_column(path)) == 20


def test_raw_results_cannot_be_overwritten(tmp_path):
    frame = pd.DataFrame({'expected_cost': [1.]})
    save_experiment(frame, {}, tmp_path)
    with pytest.raises(FileExistsError):
        save_experiment(frame, {}, tmp_path)


def test_optimizer_respects_budget_and_repeats_all_seeds():
    from src.studies import optimization
    import yaml
    cfg = yaml.safe_load(open('config/scenarios.yaml', encoding='utf-8'))
    cfg = copy.deepcopy(cfg)
    cfg['experiment']['n_simulations'] = 100
    cfg['optimization']['budget'] = 0
    model = {'distribution': 'lognormal', 'mu': 4., 'sigma': .5}
    runs, best = optimization(cfg, model)
    assert len(runs) == len(cfg['scenarios']) * len(cfg['experiment']['seeds'])
    assert (runs.fixed_cost == 0).all()
    assert (best.control_intensity == 0).all()
    assert (best.coverage_multiplier == 0).all()


def test_ablation_includes_full_and_removed_components():
    from src.studies import ablation
    import yaml
    cfg = yaml.safe_load(open('config/scenarios.yaml', encoding='utf-8'))
    cfg['experiment']['n_simulations'] = 100
    frame = ablation(cfg, {'distribution': 'lognormal', 'mu': 4., 'sigma': .5})
    assert set(frame.variant) == {'full', 'without_frequency_effect', 'without_severity_effect',
                                  'without_insurance', 'without_premium_discount'}
    assert frame.groupby(['scenario', 'variant']).seed.nunique().eq(3).all()


def test_config_rejects_duplicate_seeds(tmp_path):
    import yaml
    cfg = yaml.safe_load(open('config/scenarios.yaml', encoding='utf-8'))
    cfg['experiment']['seeds'] = [42, 42, 42]
    path = tmp_path / 'bad.yaml'
    path.write_text(yaml.safe_dump(cfg), encoding='utf-8')
    with pytest.raises(ValueError, match='seed'):
        run_experiment(path)
