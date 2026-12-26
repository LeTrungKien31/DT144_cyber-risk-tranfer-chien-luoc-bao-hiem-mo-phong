"""Catch scope mixing, incorrect units/CI and omitted standalone slide images."""
import numpy as np
import pandas as pd
import pytest
from scripts import generate_report


def comparison_data():
    rows = []
    for strategy, cost, tail in [('self_retain', 41000, 255000),
                                 ('control', 33000, 148000),
                                 ('insurance', 29000, 77000),
                                 ('control_plus_insurance', 37000, 55000)]:
        rows.append(dict(distribution='gamma', scenario='high', strategy=strategy,
                         expected_cost_mean=cost, expected_cost_ci95=1000,
                         cvar95_mean=tail, cvar95_ci95=2000, n_runs=3))
    wrong = dict(rows[0], expected_cost_mean=999999, cvar95_mean=999999)
    return pd.DataFrame([dict(wrong, distribution='lognormal'),
                         dict(wrong, scenario='low'), *reversed(rows)])


def test_gamma_high_figure_plots_saved_means_and_ci_in_thousands(tmp_path):
    assert hasattr(generate_report, 'plot_gamma_high_cost_risk'), 'Missing run-derived figure'
    figure = generate_report.plot_gamma_high_cost_risk(comparison_data())
    try:
        assert len(figure.axes) == 1
        axis = figure.axes[0]
        np.testing.assert_allclose([bar.get_height() for bar in axis.patches],
                                   [41, 33, 29, 37, 255, 148, 77, 55])
        assert [tick.get_text() for tick in axis.get_xticklabels()] == [
            'Risk Retention', 'Cyber Control', 'Cyber Insurance', 'Control + Insurance']
        assert [text.get_text() for text in axis.get_legend().get_texts()] == [
            'Chi phí kỳ vọng', 'CVaR95 tổng chi phí']
        assert axis.get_ylim()[0] == 0
        # Independently checked endpoints: mean ± CI95, in thousand USD.
        errorbars = [item for item in axis.containers if hasattr(item, 'has_yerr')]
        cost_segments = errorbars[0].lines[2][0].get_segments()
        tail_segments = errorbars[1].lines[2][0].get_segments()
        np.testing.assert_allclose(cost_segments[0][:, 1], [40, 42])
        np.testing.assert_allclose(tail_segments[0][:, 1], [253, 257])
        cost_centers = [bar.get_x() + bar.get_width()/2 for bar in axis.patches[:4]]
        tail_centers = [bar.get_x() + bar.get_width()/2 for bar in axis.patches[4:]]
        np.testing.assert_allclose((np.array(cost_centers)+tail_centers)/2,
                                   [0, 1, 2, 3], atol=1e-12)
        destination = tmp_path / 'gamma_high_cost_risk.png'
        figure.savefig(destination)
        from PIL import Image
        with Image.open(destination) as raster:
            assert raster.format == 'PNG' and raster.width > 1000
    finally:
        generate_report.plt.close(figure)


@pytest.mark.parametrize('invalid', ['missing', 'duplicate', 'nonfinite', 'too_few_runs'])
def test_gamma_high_figure_rejects_incomplete_or_invalid_results(invalid):
    frame = comparison_data()
    if invalid == 'missing':
        frame = frame.drop(index=2)
    elif invalid == 'duplicate':
        frame = pd.concat([frame, frame.iloc[[2]]])
    elif invalid == 'nonfinite':
        frame.loc[2, 'cvar95_ci95'] = float('nan')
    else:
        frame.loc[2, 'n_runs'] = 2
    assert hasattr(generate_report, 'plot_gamma_high_cost_risk'), 'Missing run-derived figure'
    with pytest.raises(ValueError):
        generate_report.plot_gamma_high_cost_risk(frame)


def test_submission_includes_standalone_gamma_high_figure(tmp_path):
    from scripts.package_submission import submission_files
    image = tmp_path / 'results/runs/test/figures/gamma_high_cost_risk.png'
    image.parent.mkdir(parents=True)
    image.write_bytes(b'allowlist fixture')
    assert image in submission_files(tmp_path, image.parents[1])
