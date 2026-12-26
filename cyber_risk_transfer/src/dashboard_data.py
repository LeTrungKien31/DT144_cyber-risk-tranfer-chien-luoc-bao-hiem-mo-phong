from __future__ import annotations
import math
import json
from pathlib import Path
import numpy as np
import pandas as pd
from .analysis import aggregate_seed_results

STRATEGY_LABELS = {'self_retain': 'Tự giữ rủi ro', 'control': 'Control',
                   'insurance': 'Bảo hiểm', 'control_plus_insurance': 'Control + Bảo hiểm'}
SCENARIO_LABELS = {'low': 'Thấp', 'medium': 'Vừa', 'high': 'Cao'}
FRAMEWORK_MAPPING = [
    dict(challenge='Phạm vi bảo hiểm (Coverage)',
         meaning='Hợp đồng chuyển được bao nhiêu tổn thất, còn lại khoảng trống nào?',
         functions='src/insurance.py: apply_insurance, coverage_summary',
         metrics='deductible, coverage_limit, coinsurance, mean_payout, coverage_ratio/gap, limit_hit_rate',
         figure='figures/framework_coverage.png',
         limitation='Annual aggregate; limit trước coinsurance. Không mô hình mọi exclusion hợp đồng.'),
    dict(challenge='Khả năng thanh toán (Solvency)',
         meaning='Khoản chi trả lớn gây áp lực như thế nào cho bên bảo hiểm?',
         functions='src/metrics.py: summarize_payout_tail, var, cvar',
         metrics='payout_var95/99, payout_cvar95/99, loss_ratio_proxy',
         figure='figures/framework_payout_tail.png',
         limitation='Chỉ proxy áp lực chi trả. Thiếu vốn/dự phòng/reinsurance nên không kết luận insurer đủ khả năng thanh toán.'),
    dict(challenge='Thu thập dữ liệu (Data Collection)',
         meaning='Dữ liệu nào được dùng, chất lượng và mức độ phù hợp ra sao?',
         functions='src/data_quality.py: load_ugransome, quality_report, clean_ugransome; src/loss_models.py: fit_candidate_distributions',
         metrics='records, missing/duplicate/invalid USD, SHA-256, AIC, parameters',
         figure='figures/eda/distribution_fit.png',
         limitation='UGRansome dẫn xuất có synthetic signatures; USD là severity proxy, không phải claims độc lập; thiếu exposure để estimate frequency.'),
    dict(challenge='Cơ chế khuyến khích (Incentives)',
         meaning='Control và giảm phí giả định thay đổi chi phí và rủi ro giữ lại thế nào?',
         functions='src/control.py: controlled_frequency, apply_severity_control, discounted_premium; src/experiment.py: run_experiment',
         metrics='frequency/severity reduction, control_cost, premium_discount_rate, expected_cost, residual_risk',
         figure='figures/framework_incentives.png',
         limitation='Hiệu quả control và quan hệ giảm phí là assumption; không nhận diện quan hệ nhân quả từ dữ liệu này.'),
]


def load_dashboard_run(run: str | Path) -> dict:
    """Read only saved artifacts from one run; never use current global manifests."""
    run = Path(run)
    raw = run / 'raw_results'
    results = pd.read_csv(raw / 'experiment_results.csv')
    required = {'model', 'scenario', 'distribution', 'strategy', 'seed',
                'expected_cost', 'var95', 'cvar95', 'residual_risk'}
    if results.empty or not required.issubset(results.columns):
        raise ValueError('Incomplete experiment_results.csv schema or empty results')
    if results.duplicated(['model', 'distribution', 'scenario', 'strategy', 'seed']).any():
        raise ValueError('Duplicate experiment cells in dashboard input')
    for column in ['expected_cost', 'var95', 'cvar95']:
        values = pd.to_numeric(results[column], errors='coerce')
        if not np.isfinite(values).all() or (values < 0).any():
            raise ValueError(f'Invalid dashboard metric: {column}')
    meta_path = raw / 'metadata.json'
    metadata = json.loads(meta_path.read_text(encoding='utf-8')) if meta_path.is_file() else {}
    if not isinstance(metadata, dict) or not isinstance(metadata.get('config', {}), dict):
        raise ValueError('Run metadata/config must be a mapping')
    for name in ['experiment', 'frequency', 'loss_model', 'optimization', 'scenarios', 'strategies']:
        if not isinstance(metadata.get('config', {}).get(name, {}), dict):
            raise ValueError('Config sections must be mappings')
    manifest = metadata.get('input_manifest')
    manifest = {} if manifest is None else manifest
    if not isinstance(manifest, dict):
        raise ValueError('Run input manifest must be a mapping')
    if manifest and (not metadata.get('data_sha256') or
                     manifest.get('processed_loss_sha256') != metadata['data_sha256']):
        raise ValueError('Run input manifest hash mismatch')
    tables = {}
    schemas = {
        'fits': {'distribution', 'aic'},
        'sensitivity': {'scenario', 'seed', 'parameter', 'multiplier', 'cvar95'},
        'ablation': {'scenario', 'seed', 'variant', 'cvar95'},
        'optimization': {'scenario', 'fixed_cost', 'budget', 'evaluation_expected_cost'},
        'paired': {'scenario', 'distribution', 'strategy', 'metric', 'mean_difference', 'ci95_lower', 'ci95_upper'},
        'convergence': {'scenario', 'distribution', 'strategy', 'n_simulations', 'cvar95_mean', 'cvar95_ci95'},
        'stability': {'scenario', 'strategy', 'expected_cost_mean', 'expected_cost_ci95'},
    }
    for key, filename in {'fits': 'distribution_fit.csv', 'sensitivity': 'sensitivity_runs.csv',
        'ablation': 'ablation_runs.csv', 'optimization': 'optimization_best.csv',
        'paired': 'paired_comparisons_ci95.csv', 'convergence': 'convergence_summary.csv',
        'stability': 'stability.csv'}.items():
        path = raw / filename
        tables[key] = pd.read_csv(path) if path.is_file() else pd.DataFrame()
        if path.is_file() and not schemas[key].issubset(tables[key].columns):
            raise ValueError(f'Invalid study schema: {filename}')
        for column in schemas[key] & {'aic','multiplier','cvar95','fixed_cost','budget',
                                      'evaluation_expected_cost','n_simulations','cvar95_mean','mean_difference'}:
            if path.is_file() and not np.isfinite(pd.to_numeric(tables[key][column], errors='coerce')).all():
                raise ValueError(f'Invalid numeric study field: {filename}/{column}')
    return dict(results=results, metadata=metadata, manifest=manifest, tables=tables, run=run)


def comparison_summary(results: pd.DataFrame, scenario: str, distribution: str) -> pd.DataFrame:
    scope = results[(results.scenario == scenario) & (results.distribution == distribution)]
    if scope.empty:
        raise ValueError('No saved results for the selected scenario/distribution')
    if scope.model.nunique() != 1:
        raise ValueError('Select one model per distribution before aggregation')
    return aggregate_seed_results(scope).set_index('strategy').sort_index()


def _mean(df: pd.DataFrame, column: str) -> float:
    if column not in df.columns or df.empty:
        return float("nan")
    values = pd.to_numeric(df[column], errors="coerce").dropna()
    return float(values.mean()) if len(values) else float("nan")


def paper_framework_cards(results: pd.DataFrame, data_quality: dict | None = None) -> dict[str, dict[str, float | int]]:
    data_quality = data_quality or {}
    return {
        "coverage": {
            "coverage_ratio": _mean(results, "coverage_ratio"),
            "coverage_gap_ratio": _mean(results, "coverage_gap_ratio"),
            "limit_hit_rate": _mean(results, "limit_hit_rate"),
            "mean_payout": _mean(results, "mean_payout"),
        },
        "solvency": {
            "payout_var95": _mean(results, "payout_var95"),
            "payout_cvar95": _mean(results, "payout_cvar95"),
            "payout_cvar99": _mean(results, "payout_cvar99"),
            "loss_ratio_proxy": _mean(results, "loss_ratio_proxy"),
        },
        "data_collection": {
            "records": data_quality.get("rows_clean_positive_usd", data_quality.get("rows_raw")),
            "missing_rate": float(data_quality.get("missing_rate", math.nan)),
            "duplicate_rate": float(data_quality.get("duplicate_rate", math.nan)),
        },
        "incentives": {
            "frequency_reduction": _mean(results, "frequency_reduction"),
            "severity_reduction": _mean(results, "severity_reduction"),
            "premium_discount_rate": _mean(results, "premium_discount_rate"),
            "control_cost": _mean(results, "control_cost"),
        },
    }
