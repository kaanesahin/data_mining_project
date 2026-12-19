"""Tests for src/evaluation/sampling.py and the train_sampler of run_cv (sampling, K2)."""

from itertools import pairwise
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from sklearn.dummy import DummyClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler

from src.evaluation.cv_runner import run_cv
from src.evaluation.sampling import (
    load_sampling_settings,
    make_sampler,
    stratified_counts,
    stratified_subsample,
    undersample_majority,
)

REPO_ROOT = Path(__file__).resolve().parents[2]
SEED = 42

pytestmark = pytest.mark.filterwarnings("ignore::RuntimeWarning")


@pytest.fixture
def y() -> pd.Series:
    """Unbalanced target (60 % class 1) with a non-default index, like a training fold."""
    values = np.r_[np.ones(600, dtype=int), np.zeros(400, dtype=int)]
    index = pd.Index(np.arange(5000, 6000))
    return pd.Series(np.random.default_rng(1).permutation(values), index=index)


@pytest.fixture
def data():
    rng = np.random.default_rng(0)
    X = pd.DataFrame(rng.normal(size=(300, 4)), columns=["a", "b", "c", "d"])
    y = pd.Series((X["a"] + 0.5 * rng.normal(size=300) > -0.3).astype(int))
    folds = pd.Series(np.arange(300) % 5)
    return X, y, folds


def scaler(columns, cfg):
    return StandardScaler().set_output(transform="pandas")


MODELS = {"LR": LogisticRegression(max_iter=500), "Dummy": DummyClassifier()}


def test_settings_file():
    settings = load_sampling_settings({"paths": {}})
    assert settings["balanced"]["method"] == "undersample"
    curve = settings["learning_curve"]
    assert curve["sizes"] == [1000, 2500, 5000, 10000]
    assert curve["models"] == ["LogisticRegression", "RandomForest", "GradientBoosting"]
    assert curve["sufficient_auc_gap"] == 0.01


def test_undersampling_gives_equal_classes_from_the_input(y):
    keep = undersample_majority(y, SEED, fold=0)
    counts = y.loc[keep].value_counts()
    assert counts[0] == counts[1] == 400
    assert keep.isin(y.index).all()
    assert y.loc[keep].eq(0).sum() == y.eq(0).sum()  # every minority child is kept


def test_same_seed_same_sample_and_folds_differ(y):
    first = undersample_majority(y, SEED, fold=0)
    assert first.equals(undersample_majority(y, SEED, fold=0))
    assert not first.equals(undersample_majority(y, SEED, fold=1))
    small = stratified_subsample(y, 100, SEED, fold=2)
    assert small.equals(stratified_subsample(y, 100, SEED, fold=2))


def test_stratified_sample_keeps_the_class_shares(y):
    for size in (10, 101, 250, 999):
        keep = stratified_subsample(y, size, SEED)
        assert len(keep) == size
        assert abs(y.loc[keep].mean() - 0.6) <= 1 / size + 1e-12
    assert stratified_counts(y, 101) == {0: 40, 1: 61}


def test_stratified_samples_are_nested(y):
    sizes = [50, 120, 300, 700, 1000]
    samples = [set(stratified_subsample(y, size, SEED, fold=3)) for size in sizes]
    for smaller, larger in pairwise(samples):
        assert smaller <= larger


def test_stratified_sample_cannot_exceed_the_fold(y):
    with pytest.raises(ValueError, match="larger than"):
        stratified_subsample(y, 1001, SEED)


def test_make_sampler_choices(y):
    assert make_sampler("none", SEED) is None
    assert make_sampler("undersample", SEED)(y, 0).equals(undersample_majority(y, SEED, 0))
    assert make_sampler("stratified", SEED, size=30)(y, 0).equals(stratified_subsample(y, 30, SEED))
    with pytest.raises(ValueError, match="needs a size"):
        make_sampler("stratified", SEED)
    with pytest.raises(ValueError, match="Unknown"):
        make_sampler("smote", SEED)


def test_without_sampler_run_cv_is_unchanged(data):
    """train_sampler=None and a sampler that keeps every row give the same result as before."""
    X, y, folds = data
    cfg = {"seed": SEED}
    before, oof_before = run_cv(X, y, folds, cfg, "E", MODELS, make_preprocessor=scaler)
    keep_all, oof_all = run_cv(
        X,
        y,
        folds,
        cfg,
        "E",
        MODELS,
        make_preprocessor=scaler,
        train_sampler=lambda y_train, fold: y_train.index,
    )
    pd.testing.assert_frame_equal(before, keep_all)
    pd.testing.assert_frame_equal(oof_before, oof_all)


def test_sampling_never_touches_the_test_fold(data):
    X, y, folds = data
    cfg = {"seed": SEED}
    seen = []

    def sampler(y_train, fold):
        seen.append((fold, set(y_train.index)))
        return undersample_majority(y_train, SEED, fold)

    metrics, oof = run_cv(
        X, y, folds, cfg, "E", MODELS, make_preprocessor=scaler, train_sampler=sampler
    )
    for fold, train_rows in seen:
        assert not train_rows & set(folds.index[folds == fold])  # sampler sees training rows only
    assert len(oof) == len(MODELS) * len(X)  # every test row is predicted, nothing dropped
    test_sizes = metrics.groupby("fold")["n_test"].first()
    assert test_sizes.tolist() == folds.value_counts().sort_index().tolist()
    minority = [min(np.bincount(y.loc[list(rows)])) for _, rows in seen]
    assert metrics.groupby("fold")["n_train"].first().tolist() == [2 * n for n in minority]


def test_sampler_outside_the_training_fold_is_refused(data):
    X, y, folds = data
    with pytest.raises(ValueError, match="outside the training fold"):
        run_cv(
            X,
            y,
            folds,
            {"seed": SEED},
            "E",
            MODELS,
            make_preprocessor=scaler,
            train_sampler=lambda y_train, fold: X.index,
        )
