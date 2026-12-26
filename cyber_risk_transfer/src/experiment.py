from __future__ import annotations
from pathlib import Path
import json
import time
import platform
import sys
from datetime import datetime, timezone
import numpy as np
import pandas as pd
import yaml

from .control import ControlTerms, controlled_frequency, discounted_premium
from .data import generate_demo_losses, load_loss_column, sha256_file
from .insurance import PolicyTerms, apply_insurance, coverage_summary
from .loss_models import fit_candidate_distributions
from .metrics import summarize_costs, summarize_payout_tail
from .simulation import simulate_annual_losses, comparison_frequency_bound


def _load_config(path: str | Path) -> dict:
    with open(path, "r", encoding="utf-8") as f:
        cfg = yaml.safe_load(f)
    if not isinstance(cfg, dict):
        raise ValueError('Configuration must be a mapping')
    for key in ('data', 'experiment', 'frequency', 'loss_model', 'scenarios', 'strategies'):
        if key not in cfg:
            raise ValueError(f'Missing config section: {key}')
    sim = cfg['experiment']
    seeds = sim['seeds']
    if not seeds or len(set(seeds)) != len(seeds) or any(type(s) is not int or s < 0 for s in seeds):
        raise ValueError('seeds must be distinct non-negative integers')
    if type(sim['n_simulations']) is not int or sim['n_simulations'] < 2:
        raise ValueError('n_simulations must be an integer >= 2')
    values = [cfg['frequency']['lambda']]
    for scenario in cfg['scenarios'].values():
        values.extend([scenario['frequency_multiplier'], scenario['severity_multiplier']])
    if not cfg['scenarios'] or not cfg['strategies'] or any(not np.isfinite(v) or v < 0 for v in values):
        raise ValueError('Scenarios/frequency must be finite and non-negative')
    for strategy in cfg['strategies'].values():
        _control_from_strategy(strategy)
        _policy_from_strategy(strategy, float(strategy.get('premium', 0)))
    return cfg


def _control_from_strategy(strategy: dict) -> ControlTerms:
    # Backward compatibility: the old control_effectiveness is interpreted as
    # severity reduction only. New configs should use separate frequency and severity fields.
    legacy = float(strategy.get("control_effectiveness", 0.0))
    return ControlTerms(
        annual_cost=float(strategy.get("control_cost", 0.0)),
        frequency_reduction=float(strategy.get("control_frequency_reduction", 0.0)),
        severity_reduction=float(strategy.get("control_severity_reduction", legacy)),
        premium_discount_rate=float(strategy.get("premium_discount_rate", 0.0)),
    )


def _policy_from_strategy(strategy: dict, effective_premium: float) -> PolicyTerms:
    return PolicyTerms(
        premium=float(effective_premium),
        deductible=float(strategy.get("deductible", 0.0)),
        coverage_limit=float(strategy.get("limit", 0.0)),
        coinsurance=float(strategy.get("coinsurance", 1.0)),
    )


def run_experiment(config_path: str | Path, data_path: str | Path | None = None, *, sample_dir: str | Path | None = None) -> tuple[pd.DataFrame, dict]:
    started = time.perf_counter()
    cfg = _load_config(config_path)
    input_manifest = None
    data_hash = None
    if data_path is not None:
        if not Path(data_path).is_file():
            raise FileNotFoundError(data_path)
        losses = load_loss_column(data_path, cfg["data"].get("loss_column", "USD"))
        data_hash = sha256_file(data_path)
        manifest_path = Path(data_path).parent / 'manifest.json'
        if manifest_path.is_file():
            input_manifest = json.loads(manifest_path.read_text(encoding='utf-8'))
            if input_manifest.get('processed_loss_sha256') != data_hash:
                raise ValueError('Prepared data does not match input manifest; rerun prepare_data.py')
        data_source = f"file:{Path(data_path).name}"
    else:
        losses = generate_demo_losses(cfg["data"].get("demo_rows", 8000), cfg["experiment"]["seeds"][0])
        data_source = "synthetic_demo_offline"

    fits = fit_candidate_distributions(losses)
    baseline_name = cfg["loss_model"].get("baseline", "lognormal")
    chosen = next((x for x in fits["candidates"] if x["distribution"] == baseline_name), None)
    if chosen is None:
        raise ValueError(f'Unknown baseline distribution: {baseline_name}')
    variant = fits["best"]

    model_choices = [("baseline", chosen)]
    if variant["distribution"] != chosen["distribution"]:
        model_choices.append(("best_aic_variant", variant))
    else:
        alt = next((x for x in fits["candidates"] if x["distribution"] != chosen["distribution"]), None)
        if alt:
            model_choices.append(("alternative_variant", alt))

    rows: list[dict] = []
    frequency_bound = comparison_frequency_bound(cfg)
    for model_label, model in model_choices:
        for scenario_name, scenario in cfg["scenarios"].items():
            base_frequency = float(cfg["frequency"]["lambda"]) * float(scenario["frequency_multiplier"])
            scenario_severity = float(scenario["severity_multiplier"])
            for seed in cfg["experiment"]["seeds"]:
                baseline_annual = simulate_annual_losses(
                    n_simulations=int(cfg["experiment"]["n_simulations"]),
                    frequency_lambda=base_frequency,
                    severity_model=model,
                    seed=int(seed),
                    severity_multiplier=scenario_severity,
                    frequency_bound=frequency_bound,
                )
                baseline_expected = float(baseline_annual.mean())

                for strategy_name, strategy in cfg["strategies"].items():
                    control = _control_from_strategy(strategy)
                    frequency_after_control = controlled_frequency(base_frequency, control)
                    controlled_annual = simulate_annual_losses(
                        n_simulations=int(cfg["experiment"]["n_simulations"]),
                        frequency_lambda=frequency_after_control,
                        severity_model=model,
                        seed=int(seed),
                        severity_multiplier=scenario_severity * (1.0 - control.severity_reduction),
                        frequency_bound=frequency_bound,
                    )

                    base_premium = float(strategy.get("premium", 0.0))
                    effective_premium = discounted_premium(base_premium, control)
                    policy = _policy_from_strategy(strategy, effective_premium)
                    insured = apply_insurance(controlled_annual, policy)
                    costs = insured.residual_loss + control.annual_cost + effective_premium
                    if sample_dir is not None:
                        folder = Path(sample_dir)
                        folder.mkdir(parents=True, exist_ok=True)
                        # Use ordinal filenames; user-provided labels never become paths.
                        target = folder / f'cell_{len(rows):04d}.csv.gz'
                        if target.exists():
                            raise FileExistsError(target)
                        pd.DataFrame({'gross_loss': controlled_annual, 'payout': insured.payout,
                                      'retained_loss': insured.residual_loss, 'total_cost': costs}).to_csv(
                                          target, index=False, compression={'method': 'gzip', 'mtime': 0})

                    cost_metrics = summarize_costs(
                        costs,
                        baseline_expected,
                        residual_losses=insured.residual_loss,
                    )
                    coverage_metrics = coverage_summary(insured)
                    payout_tail = summarize_payout_tail(insured.payout, effective_premium)

                    rows.append({
                        "model": model_label,
                        "distribution": model["distribution"],
                        "scenario": scenario_name,
                        "seed": int(seed),
                        "strategy": strategy_name,
                        **cost_metrics,
                        **coverage_metrics,
                        **payout_tail,
                        "mean_loss_before_strategy": baseline_expected,
                        "mean_strategy_loss_before_insurance": float(controlled_annual.mean()),
                        "mean_residual_loss": float(insured.residual_loss.mean()),
                        "mean_payout": float(insured.payout.mean()),
                        "frequency_lambda_before_control": base_frequency,
                        "frequency_lambda_after_control": frequency_after_control,
                        "frequency_reduction": control.frequency_reduction,
                        "severity_reduction": control.severity_reduction,
                        "control_cost": control.annual_cost,
                        "premium_before_discount": base_premium,
                        "premium_discount_rate": control.premium_discount_rate,
                        "effective_premium": effective_premium,
                        "deductible": policy.deductible,
                        "coverage_limit": policy.coverage_limit,
                        "coinsurance": policy.coinsurance,
                        "sample_file": f'samples/cell_{len(rows):04d}.csv.gz' if sample_dir is not None else '',
                    })

    elapsed = time.perf_counter() - started
    results = pd.DataFrame(rows)
    metadata = {
        "data_source": data_source,
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "data_sha256": data_hash,
        "input_manifest": input_manifest,
        "metric_definition": 'VaR: linear sample quantile; CVaR: empirical Expected Shortfall with fractional tail boundary',
        "insurance_basis": 'annual aggregate deductible and pre-coinsurance coverage layer limit',
        "random_protocol": {'version': 'poisson_thinning_crn_v1', 'frequency_bound': frequency_bound,
                            'scope': 'same seed/model/n/envelope across scenarios and strategies; independent seeds'},
        "n_loss_records": int(len(losses)),
        "candidate_fits": fits["candidates"],
        "elapsed_seconds": elapsed,
        "paper_framework": {
            "coverage": "deductible, coverage_limit, coinsurance, payout, coverage_ratio, coverage_gap_ratio, limit_hit_rate",
            "solvency_proxy": "payout VaR/CVaR and payout/premium loss_ratio_proxy; not a full insurer solvency model",
            "data_collection": "dataset validation, quality manifest, EDA and loss-distribution fitting",
            "incentives": "frequency/severity control reductions plus configurable synthetic premium discount",
        },
        "runtime": {
            "python_version": sys.version.split()[0],
            "platform": platform.platform(),
            "machine": platform.machine(),
            "processor": platform.processor(),
        },
        "config": cfg,
    }
    return results, metadata


def save_experiment(results: pd.DataFrame, metadata: dict, out_dir: str | Path) -> None:
    out = Path(out_dir)
    if (out / 'raw_results' / 'experiment_results.csv').exists():
        raise FileExistsError('Results already exist; use a new run output directory')
    (out / "raw_results").mkdir(parents=True, exist_ok=True)
    results.to_csv(out / "raw_results" / "experiment_results.csv", index=False)
    with open(out / "raw_results" / "metadata.json", "w", encoding="utf-8") as f:
        json.dump(metadata, f, indent=2, ensure_ascii=False)
