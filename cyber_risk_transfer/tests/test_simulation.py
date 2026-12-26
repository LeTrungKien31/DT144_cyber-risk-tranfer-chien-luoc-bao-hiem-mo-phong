import numpy as np
from src.simulation import simulate_annual_losses


def test_simulation_is_reproducible_for_fixed_seed():
    a = simulate_annual_losses(
        n_simulations=200,
        frequency_lambda=1.2,
        severity_model={"distribution": "lognormal", "mu": 10.0, "sigma": 0.6},
        seed=42,
    )
    b = simulate_annual_losses(
        n_simulations=200,
        frequency_lambda=1.2,
        severity_model={"distribution": "lognormal", "mu": 10.0, "sigma": 0.6},
        seed=42,
    )
    np.testing.assert_allclose(a, b)


def test_simulation_returns_nonnegative_annual_losses():
    x = simulate_annual_losses(
        n_simulations=100,
        frequency_lambda=0.8,
        severity_model={"distribution": "lognormal", "mu": 9.0, "sigma": 0.7},
        seed=1,
    )
    assert len(x) == 100
    assert (x >= 0).all()
