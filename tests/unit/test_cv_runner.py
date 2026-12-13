"""Unit tests for src/evaluation/cv_runner.py (TI-02, TI-03); synthetic data only."""

from pathlib import Path
from typing import ClassVar

import numpy as np
import pandas as pd
import pytest
from sklearn.dummy import DummyClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler

from src.common.io import load_config
from src.evaluation.cv_runner import (
    best_model,
    compare_to_full,
    fold_series,
    run_cv,
    summarize,
)
from src.evaluation.metrics import METRIC_NAMES

REPO_ROOT = Path(__file__).resolve().parents[2]
N_ROWS = 200

# The Dummy model never predicts 1, so precision, F1 and GPS are 0 by design (metrics.py warns).
pytestmark = pytest.mark.filterwarnings("ignore::RuntimeWarning")


@pytest.fixture(scope="module")
def cfg() -> dict:
    config = load_config(str(REPO_ROOT / "configs" / "shared" / "base.yaml"))
    config["paths"] = {key: str(REPO_ROOT / value) for key, value in config["paths"].items()}
    return config


@pytest.fixture(scope="module")
def data():
    rng = np.random.default_rng(42)
    X = pd.DataFrame(rng.normal(size=(N_ROWS, 6)), columns=[f"f{i}" for i in range(6)])
    X.index = X.index + 1000  # an index that is not 0..n-1, like a filtered data set
    y = pd.Series((X["f0"] + 0.5 * X["f1"] > 0).astype(int), index=X.index)
    folds = pd.Series(np.arange(N_ROWS) % 5, index=X.index)
    return X, y, folds


MODELS = {
    "LogisticRegression": LogisticRegression(max_iter=500),
    "Dummy": DummyClassifier(strategy="most_frequent"),
}


class RecordingScaler(StandardScaler):
    """Remembers the rows it was fitted on."""

    fitted_on: ClassVar[list] = []

    def fit(self, X, y=None):
        RecordingScaler.fitted_on.append(set(X.index))
        return super().fit(X, y)


def make_scaler(columns, cfg):
    return RecordingScaler().set_output(transform="pandas")


def test_one_row_per_model_and_fold(cfg, data):
    X, y, folds = data
    metrics, _ = run_cv(X, y, folds, cfg, "EXP-T", MODELS, make_preprocessor=make_scaler)
    assert len(metrics) == len(MODELS) * 5
    assert set(METRIC_NAMES) <= set(metrics.columns)
    assert (metrics["n_train"] + metrics["n_test"] == N_ROWS).all()
    assert (metrics["n_features"] == 6).all()


def test_oof_every_row_once_per_model(cfg, data):
    X, y, folds = data
    _, oof = run_cv(X, y, folds, cfg, "EXP-T", MODELS, make_preprocessor=make_scaler)
    for _, part in oof.groupby("model"):
        assert sorted(part["id"]) == sorted(X.index)
    merged = oof.set_index("id").join(folds.rename("true_fold"))
    assert (merged["fold"] == merged["true_fold"]).all()


def test_preprocessor_fitted_on_training_rows_only(cfg, data):
    X, y, folds = data
    RecordingScaler.fitted_on = []
    run_cv(X, y, folds, cfg, "EXP-T", MODELS, make_preprocessor=make_scaler)
    for fold, rows in zip(range(5), RecordingScaler.fitted_on, strict=True):
        assert rows == set(folds.index[folds != fold])


def test_features_by_fold_used(cfg, data):
    X, y, folds = data
    chosen = {f: ["f0", "f1"] if f % 2 == 0 else ["f0"] for f in range(5)}
    metrics, _ = run_cv(
        X, y, folds, cfg, "EXP-T", MODELS, features_by_fold=chosen, make_preprocessor=make_scaler
    )
    per_fold = metrics.drop_duplicates("fold").set_index("fold")["n_features"]
    assert per_fold.to_dict() == {0: 2, 1: 1, 2: 2, 3: 1, 4: 2}


def test_model_beats_dummy_on_easy_data(cfg, data):
    X, y, folds = data
    metrics, _ = run_cv(X, y, folds, cfg, "EXP-T", MODELS, make_preprocessor=make_scaler)
    summary = summarize(metrics)
    assert list(summary["model"]) == ["LogisticRegression", "Dummy"]
    auc = summary.set_index("model")["AUC_mean"]
    assert auc["LogisticRegression"] > 0.9
    assert auc["Dummy"] == pytest.approx(0.5)


def _summary(rows):
    return pd.DataFrame(rows, columns=["model", "AUC_mean", "F1_mean"])


def test_best_model_rule_and_ties():
    summary = _summary(
        [("A", 0.70, 0.60), ("B", 0.72, 0.50), ("C", 0.72, 0.55), ("Dummy", 0.9, 0.9)]
    )
    assert best_model(summary) == "C"  # highest AUC, tie broken by F1; Dummy excluded
    tie = _summary([("A", 0.70, 0.60), ("B", 0.70, 0.60)])
    assert best_model(tie) == "A"  # full tie: listed order


def test_compare_to_full_threshold():
    full = _summary([("A", 0.70, 0.60)])
    ok = compare_to_full(full, _summary([("A", 0.68, 0.585)]), "A")
    assert ok["comparable"] and ok["auc_drop"] == pytest.approx(0.02)
    too_low = compare_to_full(full, _summary([("A", 0.70, 0.57)]), "A")
    assert not too_low["comparable"]
    better = compare_to_full(full, _summary([("A", 0.75, 0.65)]), "A")
    assert better["comparable"] and better["auc_drop"] < 0


def test_fold_series_joins_on_id(cfg):
    raw = pd.DataFrame({cfg["id_column"]: [5, 0, 1977, 3]}, index=[10, 11, 12, 13])
    folds = fold_series(raw, cfg)
    assert list(folds.index) == [10, 11, 12, 13]
    assert folds.between(0, 4).all()
    with pytest.raises(ValueError, match="no fold"):
        fold_series(pd.DataFrame({cfg["id_column"]: [99999]}), cfg)
