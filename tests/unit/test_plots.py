"""Tests for src/evaluation/plots.py (RQ1 classification figures, K2)."""

import matplotlib

matplotlib.use("Agg")

import numpy as np
import pandas as pd
import pytest

from src.evaluation import plots

MODELS = ["A", "B", "C", "D", "E", "F", "Dummy"]


def _summary() -> pd.DataFrame:
    auc = [0.60, 0.70, 0.65, 0.55, 0.68, 0.62, 0.50]
    return pd.DataFrame(
        {
            "exp_id": "EXP-TEST",
            "model": MODELS,
            "AUC_mean": auc,
            "AUC_std": 0.01,
            "F1_mean": [0.5, 0.6, 0.55, 0.45, 0.58, 0.52, 0.0],
            "best": [name == "B" for name in MODELS],
        }
    )


def _oof(seed: int = 0) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    rows = []
    for model in MODELS:
        for fold in range(5):
            y = rng.integers(0, 2, 40)
            prob = np.clip(0.3 * y + rng.random(40) * 0.7, 0, 1)
            rows.append(pd.DataFrame({"model": model, "fold": fold, "y_true": y, "y_prob": prob}))
    return pd.concat(rows, ignore_index=True)


def _fold_metrics() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "model": ["B"] * 5 + ["A"] * 5,
            "fold": list(range(5)) * 2,
            "TP": [10] * 10,
            "FP": [4] * 10,
            "TN": [20] * 10,
            "FN": [6] * 10,
        }
    )


def _feature_types(path) -> str:
    """Three features, so the figure titles say "all 3 features"."""
    pd.DataFrame(
        {
            "column": ["a", "b", "c"],
            "type": ["categorical", "categorical", "continuous"],
            "reason": "test",
        }
    ).to_csv(path, index=False)
    return str(path)


def _rq1() -> pd.DataFrame:
    rows = []
    for technique in ["mi", "l1", "rf"]:
        for k in [10, 25, 50, 100]:
            rows.append(
                {"technique": technique, "k": k, "model": "B", "AUC_mean": 0.69, "F1_mean": 0.59}
            )
    return pd.DataFrame(rows)


def test_top_models_skip_dummy_and_sort_by_auc():
    assert plots.top_models(_summary(), 5) == ["B", "E", "C", "F", "A"]


def test_mean_roc_runs_from_corner_to_corner_and_never_falls():
    fpr, tpr = plots.mean_roc(_oof(), "B")
    assert fpr[0] == 0 and fpr[-1] == 1
    assert tpr[0] == 0 and tpr[-1] == 1
    assert np.all(np.diff(tpr) >= -1e-12)


def test_mean_roc_unknown_model():
    with pytest.raises(ValueError, match="No out-of-fold"):
        plots.mean_roc(_oof(), "missing")


def test_confusion_totals_sum_the_folds():
    counts = plots.confusion_totals(_fold_metrics(), "B")
    assert counts.tolist() == [[100, 20], [30, 50]]


def test_titles_use_the_real_feature_count():
    """The number of features comes from the data (data version 2: 132), never a fixed 778."""
    roc = plots.plot_roc(_oof(), _summary(), n_features=132)
    confusion = plots.plot_confusion(np.array([[5, 1], [2, 4]]), "B", n_features=132)
    for fig in (roc, confusion):
        title = fig.axes[0].get_title()
        assert "132 features" in title and "778" not in title
        matplotlib.pyplot.close(fig)


def test_metric_vs_k_needs_the_model():
    with pytest.raises(ValueError, match="No reduced-set"):
        plots.plot_metric_vs_k(_rq1(), _summary(), "A", n_features=3)


def test_classification_figures_write_svg_and_png(tmp_path):
    raw_dir, tables, figures = tmp_path / "raw", tmp_path / "tables", tmp_path / "figures"
    raw_dir.mkdir()
    tables.mkdir()
    _summary().to_csv(tables / "cls_full.csv", index=False)
    _rq1().to_csv(tables / "cls_rq1.csv", index=False)
    _oof().to_csv(raw_dir / "EXP-TEST_oof.csv", index=False)
    _fold_metrics().to_csv(raw_dir / "EXP-TEST_fold_metrics.csv", index=False)
    cfg = {
        "paths": {
            "results_raw": str(raw_dir),
            "results_tables": str(tables),
            "results_figures": str(figures),
            "feature_types": _feature_types(tmp_path / "feature_types.csv"),
        }
    }
    written = plots.classification_figures(cfg)
    names = sorted(path.name for path in written)
    assert names == sorted(
        f"{stem}.{ext}"
        for stem in ["cls_roc_top5", "cls_confusion_B", "rq1_metric_vs_k"]
        for ext in ["svg", "png"]
    )
    assert all(path.stat().st_size > 0 for path in written)


def test_classification_figures_need_one_best_model(tmp_path):
    tables = tmp_path / "tables"
    tables.mkdir()
    (tmp_path / "raw").mkdir()
    summary = _summary().assign(best=False)
    summary.to_csv(tables / "cls_full.csv", index=False)
    _rq1().to_csv(tables / "cls_rq1.csv", index=False)
    _oof().to_csv(tmp_path / "raw" / "EXP-TEST_oof.csv", index=False)
    _fold_metrics().to_csv(tmp_path / "raw" / "EXP-TEST_fold_metrics.csv", index=False)
    cfg = {
        "paths": {
            "results_raw": str(tmp_path / "raw"),
            "results_tables": str(tables),
            "results_figures": str(tmp_path / "figures"),
            "feature_types": _feature_types(tmp_path / "feature_types.csv"),
        }
    }
    with pytest.raises(ValueError, match="exactly one best"):
        plots.classification_figures(cfg)
