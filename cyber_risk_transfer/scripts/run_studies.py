from __future__ import annotations
import argparse
from pathlib import Path
import sys
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.experiment import _load_config
from src.data import load_loss_column
from src.loss_models import fit_candidate_distributions
from src.studies import sensitivity, ablation, optimization, convergence


def run_studies(config, data, out, study='all'):
    cfg = _load_config(config)
    fits = fit_candidate_distributions(load_loss_column(data, cfg['data']['loss_column']))
    model = next(x for x in fits['candidates'] if x['distribution'] == cfg['loss_model']['baseline'])
    folder = Path(out) / 'raw_results'
    folder.mkdir(parents=True, exist_ok=True)
    for name, fn in {'sensitivity': sensitivity, 'ablation': ablation, 'optimization': optimization,
                     'convergence': convergence}.items():
        if study not in ('all', name):
            continue
        target = folder / (name + '_runs.csv')
        if target.exists():
            raise FileExistsError(target)
        if name == 'convergence':
            variant = next(x for x in sorted(fits['candidates'], key=lambda f: f['aic'])
                           if x['distribution'] != model['distribution'])
            result = fn(cfg, [model, variant])
        else:
            result = fn(cfg, model)
        if name == 'optimization':
            runs, best = result
            best.to_csv(folder / 'optimization_best.csv', index=False)
        else:
            runs = result
        runs.to_csv(target, index=False)
        print(f'{name}: {len(runs)} seed-level results -> {target}')


def main(study='all'):
    parser = argparse.ArgumentParser()
    parser.add_argument('--config', default=ROOT / 'config/scenarios.yaml', type=Path)
    parser.add_argument('--data', default=ROOT / 'data/processed/losses.csv', type=Path)
    parser.add_argument('--out', required=True, type=Path)
    args = parser.parse_args()
    run_studies(args.config, args.data, args.out, study)


if __name__ == '__main__':
    main()
