from __future__ import annotations
from pathlib import Path
import json
import sys
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.data import sha256_file
from src.data_quality import load_ugransome, quality_report
import numpy as np

RAW = ROOT / "data" / "raw" / "ugransome.csv"
OUT = ROOT / "data" / "raw" / "data_quality.json"


def main() -> None:
    df = load_ugransome(RAW)
    report = quality_report(df)
    usd = __import__("pandas").to_numeric(df["USD"], errors="coerce")
    report.update({
        "dataset": "UGRansome",
        "source": "https://www.kaggle.com/datasets/nkongolo/ugransome-dataset",
        "license": "Unverified for local snapshot; verify Kaggle terms before redistribution",
        "raw_sha256": sha256_file(RAW),
        "positive_usd_rows": int((np.isfinite(usd) & (usd > 0)).sum()),
        "non_numeric_or_missing_usd_rows": int(usd.isna().sum()),
    })
    OUT.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(report, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
