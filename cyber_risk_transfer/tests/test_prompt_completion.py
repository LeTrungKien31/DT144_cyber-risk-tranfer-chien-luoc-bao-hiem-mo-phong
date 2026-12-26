"""Behavior required by the supplied DT144 completion prompt."""
import json
from pathlib import Path
import numpy as np
import pandas as pd
import pytest


def write_run(run, *, bound_manifest=True):
    raw = run / 'raw_results'
    raw.mkdir(parents=True)
    rows = []
    for seed, cost in [(42, 10.), (123, 20.), (2026, 30.)]:
        for name, extra in [('self_retain', 0.), ('control', 5.)]:
            rows.append(dict(model='baseline', distribution='gamma', scenario='high', seed=seed,
                             strategy=name, expected_cost=cost+extra, var95=cost+extra+1,
                             cvar95=cost+extra+2, residual_risk=.5, mean_payout=3.))
    pd.DataFrame(rows).to_csv(raw / 'experiment_results.csv', index=False)
    meta = {'data_source': 'file:losses.csv', 'data_sha256': 'run-data', 'config': {}}
    if bound_manifest:
        meta['input_manifest'] = {'processed_loss_sha256': 'run-data', 'rows_raw': 321,
                                  'raw_sha256': 'run-raw'}
    (raw / 'metadata.json').write_text(json.dumps(meta), encoding='utf-8')
    return raw


def test_dashboard_uses_run_manifest_not_global_and_aggregates_real_rows(tmp_path):
    from src.dashboard_data import load_dashboard_run, comparison_summary
    run = tmp_path / 'results/runs/test'
    write_run(run)
    global_manifest = tmp_path / 'data/processed/manifest.json'
    global_manifest.parent.mkdir(parents=True)
    global_manifest.write_text(json.dumps({'rows_raw': 999999}), encoding='utf-8')
    bundle = load_dashboard_run(run)
    assert bundle['manifest']['rows_raw'] == 321
    summary = comparison_summary(bundle['results'], 'high', 'gamma')
    assert summary.loc['self_retain', 'expected_cost_mean'] == 20.
    assert summary.loc['control', 'expected_cost_mean'] == 25.
    assert summary.loc['self_retain', 'n_runs'] == 3


def test_dashboard_does_not_fabricate_missing_provenance(tmp_path):
    from src.dashboard_data import load_dashboard_run
    write_run(tmp_path, bound_manifest=False)
    assert load_dashboard_run(tmp_path)['manifest'] == {}
    with pytest.raises(FileNotFoundError):
        load_dashboard_run(tmp_path / 'missing')


def test_dashboard_rejects_manifest_mismatch_and_duplicate_cells(tmp_path):
    from src.dashboard_data import load_dashboard_run
    raw = write_run(tmp_path)
    path = raw / 'metadata.json'
    metadata = json.loads(path.read_text())
    metadata['input_manifest']['processed_loss_sha256'] = 'wrong-input'
    path.write_text(json.dumps(metadata))
    with pytest.raises(ValueError, match='manifest'):
        load_dashboard_run(tmp_path)
    metadata['input_manifest']['processed_loss_sha256'] = 'run-data'
    path.write_text(json.dumps(metadata))
    frame = pd.read_csv(raw / 'experiment_results.csv')
    pd.concat([frame, frame.iloc[:1]]).to_csv(raw / 'experiment_results.csv', index=False)
    with pytest.raises(ValueError, match='Duplicate'):
        load_dashboard_run(tmp_path)


@pytest.mark.parametrize('value', [float('nan'), float('inf')])
def test_public_money_helpers_reject_nonfinite_inputs(value):
    from src.control import ControlTerms, controlled_frequency, discounted_premium
    from src.metrics import summarize_payout_tail
    for call in [lambda: controlled_frequency(value, ControlTerms()),
                 lambda: discounted_premium(value, ControlTerms()),
                 lambda: summarize_payout_tail([1., 2.], value)]:
        with pytest.raises(ValueError):
            call()


@pytest.mark.parametrize('case', ['negative_loss', 'nonfinite_loss', 'negative_cost', 'nan_limit'])
def test_legacy_strategy_api_rejects_invalid_money(case):
    from src.strategies import total_cost
    kwargs = dict(losses=[100.], control_cost=0., limit=0.)
    kwargs.update({'negative_loss': {'losses': [-1.]}, 'nonfinite_loss': {'losses': [np.inf]},
                   'negative_cost': {'control_cost': -1.}, 'nan_limit': {'limit': np.nan}}[case])
    with pytest.raises(ValueError):
        total_cost(**kwargs)


def test_zero_limit_and_no_control_retain_all_loss():
    from src.strategies import strategy_costs
    costs, retained, payout = strategy_costs([0., 100.], premium=7., limit=0.)
    np.testing.assert_array_equal(payout, [0., 0.])
    np.testing.assert_array_equal(retained, [0., 100.])
    np.testing.assert_array_equal(costs, [7., 107.])


def test_wrong_fourteen_column_header_is_not_treated_as_headerless(tmp_path):
    from src.data_quality import load_ugransome
    path = tmp_path / 'wrong.csv'
    pd.DataFrame([[1.] * 14] * 20, columns=[f'wrong_{i}' for i in range(14)]).to_csv(path, index=False)
    with pytest.raises(ValueError, match='USD|schema'):
        load_ugransome(path)


@pytest.mark.parametrize('bad_metadata', [[], {'config': []}, {'input_manifest': [1]}])
def test_dashboard_rejects_nonmapping_metadata(tmp_path, bad_metadata):
    from src.dashboard_data import load_dashboard_run
    raw = write_run(tmp_path)
    (raw / 'metadata.json').write_text(json.dumps(bad_metadata), encoding='utf-8')
    with pytest.raises(ValueError, match='mapping'):
        load_dashboard_run(tmp_path)
