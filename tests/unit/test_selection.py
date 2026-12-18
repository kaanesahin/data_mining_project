"""Unit tests for src/rq1/selection.py (TU-07, TU-08); synthetic data only."""

import copy
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from sklearn.preprocessing import StandardScaler

from src.common.io import load_config
from src.rq1.selection import (
    LOG_COLUMNS,
    TECHNIQUES,
    discrete_features,
    features_by_fold,
    load_rq1_settings,
    mi_scores,
    run_selection,
    select_features,
    top_k,
    write_selection_log,
)

REPO_ROOT = Path(__file__).resolve().parents[2]
N_ROWS, N_NOISE = 300, 12
INFORMATIVE = ["signal_a", "signal_b"]


@pytest.fixture(scope="module")
def cfg() -> dict:
    config = load_config(str(REPO_ROOT / "configs" / "shared" / "base.yaml"))
    config["paths"] = {key: str(REPO_ROOT / value) for key, value in config["paths"].items()}
    config["paths"]["rq1_config"] = str(REPO_ROOT / "configs" / "rq1" / "rq1.yaml")
    return config


@pytest.fixture(scope="module")
def settings(cfg) -> dict:
    small = copy.deepcopy(load_rq1_settings(cfg))
    small["rf"]["n_estimators"] = 50  # keep the tests fast; the real run uses rq1.yaml
    small["k_values"] = [2, 5]
    return small


@pytest.fixture(scope="module")
def data() -> tuple[pd.DataFrame, pd.Series]:
    """Two strong signals plus noise; the target depends only on the signals."""
    rng = np.random.default_rng(42)
    signal = rng.normal(size=(N_ROWS, 2))
    y = pd.Series((signal[:, 0] + signal[:, 1] > 0).astype(int), name="target")
    noise = rng.normal(size=(N_ROWS, N_NOISE))
    X = pd.DataFrame(
        np.column_stack([noise[:, :5], signal[:, 0], noise[:, 5:], signal[:, 1]]),
        columns=[f"noise_{i}" for i in range(5)]
        + ["signal_a"]
        + [f"noise_{i}" for i in range(5, N_NOISE)]
        + ["signal_b"],
    )
    return X, y


def scaler(columns, cfg):
    """Stand-in preprocessor: feature_types.csv is not needed for these tests."""
    return StandardScaler().set_output(transform="pandas")


def test_settings_from_rq1_yaml(cfg):
    settings = load_rq1_settings(cfg)
    assert settings["techniques"] == list(TECHNIQUES)
    assert settings["k_values"] == [10, 25, 50, 100]
    assert settings["rf"]["n_estimators"] == 500
    assert settings["consensus"]["min_folds"] == 3
    assert settings["mi"]["discrete"] == "all"


def test_discrete_features_follow_the_switch(cfg):
    """feature_types.csv (data version 2): 121 categorical and 11 continuous features."""
    settings = load_rq1_settings(cfg)
    assert len(discrete_features(cfg, settings)) == 132
    categorical = {**settings, "mi": {"discrete": "categorical"}}
    assert len(discrete_features(cfg, categorical)) == 121
    assert discrete_features(cfg, {**settings, "mi": {"discrete": "none"}}) is None


def test_discrete_features_reject_an_unknown_choice(cfg, settings):
    with pytest.raises(ValueError, match="mi.discrete"):
        discrete_features(cfg, {**settings, "mi": {"discrete": "some"}})


def test_mi_discrete_feature_is_scored(data):
    """A two-valued copy of the target is a perfect discrete predictor."""
    X, y = data
    X = X.assign(copy_of_y=y.to_numpy() * 2.0 - 1.0)
    scores = mi_scores(X, y, seed=42, discrete=["copy_of_y"])
    assert scores.idxmax() == "copy_of_y"
    assert scores["copy_of_y"] == pytest.approx(
        mi_scores(X[["copy_of_y"]], y, 42, ["copy_of_y"]).iloc[0]
    )


@pytest.mark.parametrize("technique", TECHNIQUES)
def test_exactly_k_features_and_signals_first(data, settings, technique):
    X, y = data
    out = select_features(X, y, technique, [2, 5], settings, seed=42)
    for k in (2, 5):
        part = out[out["k"] == k]
        assert len(part) == k
        assert part["rank"].tolist() == list(range(1, k + 1))
        assert part["feature"].is_unique
    assert set(out.loc[out["k"] == 2, "feature"]) == set(INFORMATIVE)


@pytest.mark.parametrize("technique", TECHNIQUES)
def test_same_input_same_output(data, settings, technique):
    X, y = data
    first = select_features(X, y, technique, [5], settings, seed=42)
    second = select_features(X, y, technique, [5], settings, seed=42)
    pd.testing.assert_frame_equal(first, second)


@pytest.mark.parametrize("bad_k", [0, -3, 15, 100])
def test_bad_k_rejected(data, settings, bad_k):
    X, y = data
    with pytest.raises(ValueError, match="k"):
        select_features(X, y, "mi", [bad_k], settings, seed=42)


def test_unknown_technique_rejected(data, settings):
    X, y = data
    with pytest.raises(ValueError, match="Unknown technique"):
        select_features(X, y, "chi2", [2], settings, seed=42)


def test_top_k_ties_keep_column_order():
    scores = pd.Series([0.5, 0.9, 0.5, 0.5], index=["a", "b", "c", "d"])
    assert top_k(scores, 3)["feature"].tolist() == ["b", "a", "c"]


def test_run_selection_log_shape_and_columns(data, settings, cfg):
    X, y = data
    folds = pd.Series(np.arange(N_ROWS) % 5, index=X.index)
    log = run_selection(X, y, folds, cfg, "EXP-TEST", settings, make_preprocessor=scaler)
    assert list(log.columns) == LOG_COLUMNS
    assert len(log) == 5 * len(TECHNIQUES) * (2 + 5)
    assert (log["exp_id"] == "EXP-TEST").all()
    by_fold = features_by_fold(log, "rf", 2)
    assert sorted(by_fold) == [0, 1, 2, 3, 4]
    assert all(len(features) == 2 for features in by_fold.values())


def test_run_selection_reads_discrete_features_by_default(data, settings, cfg, monkeypatch):
    """Without ``discrete`` every caller (also Extension 1) gets the list of rq1.yaml
    ``mi.discrete``, exactly as EXP-RQ1-SEL-01."""
    from src.rq1 import selection

    seen = []

    def fake_mi(X, y, seed, discrete=None):
        seen.append(discrete)
        return pd.Series(np.arange(X.shape[1], dtype=float), index=X.columns)

    monkeypatch.setattr(selection, "mi_scores", fake_mi)
    X, y = data
    folds = pd.Series(np.arange(N_ROWS) % 5, index=X.index)
    only_mi = {**settings, "techniques": ["mi"]}
    run_selection(X, y, folds, cfg, "EXP-TEST", only_mi, make_preprocessor=scaler)
    assert len(seen) == 5
    assert all(found == discrete_features(cfg, only_mi) for found in seen)
    assert len(seen[0]) == 132


def test_selection_ignores_test_rows(data, settings, cfg):
    """A column equal to y only in fold 0's rows must not be picked when fold 0 is the test fold."""
    X, y = data
    folds = pd.Series(np.arange(N_ROWS) % 5, index=X.index)
    leaky = X.copy()
    rng = np.random.default_rng(7)
    leaky["leak"] = np.where(folds == 0, y * 10.0, rng.normal(size=N_ROWS))
    log = run_selection(leaky, y, folds, cfg, "EXP-TEST", settings, make_preprocessor=scaler)
    fold0 = log[(log["fold"] == 0) & (log["k"] == 2)]
    assert "leak" not in set(fold0["feature"])


def test_write_selection_log(data, settings, cfg, tmp_path):
    X, y = data
    folds = pd.Series(np.arange(N_ROWS) % 5, index=X.index)
    log = run_selection(X, y, folds, cfg, "EXP-TEST", settings, make_preprocessor=scaler)
    out_cfg = copy.deepcopy(cfg)
    out_cfg["paths"]["results_raw"] = str(tmp_path)
    path = write_selection_log(log, out_cfg)
    assert path.name == "selection_log.csv"
    assert pd.read_csv(path).shape == log.shape
