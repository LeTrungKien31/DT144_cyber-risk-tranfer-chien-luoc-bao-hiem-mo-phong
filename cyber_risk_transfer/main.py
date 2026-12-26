from __future__ import annotations
import argparse
from pathlib import Path
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from src.experiment import run_experiment, save_experiment
from src.analysis import aggregate_seed_results, choose_best_strategy, paired_strategy_comparisons
from src.artifacts import new_run_directory

ROOT = Path(__file__).resolve().parent


def make_figures(results: pd.DataFrame, out_dir: Path) -> None:
    figdir = out_dir / "figures"
    figdir.mkdir(parents=True, exist_ok=True)
    base = results[(results["model"] == "baseline")].groupby(["scenario", "strategy"], as_index=False).agg(
        expected_cost=("expected_cost", "mean"),
        cvar95=("cvar95", "mean"),
        residual_risk=("residual_risk", "mean"),
    )

    for metric, ylabel, filename in [
        ("expected_cost", "Expected annual cost (USD)", "expected_cost.png"),
        ("cvar95", "CVaR 95% (USD)", "cvar95.png"),
        ("residual_risk", "Residual risk ratio", "residual_risk.png"),
    ]:
        pivot = base.pivot(index="strategy", columns="scenario", values=metric)
        ax = pivot.plot(kind="bar", figsize=(10, 5))
        ax.set_ylabel(ylabel)
        ax.set_xlabel("")
        ax.tick_params(axis="x", rotation=20)
        ax.figure.tight_layout()
        ax.figure.savefig(figdir / filename, dpi=180)
        plt.close(ax.figure)

    base.to_csv(out_dir / "raw_results" / "summary_baseline.csv", index=False)


def main():
    parser = argparse.ArgumentParser(description="DT144 cyber risk transfer Monte Carlo experiment")
    parser.add_argument("--config", default=str(ROOT / "config" / "scenarios.yaml"))
    default_data = ROOT / "data" / "processed" / "losses.csv"
    parser.add_argument("--data", default=str(default_data) if default_data.exists() else None, help="CSV containing a USD loss column (default: prepared UGRansome when available)")
    parser.add_argument('--demo', action='store_true', help='Explicit synthetic smoke test; no academic data claim')
    parser.add_argument("--out", default=None)
    args = parser.parse_args()

    if args.data is None and not args.demo:
        parser.error('Prepared data missing. Run scripts/prepare_data.py first, or pass --demo explicitly.')
    out = Path(args.out) if args.out else new_run_directory(ROOT)
    if out.exists():
        parser.error(f'Output already exists: {out}; choose a new directory')
    results, metadata = run_experiment(args.config, None if args.demo else args.data, sample_dir=out / 'samples')
    metadata['experiment_id'] = out.name
    save_experiment(results, metadata, out)
    make_figures(results, out)
    agg = aggregate_seed_results(results)
    agg.to_csv(out / "raw_results" / "seed_aggregation_ci95.csv", index=False)
    paired_strategy_comparisons(results).to_csv(out / 'raw_results/paired_comparisons_ci95.csv', index=False)
    choose_best_strategy(agg, "expected_cost_mean").to_csv(out / "raw_results" / "best_by_expected_cost.csv", index=False)
    choose_best_strategy(agg, "cvar95_mean").to_csv(out / "raw_results" / "best_by_cvar95.csv", index=False)
    logdir = out / "logs"
    logdir.mkdir(parents=True, exist_ok=True)
    (logdir / "run.log").write_text(
        f"data_source={metadata['data_source']}\n"
        f"elapsed_seconds={metadata['elapsed_seconds']:.6f}\n"
        f"rows={len(results)}\n",
        encoding="utf-8",
    )
    display = results[(results.model == "baseline")].groupby(["scenario", "strategy"])[
        ["expected_cost", "var95", "cvar95", "residual_risk"]
    ].mean().round(2)
    print(display)
    print(f"\nData source: {metadata['data_source']}")
    print(f"Elapsed: {metadata['elapsed_seconds']:.2f}s")


if __name__ == "__main__":
    main()
