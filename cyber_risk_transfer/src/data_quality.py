from __future__ import annotations
from pathlib import Path
import pandas as pd
import numpy as np

UGRANSOME_COLUMNS = [
    "Time", "Protocol", "Flag", "Family", "Clusters", "SeedAddress", "ExpAddress",
    "BTC", "USD", "Netflow_Bytes", "IPaddress", "Threats", "Port", "Prediction",
]


def load_ugransome(path: str | Path) -> pd.DataFrame:
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(path)
    df = pd.read_csv(path)
    if "USD" not in df.columns and df.shape[1] == len(UGRANSOME_COLUMNS):
        try:
            float(df.columns[8])  # A headerless first record has a numeric USD field.
        except (ValueError, TypeError) as error:
            raise ValueError('Invalid UGRansome schema: missing USD header') from error
        # Some mirrors are headerless; re-read without treating the first row as a header.
        df = pd.read_csv(path, header=None, names=UGRANSOME_COLUMNS)
    if "USD" not in df.columns:
        raise ValueError("UGRansome data must contain a USD column or exactly 14 columns")
    df = df.rename(columns={'Protcol': 'Protocol', 'SeddAddress': 'SeedAddress'})
    usd = pd.to_numeric(df['USD'], errors='coerce')
    if int((np.isfinite(usd) & (usd > 0)).sum()) == 0:
        raise ValueError('No finite positive USD values in input')
    return df


def quality_report(df: pd.DataFrame) -> dict[str, float | int | list[str]]:
    total_cells = int(df.shape[0] * df.shape[1])
    missing_cells = int(df.isna().sum().sum())
    duplicate_rows = int(df.duplicated().sum())
    return {
        "rows_raw": int(len(df)),
        "columns": int(df.shape[1]),
        "column_names": [str(c) for c in df.columns],
        "missing_cells": missing_cells,
        "missing_rate": float(missing_cells / total_cells) if total_cells else 0.0,
        "duplicate_rows": duplicate_rows,
        "duplicate_rate": float(duplicate_rows / len(df)) if len(df) else 0.0,
        'missing_by_column': {str(k): int(v) for k, v in df.isna().sum().items()},
        'usd_statistics': pd.to_numeric(df['USD'], errors='coerce').replace([np.inf, -np.inf], np.nan).describe().to_dict(),
        'prediction_counts': df['Prediction'].value_counts().to_dict() if 'Prediction' in df else {},
        'usd_unique': int(pd.to_numeric(df['USD'], errors='coerce').nunique()),
        'invalid_usd_rows': int((~np.isfinite(pd.to_numeric(df['USD'], errors='coerce')) |
                                 (pd.to_numeric(df['USD'], errors='coerce') <= 0)).sum()),
    }


def clean_ugransome(df: pd.DataFrame) -> pd.DataFrame:
    clean = df.copy()
    clean["USD"] = pd.to_numeric(clean["USD"], errors="coerce")
    clean = clean.loc[np.isfinite(clean["USD"]) & (clean["USD"] > 0)].copy()
    clean["USD"] = clean["USD"].astype(float)
    clean = clean.drop_duplicates()
    return clean.reset_index(drop=True)
