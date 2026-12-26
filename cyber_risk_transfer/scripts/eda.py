from __future__ import annotations
from pathlib import Path
import sys
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from scipy import stats
from src.data_quality import load_ugransome
from src.loss_models import fit_candidate_distributions
import argparse

DATA = ROOT / "data" / "processed" / "cleaned.csv"
FIG = ROOT / "results" / "figures" / "eda"
RAW_RESULTS = ROOT / "results" / "raw_results"


def _pdf(model: dict, x: np.ndarray) -> np.ndarray:
    name = model["distribution"]
    if name == "lognormal":
        return stats.lognorm.pdf(x, model["sigma"], loc=0, scale=np.exp(model["mu"]))
    if name == "gamma":
        return stats.gamma.pdf(x, model["shape"], loc=0, scale=model["scale"])
    if name == "pareto":
        return stats.pareto.pdf(x, model["shape"], loc=0, scale=model["scale"])
    raise ValueError(name)


def main() -> None:
    global FIG, RAW_RESULTS
    parser = argparse.ArgumentParser()
    parser.add_argument('--out', type=Path, default=ROOT / 'results')
    args = parser.parse_args()
    FIG = args.out / 'figures/eda'
    RAW_RESULTS = args.out / 'raw_results'
    df = load_ugransome(DATA)
    loss = pd.to_numeric(df["USD"], errors="coerce")
    loss = loss[np.isfinite(loss) & (loss > 0)].to_numpy(float)
    fits = fit_candidate_distributions(loss)

    FIG.mkdir(parents=True, exist_ok=True)
    RAW_RESULTS.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(fits["candidates"]).to_csv(RAW_RESULTS / "distribution_fit.csv", index=False)

    fig, ax = plt.subplots(figsize=(8, 5))
    ax.hist(loss, bins=50)
    ax.set_title("UGRansome: phân phối tổn thất USD")
    ax.set_xlabel("USD")
    ax.set_ylabel("Tần suất")
    fig.tight_layout(); fig.savefig(FIG / "loss_histogram.png", dpi=180); plt.close(fig)

    fig, ax = plt.subplots(figsize=(8, 5))
    ax.hist(np.log1p(loss), bins=50)
    ax.set_title("Phân phối log(1 + USD)")
    ax.set_xlabel("log(1 + USD)")
    fig.tight_layout(); fig.savefig(FIG / "loss_log_histogram.png", dpi=180); plt.close(fig)

    fig, ax = plt.subplots(figsize=(8, 3.8))
    ax.boxplot(loss, vert=False)
    ax.set_title("Boxplot tổn thất USD")
    ax.set_xlabel("USD")
    fig.tight_layout(); fig.savefig(FIG / "loss_boxplot.png", dpi=180); plt.close(fig)

    upper = float(np.quantile(loss, 0.995))
    xs = np.linspace(max(float(loss.min()), 1e-9), upper, 500)
    fig, ax = plt.subplots(figsize=(8, 5))
    ax.hist(loss[loss <= upper], bins=50, density=True, alpha=0.45, label="Empirical")
    for model in fits["candidates"]:
        ax.plot(xs, _pdf(model, xs), label=f"{model['distribution']} (AIC={model['aic']:.0f})")
    ax.set_title("Độ phù hợp phân phối tổn thất")
    ax.set_xlabel("USD (<= 99.5th percentile)")
    ax.legend()
    fig.tight_layout(); fig.savefig(FIG / "distribution_fit.png", dpi=180); plt.close(fig)

    for col in ["Family", "Threats", "Protocol"]:
        if col in df.columns:
            counts = df[col].astype(str).value_counts().head(12)
            fig, ax = plt.subplots(figsize=(8, 5))
            counts.sort_values().plot(kind="barh", ax=ax)
            ax.set_title(f"Top {col}")
            ax.set_xlabel("Số bản ghi")
            fig.tight_layout(); fig.savefig(FIG / f"{col.lower()}_distribution.png", dpi=180); plt.close(fig)

    print(pd.DataFrame(fits["candidates"]).to_string(index=False))


if __name__ == "__main__":
    main()
