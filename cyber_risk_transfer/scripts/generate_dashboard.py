from __future__ import annotations
from pathlib import Path
import json
import sys
import argparse
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import pandas as pd
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from src.dashboard_data import (paper_framework_cards, load_dashboard_run,
                                FRAMEWORK_MAPPING, STRATEGY_LABELS)
from src.artifacts import latest_run_directory

def export_dashboard(run: str | Path) -> None:
    run = Path(run)
    bundle = load_dashboard_run(run)
    results, quality, metadata = (bundle[k] for k in ['results', 'manifest', 'metadata'])
    payload = {}
    for (scenario, distribution, strategy), group in results.groupby(["scenario", "distribution", "strategy"]):
        payload[f"{scenario}|{distribution}|{strategy}"] = paper_framework_cards(group, quality)
    for cards in payload.values():
        for fields in cards.values():
            for key, value in fields.items():
                if isinstance(value, float) and not np.isfinite(value):
                    fields[key] = None
    raw = run / 'raw_results'
    (raw / 'paper_framework_summary.json').write_text(json.dumps(payload, indent=2, ensure_ascii=False,
                                                                allow_nan=False), encoding='utf-8')
    pd.DataFrame(FRAMEWORK_MAPPING).to_csv(raw / 'paper_framework_mapping.csv', index=False)
    baseline = metadata.get('config', {}).get('loss_model', {}).get('baseline')
    if baseline is None:
        baseline = results[results.model == 'baseline'].distribution.iloc[0]
    scenario = 'high' if 'high' in set(results.scenario) else results.scenario.iloc[0]
    scope = results[(results.distribution == baseline) & (results.scenario == scenario)]
    means = scope.groupby('strategy').mean(numeric_only=True)
    means.index = [STRATEGY_LABELS.get(x, x) for x in means.index]
    figures = run / 'figures'
    figures.mkdir(parents=True, exist_ok=True)
    definitions = [
        ('framework_coverage', ['mean_payout', 'mean_residual_loss'], ['Payout', 'Retained loss'],
         'Phạm vi bảo hiểm: chi trả và tổn thất giữ lại', True),
        ('framework_payout_tail', ['payout_var95', 'payout_cvar95'], ['Payout VaR95', 'Payout CVaR95'],
         'Áp lực chi trả: tail-risk proxy, không phải solvency đầy đủ', False),
        ('framework_incentives', ['control_cost', 'effective_premium', 'mean_residual_loss'],
         ['Chi phí control', 'Effective premium', 'Retained loss'],
         'Cơ chế khuyến khích: cấu thành expected total cost', True),
    ]
    for filename, columns, labels, title, stacked in definitions:
        if not set(columns).issubset(means.columns):
            raise ValueError('Run lacks framework metrics for ' + filename)
        fig, ax = plt.subplots(figsize=(9, 4.5))
        means[columns].rename(columns=dict(zip(columns, labels))).plot.bar(stacked=stacked, ax=ax)
        ax.set(title=title + f'\n{baseline} / {scenario} / mean của {scope.seed.nunique()} seed',
               xlabel='Chiến lược', ylabel='USD proxy / năm')
        ax.tick_params(axis='x', labelrotation=12)
        fig.tight_layout(); fig.savefig(figures / (filename + '.png'), dpi=160); plt.close(fig)
    print(f'Exported 4 framework mappings, {len(payload)} metric panels and 3 figures: {run}')


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument('--out', type=Path, default=latest_run_directory(ROOT))
    export_dashboard(parser.parse_args().out)


if __name__ == "__main__":
    main()
