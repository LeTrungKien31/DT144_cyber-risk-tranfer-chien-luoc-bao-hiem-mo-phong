from __future__ import annotations
from pathlib import Path
from datetime import datetime, timezone
import json
import sys
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.data import sha256_file
from src.data_quality import load_ugransome, quality_report, clean_ugransome

RAW = ROOT / "data" / "raw" / "ugransome.csv"
CLEANED = ROOT / "data" / "processed" / "cleaned.csv"
LOSSES = ROOT / "data" / "processed" / "losses.csv"
MANIFEST = ROOT / "data" / "processed" / "manifest.json"


def main() -> None:
    raw = load_ugransome(RAW)
    before = quality_report(raw)
    clean = clean_ugransome(raw)
    CLEANED.parent.mkdir(parents=True, exist_ok=True)
    clean.to_csv(CLEANED, index=False)
    clean[["USD"]].to_csv(LOSSES, index=False)

    manifest = {
        "dataset": "UGRansome",
        "source": "https://www.kaggle.com/datasets/nkongolo/ugransome-dataset",
        "license": "Unverified for local snapshot; verify Kaggle terms before redistribution",
        "prepared_at_utc": datetime.now(timezone.utc).isoformat(),
        "retrieval_date_recorded": None,
        "version": 'local snapshot identified by SHA-256; Kaggle version unverified',
        "raw_file": str(RAW.relative_to(ROOT)),
        "raw_sha256": sha256_file(RAW),
        "processed_loss_sha256": sha256_file(LOSSES),
        "cleaned_sha256": sha256_file(CLEANED),
        **before,
        "rows_clean_positive_usd": int(len(clean)),
        "cleaned_columns": [str(c) for c in clean.columns],
        "loss_column": "USD",
        "note": "UGRansome is a derived anomaly-detection dataset including synthetic signatures. USD is a severity proxy, not verified independent insurance claims. Annual frequency is an assumption.",
    }
    MANIFEST.write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(manifest, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
