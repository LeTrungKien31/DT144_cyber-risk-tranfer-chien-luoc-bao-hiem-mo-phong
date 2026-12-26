import pandas as pd
from src.analysis import aggregate_seed_results, choose_best_strategy


def sample_results():
    return pd.DataFrame([
        {"model":"baseline","scenario":"high","strategy":"A","seed":1,"expected_cost":10.0,"cvar95":30.0},
        {"model":"baseline","scenario":"high","strategy":"A","seed":2,"expected_cost":12.0,"cvar95":28.0},
        {"model":"baseline","scenario":"high","strategy":"A","seed":3,"expected_cost":11.0,"cvar95":29.0},
        {"model":"baseline","scenario":"high","strategy":"B","seed":1,"expected_cost":20.0,"cvar95":22.0},
        {"model":"baseline","scenario":"high","strategy":"B","seed":2,"expected_cost":19.0,"cvar95":21.0},
        {"model":"baseline","scenario":"high","strategy":"B","seed":3,"expected_cost":21.0,"cvar95":20.0},
    ])


def test_aggregate_seed_results_adds_95_ci():
    agg = aggregate_seed_results(sample_results())
    assert {"expected_cost_mean", "expected_cost_ci95", "cvar95_mean", "cvar95_ci95"}.issubset(agg.columns)


def test_choose_best_strategy_can_optimize_expected_cost():
    best = choose_best_strategy(aggregate_seed_results(sample_results()), metric="expected_cost_mean")
    assert best.iloc[0]["strategy"] == "A"
