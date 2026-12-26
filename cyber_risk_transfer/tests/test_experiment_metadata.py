from pathlib import Path
import yaml
from src.experiment import run_experiment


def test_experiment_records_runtime_environment(tmp_path: Path):
    cfg = {
        'data': {'demo_rows': 200, 'loss_column': 'USD'},
        'experiment': {'n_simulations': 100, 'seeds': [7]},
        'frequency': {'lambda': 0.5},
        'loss_model': {'baseline': 'lognormal'},
        'scenarios': {'low': {'frequency_multiplier': 1.0, 'severity_multiplier': 1.0}},
        'strategies': {'self_retain': {
            'control_effectiveness': 0.0, 'control_cost': 0.0, 'premium': 0.0,
            'deductible': 0.0, 'limit': 0.0,
        }},
    }
    path = tmp_path / 'cfg.yaml'
    path.write_text(yaml.safe_dump(cfg), encoding='utf-8')
    _, metadata = run_experiment(path)
    assert 'runtime' in metadata
    for key in ['python_version', 'platform', 'machine', 'processor']:
        assert key in metadata['runtime']
