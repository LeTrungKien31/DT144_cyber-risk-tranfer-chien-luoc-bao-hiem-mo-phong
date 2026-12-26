import numpy as np
from src.strategies import apply_control, insurance_payout, total_cost


def test_control_reduces_losses_by_effectiveness():
    losses = np.array([100.0, 200.0])
    got = apply_control(losses, effectiveness=0.25)
    np.testing.assert_allclose(got, [75.0, 150.0])


def test_insurance_payout_respects_deductible_and_limit():
    losses = np.array([5_000.0, 20_000.0, 700_000.0])
    got = insurance_payout(losses, deductible=10_000.0, limit=500_000.0)
    np.testing.assert_allclose(got, [0.0, 10_000.0, 500_000.0])


def test_total_cost_for_control_plus_insurance_adds_fixed_costs_and_residual():
    losses = np.array([100_000.0])
    got = total_cost(
        losses,
        control_effectiveness=0.40,
        control_cost=15_000.0,
        premium=8_000.0,
        deductible=10_000.0,
        limit=100_000.0,
    )
    # controlled loss 60k, payout 50k, residual 10k, fixed = 23k
    np.testing.assert_allclose(got, [33_000.0])
