import numpy as np
from src.metrics import var, cvar, summarize_costs


def test_var_uses_requested_quantile():
    x = np.array([1, 2, 3, 4, 100], dtype=float)
    assert var(x, 0.8) == np.quantile(x, 0.8)


def test_cvar_is_mean_of_tail_at_or_above_var():
    x = np.array([1, 2, 3, 4, 100], dtype=float)
    threshold = np.quantile(x, 0.8)
    expected = x[x >= threshold].mean()
    assert cvar(x, 0.8) == expected


def test_summarize_costs_contains_required_dt144_metrics():
    x = np.array([10, 20, 30, 40, 50], dtype=float)
    summary = summarize_costs(x, baseline_expected=40.0)
    for key in ["expected_cost", "var95", "cvar95", "residual_risk"]:
        assert key in summary
