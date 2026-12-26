from __future__ import annotations
from pathlib import Path
import hashlib
import json
import numpy as np
import pandas as pd


def sha256_file(path: str | Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def load_loss_column(path: str | Path, column: str = "USD") -> np.ndarray:
    from .data_quality import load_ugransome
    df = load_ugransome(path) if column == 'USD' else pd.read_csv(path)
    if column not in df.columns:
        # UGRansome copies sometimes arrive without headers.
        if df.shape[1] == 14:
            df.columns = ["Time", "Protocol", "Flag", "Family", "Clusters", "SeedAddress", "ExpAddress",
                          "BTC", "USD", "Netflow_Bytes", "IPaddress", "Threats", "Port", "Prediction"]
        else:
            raise ValueError(f"column {column!r} not found")
    values = pd.to_numeric(df[column], errors="coerce")
    values = values[np.isfinite(values) & (values > 0)]
    if len(values) < 20:
        raise ValueError("dataset has fewer than 20 positive monetary-loss observations")
    return values.to_numpy(dtype=float)


def generate_demo_losses(n: int = 8000, seed: int = 2026) -> np.ndarray:
    """Synthetic loss sample for offline reproducibility; not a claim about real-world losses."""
    rng = np.random.default_rng(seed)
    core = rng.lognormal(mean=10.65, sigma=1.05, size=n)
    shock_n = max(1, n // 80)
    idx = rng.choice(n, size=shock_n, replace=False)
    core[idx] *= rng.uniform(4.0, 10.0, size=shock_n)
    return core.astype(float)


def write_manifest(path: str | Path, source: str, output: str | Path, rows: int) -> None:
    payload = {
        "source": source,
        "input_sha256": sha256_file(path) if Path(path).exists() else None,
        "processed_file": str(output),
        "rows_positive_unique": int(rows),
    }
    Path(output).with_suffix(".manifest.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")
