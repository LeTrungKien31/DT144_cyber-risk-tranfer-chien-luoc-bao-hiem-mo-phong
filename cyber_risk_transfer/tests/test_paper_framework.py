import numpy as np
import pytest

from src.insurance import PolicyTerms, apply_insurance, coverage_summary
from src.control import ControlTerms, controlled_frequency, apply_severity_control, discounted_premium
from src.metrics import summarize_payout_tail


def test_insurance_applies_deductible_limit_and_coinsurance():
    policy = PolicyTerms(premium=20_000, deductible=10_000, coverage_limit=100_000, coinsurance=0.8)
    result = apply_insurance(np.array([5_000.0, 60_000.0, 200_000.0]), policy)
    np.testing.assert_allclose(result.payout, [0.0, 40_000.0, 80_000.0])
    np.testing.assert_allclose(result.residual_loss, [5_000.0, 20_000.0, 120_000.0])
    np.testing.assert_array_equal(result.limit_hit, [False, False, True])


def test_coverage_summary_handles_zero_losses_and_reports_gap():
    policy = PolicyTerms(premium=10_000, deductible=0, coverage_limit=50, coinsurance=1.0)
    result = apply_insurance(np.array([0.0, 100.0]), policy)
    summary = coverage_summary(result)
    assert summary["coverage_ratio"] == pytest.approx(0.5)
    assert summary["coverage_gap_ratio"] == pytest.approx(0.5)
    assert summary["limit_hit_rate"] == pytest.approx(0.5)


def test_control_separates_frequency_severity_and_premium_incentive():
    terms = ControlTerms(
        annual_cost=15_000,
        frequency_reduction=0.25,
        severity_reduction=0.40,
        premium_discount_rate=0.10,
    )
    assert controlled_frequency(4.0, terms) == pytest.approx(3.0)
    np.testing.assert_allclose(apply_severity_control(np.array([100.0, 200.0]), terms), [60.0, 120.0])
    assert discounted_premium(20_000, terms) == pytest.approx(18_000)


def test_invalid_control_rates_are_rejected():
    with pytest.raises(ValueError):
        ControlTerms(annual_cost=0, frequency_reduction=1.1, severity_reduction=0)


def test_payout_tail_summary_reports_var_cvar_and_loss_ratio():
    payouts = np.array([0.0, 10.0, 20.0, 100.0])
    summary = summarize_payout_tail(payouts, premium=20.0)
    assert summary["mean_payout"] == pytest.approx(32.5)
    assert summary["payout_var95"] == pytest.approx(np.quantile(payouts, 0.95))
    assert summary["payout_cvar95"] == pytest.approx(100.0)
    assert summary["loss_ratio_proxy"] == pytest.approx(1.625)


def test_zero_premium_has_no_loss_ratio_proxy():
    summary = summarize_payout_tail(np.array([10.0, 20.0]), premium=0.0)
    assert np.isnan(summary["loss_ratio_proxy"])


def test_experiment_exposes_paper_framework_metrics(tmp_path):
    import yaml
    from src.experiment import run_experiment

    cfg = {
        "data": {"demo_rows": 300, "loss_column": "USD"},
        "experiment": {"n_simulations": 300, "seeds": [42]},
        "frequency": {"lambda": 1.0},
        "loss_model": {"baseline": "lognormal"},
        "scenarios": {"medium": {"frequency_multiplier": 1.0, "severity_multiplier": 1.0}},
        "strategies": {
            "control_plus_insurance": {
                "control_frequency_reduction": 0.25,
                "control_severity_reduction": 0.40,
                "control_cost": 15000.0,
                "premium": 20000.0,
                "premium_discount_rate": 0.10,
                "deductible": 10000.0,
                "limit": 250000.0,
                "coinsurance": 0.8,
            }
        },
    }
    path = tmp_path / "config.yaml"
    path.write_text(yaml.safe_dump(cfg), encoding="utf-8")

    results, _ = run_experiment(path)
    row = results.iloc[0]
    for key in [
        "coverage_ratio", "coverage_gap_ratio", "limit_hit_rate",
        "payout_var95", "payout_cvar95", "loss_ratio_proxy",
        "frequency_lambda_after_control", "severity_reduction",
        "effective_premium",
    ]:
        assert key in results.columns
    assert row["frequency_lambda_after_control"] == pytest.approx(0.75)
    assert row["severity_reduction"] == pytest.approx(0.40)
    assert row["effective_premium"] == pytest.approx(18000.0)


def test_experiment_is_reproducible_for_same_seed(tmp_path):
    import yaml
    from src.experiment import run_experiment

    cfg = {
        "data": {"demo_rows": 250, "loss_column": "USD"},
        "experiment": {"n_simulations": 200, "seeds": [7]},
        "frequency": {"lambda": 0.8},
        "loss_model": {"baseline": "lognormal"},
        "scenarios": {"medium": {"frequency_multiplier": 1.0, "severity_multiplier": 1.0}},
        "strategies": {"self_retain": {"control_effectiveness": 0.0, "control_cost": 0.0, "premium": 0.0, "deductible": 0.0, "limit": 0.0}},
    }
    path = tmp_path / "config.yaml"
    path.write_text(yaml.safe_dump(cfg), encoding="utf-8")
    a, _ = run_experiment(path)
    b, _ = run_experiment(path)
    assert a["expected_cost"].tolist() == b["expected_cost"].tolist()
    assert a["cvar95"].tolist() == b["cvar95"].tolist()


def test_data_quality_report_and_cleaning(tmp_path):
    import pandas as pd
    from src.data_quality import load_ugransome, quality_report, clean_ugransome

    df = pd.DataFrame({
        "USD": [100, 100, -5, None, 250],
        "Family": ["A", "A", "B", "C", "D"],
        "Threats": ["x", "x", "y", "z", "w"],
    })
    path = tmp_path / "sample.csv"
    df.to_csv(path, index=False)

    loaded = load_ugransome(path)
    report = quality_report(loaded)
    assert report["rows_raw"] == 5
    assert report["missing_cells"] == 1
    assert report["duplicate_rows"] == 1

    clean = clean_ugransome(loaded)
    assert clean["USD"].tolist() == [100.0, 250.0]
    assert "Family" in clean.columns


def test_dashboard_framework_cards_map_paper_metrics():
    import pandas as pd
    from src.dashboard_data import paper_framework_cards

    df = pd.DataFrame([
        {
            "coverage_ratio": 0.6,
            "coverage_gap_ratio": 0.4,
            "limit_hit_rate": 0.2,
            "payout_cvar95": 300000.0,
            "loss_ratio_proxy": 0.7,
            "frequency_reduction": 0.25,
            "severity_reduction": 0.40,
            "premium_discount_rate": 0.10,
        }
    ])
    cards = paper_framework_cards(df, data_quality={"rows_clean_positive_usd": 1234, "missing_rate": 0.01})
    assert cards["coverage"]["coverage_ratio"] == pytest.approx(0.6)
    assert cards["solvency"]["payout_cvar95"] == pytest.approx(300000.0)
    assert cards["data_collection"]["records"] == 1234
    assert cards["incentives"]["severity_reduction"] == pytest.approx(0.40)
