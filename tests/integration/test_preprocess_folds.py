"""Integration test: preprocessing on the real data and the frozen folds (TI-01).

The leak check does not depend on which columns are called continuous, so a simple rule in this
file stands in for feature_types.csv and the test can run before that file exists.
"""

from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from src.common.folds import load_folds
from src.common.io import load_config, load_raw
from src.common.preprocess import build_preprocessor, prepare_features

REPO_ROOT = Path(__file__).resolve().parents[2]
MANY_VALUES = 10


@pytest.fixture(scope="module")
def cfg() -> dict:
    """Real config with paths made absolute, so the tests do not depend on the working folder."""
    config = load_config(str(REPO_ROOT / "configs" / "shared" / "base.yaml"))
    config["paths"] = {key: str(REPO_ROOT / value) for key, value in config["paths"].items()}
    return config


@pytest.fixture(scope="module")
def raw(cfg) -> pd.DataFrame:
    return load_raw(cfg)


@pytest.fixture(scope="module")
def X(cfg, raw) -> pd.DataFrame:
    return prepare_features(raw, cfg)[0]


@pytest.fixture(scope="module")
def fold(cfg, raw) -> pd.Series:
    """Fold number of every row of the raw data, joined on child_id."""
    table = load_folds(cfg).set_index(cfg["id_column"])["fold"]
    return raw[cfg["id_column"]].map(table)


@pytest.fixture(scope="module")
def types(cfg, X) -> tuple[list[str], list[str]]:
    real = X.where(X != cfg["special_codes"]["not_applicable_value"])
    many = real.nunique() > MANY_VALUES
    return X.columns[many].tolist(), X.columns[~many].tolist()


def _statistics(prep) -> pd.Series:
    """All learned fill values and scaling parameters of a fitted preprocessor."""
    parts = []
    for name in ("continuous", "categorical"):
        steps = prep.named_transformers_[name].named_steps
        parts += [steps["impute"].statistics_]
        parts += [pd.Series(steps["scale"].mean_), pd.Series(steps["scale"].scale_)]
    return pd.concat(parts, ignore_index=True)


def test_features_are_numeric_and_complete(cfg, X):
    assert X.shape == (1978, 778)
    assert all(pd.api.types.is_numeric_dtype(X[col]) for col in X.columns)
    text_source = X["nomObesity6to17_23"]
    assert (text_source == cfg["special_codes"]["not_applicable_value"]).sum() == 542
    assert text_source.isna().sum() == 74


@pytest.mark.parametrize("number", range(5))
def test_medians_come_from_training_rows_only(cfg, X, fold, types, number):
    train = X[fold != number]
    prep = build_preprocessor(*types, cfg).fit(train)
    learned = prep.named_transformers_["continuous"].named_steps["impute"].statistics_
    real = train[types[0]].where(train[types[0]] != cfg["special_codes"]["not_applicable_value"])
    pd.testing.assert_series_equal(learned, real.median(), check_names=False)


def test_changing_test_rows_does_not_change_training_features(cfg, raw, X, fold):
    """prepare_features runs once on all rows, so test rows must not influence training rows."""
    features = raw.drop(columns=[cfg["target"], cfg["id_column"]]).select_dtypes("number").columns
    changed = raw.copy()
    changed[features] = changed[features].astype(float)
    changed.loc[fold == 0, features] = 12345.0
    result = prepare_features(changed, cfg)[0]
    assert (result.loc[fold == 0, "HEIGHT"] == 12345.0).all()
    training = fold != 0
    pd.testing.assert_frame_equal(result[training], X[training], check_dtype=False)


def test_transform_does_not_relearn(cfg, X, fold, types):
    prep = build_preprocessor(*types, cfg).fit(X[fold != 0])
    before = _statistics(prep)
    prep.transform(X[fold == 0] * 0 + 12345.0)
    pd.testing.assert_series_equal(_statistics(prep), before)


@pytest.mark.parametrize("number", range(5))
def test_transformed_folds_have_no_missing_values(cfg, X, fold, types, number):
    prep = build_preprocessor(*types, cfg).fit(X[fold != number])
    out = prep.transform(X[fold == number])
    assert out.shape == (int((fold == number).sum()), 778)
    assert np.isfinite(out.to_numpy()).all()
