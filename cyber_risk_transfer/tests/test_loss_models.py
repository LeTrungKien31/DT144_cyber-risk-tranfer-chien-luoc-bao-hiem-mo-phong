import numpy as np
from src.loss_models import fit_candidate_distributions


def test_fit_candidates_returns_lognormal_gamma_pareto_and_best_model():
    rng = np.random.default_rng(123)
    losses = rng.lognormal(mean=10.0, sigma=0.8, size=2000)
    result = fit_candidate_distributions(losses)
    names = {row["distribution"] for row in result["candidates"]}
    assert {"lognormal", "gamma", "pareto"}.issubset(names)
    assert result["best"]["distribution"] in names
