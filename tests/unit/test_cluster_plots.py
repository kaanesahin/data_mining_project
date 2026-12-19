"""Tests for src/clustering/plots.py, src/extension1/plots.py and scripts/make_figures.py (K4)."""

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import pytest

from scripts import make_figures
from src.clustering import plots
from src.extension1 import plots as e1_plots

ALGORITHMS = ["kmeans", "ward", "gmm"]
SIZES = [10, 25, 50, 100]


@pytest.fixture(autouse=True)
def close_figures():
    yield
    plt.close("all")


def test_profile_matrix_keeps_the_strongest_features():
    means = pd.DataFrame({"a": [0.1, -0.1], "b": [-2.0, 1.0], "c": [0.5, 0.7]}, index=[0, 1])
    matrix = plots.profile_matrix(means, n_rows=2)
    assert matrix.index.tolist() == ["b", "c"]
    assert matrix.loc["b"].tolist() == [-2.0, 1.0]


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("Indicator 2.7a: Parent-rated severity", "Parent-rated severity"),
        ("ADD/ADHD (T1 T2 T3)", "ADD/ADHD"),
        ("Special Therapy (S1)", "Special Therapy"),
        ("Number of conditions (of 24)", "Number of conditions (of 24)"),
    ],
)
def test_short_description(text, expected):
    assert plots.short_description(text) == expected


def test_k_selection_marks_solutions_below_the_size_rule():
    metrics = pd.DataFrame(
        {
            "algorithm": np.repeat(ALGORITHMS, 2),
            "k": [2, 3] * 3,
            "silhouette": [0.3, 0.2, 0.4, 0.1, 0.2, 0.25],
            "min_cluster_size": [500, 20, 500, 500, 500, 500],
        }
    )
    summary = pd.DataFrame({"algorithm": ALGORITHMS, "k": [2, 2, 3]})
    ax = plots.plot_k_selection(metrics, summary, min_size=100).axes[0]
    # Per algorithm: allowed solutions, solutions below the rule, ring around the chosen k.
    allowed, below, ring = (c.get_offsets().tolist() for c in ax.collections[:3])
    assert (allowed, below, ring) == ([[2.0, 0.3]], [[3.0, 0.2]], [[2.0, 0.3]])


def test_flourishing_bars_show_the_rates():
    rates = pd.DataFrame({"cluster": [0, 1], "n": [60, 40], "positive_rate": [0.8, 0.25]})
    ax = plots.plot_flourishing(rates, 0.58, "kmeans").axes[0]
    assert [bar.get_height() for bar in ax.patches] == pytest.approx([80.0, 25.0])


def test_profiles_write_every_value():
    matrix = pd.DataFrame({0: [1.5, -0.5], 1: [-1.0, 0.25]}, index=["a", "b"])
    figure = plots.plot_profiles(matrix, pd.Series([10, 20]), pd.Series({"a": "First"}), "ward")
    texts = [text.get_text() for text in figure.axes[0].texts]
    assert texts == ["+1.50", "-1.00", "-0.50", "+0.25"]
    labels = [label.get_text() for label in figure.axes[0].get_yticklabels()]
    assert labels == ["First  [a]", "b  [b]"]


def test_ari_uses_only_the_fixed_variant():
    rows = [
        (technique, size, algorithm, variant, 2, ari)
        for technique in ("mi", "l1", "rf")
        for size in SIZES
        for algorithm in ALGORITHMS
        for variant, ari in (("fixed", size / 100), ("reselected", 0.0))
    ]
    columns = ["technique", "n_features", "algorithm", "variant", "k", "ari"]
    axes = plots.plot_rq1_ari(pd.DataFrame(rows, columns=columns), 0.5).axes
    assert len(axes) == 3
    assert axes[0].lines[0].get_ydata().tolist() == [0.1, 0.25, 0.5, 1.0]


def test_extension1_figures_show_the_table_values():
    within = [
        ("within_technique", t, t, k, k / 200, 0.1, 0.05) for t in ("mi", "l1", "rf") for k in SIZES
    ]
    pairs = [("mi", "l1"), ("mi", "rf"), ("l1", "rf")]
    across = [("across_techniques", a, b, k, k / 400, 0.1, 0.05) for a, b in pairs for k in SIZES]
    columns = ["comparison", "technique_a", "technique_b", "k", "mean", "shuffled_mean"]
    summary = pd.DataFrame(within + across, columns=[*columns, "random_expected"])
    assert e1_plots.plot_within(summary).axes[2].lines[0].get_ydata().tolist() == [
        0.05,
        0.125,
        0.25,
        0.5,
    ]
    sizes = pd.DataFrame({"k": SIZES, "core_size": [3, 8, 15, 58], "shuffled_mean": [0, 1, 2, 3]})
    left, right = e1_plots.plot_across(summary, sizes).axes
    assert left.lines[1].get_ydata()[-1] == 0.25
    assert [bar.get_height() for bar in right.patches][:4] == [3, 8, 15, 58]


def test_missing_results_skip_only_their_group(monkeypatch, capsys, tmp_path):
    def missing(cfg):
        return pd.read_csv(tmp_path / "none.csv")

    monkeypatch.setattr(
        make_figures, "FIGURES", {"first": missing, "second": lambda cfg: [tmp_path / "a.svg"]}
    )
    monkeypatch.setattr("sys.argv", ["make_figures"])
    make_figures.main()
    printed = capsys.readouterr().out.splitlines()
    assert printed[0].startswith("first: skipped")
    assert printed[1].endswith("a.svg")
