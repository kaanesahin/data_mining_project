"""Unit tests for src/common/preprocess.py on small hand-made data (TU-01, TU-02)."""

import copy
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from sklearn.base import clone
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline

from src.common.io import load_config
from src.common.preprocess import (
    ApplicableValueImputer,
    build_preprocessor,
    load_feature_types,
    preprocessor_for,
    text_columns_to_numeric,
)

REPO_ROOT = Path(__file__).resolve().parents[2]
NAN = np.nan


@pytest.fixture
def cfg() -> dict:
    return load_config(str(REPO_ROOT / "configs" / "shared" / "base.yaml"))


@pytest.fixture
def frame() -> pd.DataFrame:
    """-1 is the most common value everywhere, so ignoring it must matter."""
    return pd.DataFrame(
        {
            "months": [-1.0, -1.0, -1.0, 4.0, 6.0, 20.0, NAN],
            "answer": [-1.0, -1.0, -1.0, 2.0, 2.0, 1.0, NAN],
        }
    )


def _types_cfg(cfg: dict, tmp_path: Path, text: str) -> dict:
    path = tmp_path / "feature_types.csv"
    path.write_text(text, encoding="utf-8-sig")
    config = copy.deepcopy(cfg)
    config["paths"]["feature_types"] = str(path)
    return config


def test_median_ignores_not_applicable(frame):
    imputer = ApplicableValueImputer("median", -1).fit(frame[["months"]])
    assert imputer.statistics_["months"] == 6.0
    assert imputer.transform(frame[["months"]])["months"].tolist()[-1] == 6.0


def test_most_frequent_ignores_not_applicable(frame):
    imputer = ApplicableValueImputer("most_frequent", -1).fit(frame[["answer"]])
    assert imputer.statistics_["answer"] == 2.0


def test_not_applicable_cells_are_kept(frame):
    out = ApplicableValueImputer("median", -1).fit_transform(frame)
    assert (out.iloc[:3] == -1).all().all()


def test_column_without_real_answers_gets_not_applicable():
    data = pd.DataFrame({"a": [-1.0, NAN, -1.0], "b": [NAN, NAN, NAN]})
    for strategy in ("median", "most_frequent"):
        out = ApplicableValueImputer(strategy, -1).fit_transform(data)
        assert (out == -1).all().all()


def test_unknown_strategy_rejected(frame):
    with pytest.raises(ValueError, match="strategy"):
        ApplicableValueImputer("mean", -1).fit(frame)


def test_text_column_becomes_numeric(cfg):
    data = pd.DataFrame({"t": ["2", " ", "90", "1"], "n": [1, 2, 3, 4]})
    out = text_columns_to_numeric(data, cfg)
    assert out["t"].tolist()[0] == 2
    assert np.isnan(out["t"][1])
    assert out["t"].tolist()[2:] == [90, 1]
    assert data["t"].tolist() == ["2", " ", "90", "1"]


def test_text_column_with_words_rejected(cfg):
    with pytest.raises(ValueError, match="non-numeric values"):
        text_columns_to_numeric(pd.DataFrame({"t": ["1", "yes"]}), cfg)


def test_preprocessor_fills_scales_and_keeps_names(cfg, frame):
    out = build_preprocessor(["months"], ["answer"], cfg).fit_transform(frame)
    assert list(out.columns) == ["months", "answer"]
    assert not out.isna().any().any()
    np.testing.assert_allclose(out.mean(), 0, atol=1e-12)
    np.testing.assert_allclose(out.std(ddof=0), 1)


def test_one_column_type_is_enough(cfg, frame):
    out = build_preprocessor([], ["answer", "months"], cfg).fit_transform(frame)
    assert list(out.columns) == ["answer", "months"]


def test_column_under_both_types_rejected(cfg):
    with pytest.raises(ValueError, match="both continuous and categorical"):
        build_preprocessor(["a"], ["a"], cfg)


def test_works_inside_a_cloned_model_pipeline(cfg, frame):
    y = [0, 1, 0, 1, 0, 1, 0]
    model = Pipeline(
        [
            ("prep", build_preprocessor(["months"], ["answer"], cfg)),
            ("model", LogisticRegression()),
        ]
    )
    assert clone(model).fit(frame, y).predict_proba(frame).shape == (7, 2)


def test_types_file_drives_the_preprocessor(cfg, frame, tmp_path):
    text = (
        "column,type,reason\nmonths,continuous,age\nanswer,categorical,code\nextra,categorical,x\n"
    )
    config = _types_cfg(cfg, tmp_path, text)
    prep = preprocessor_for(["answer", "months"], config).fit(frame)
    assert list(prep.transformers_[0][2]) == ["months"]
    assert list(prep.transformers_[1][2]) == ["answer"]


def test_feature_without_type_rejected(cfg, tmp_path):
    config = _types_cfg(cfg, tmp_path, "column,type,reason\na,continuous,x\n")
    with pytest.raises(ValueError, match="No type"):
        preprocessor_for(["a", "b"], config)


@pytest.mark.parametrize(
    ("text", "message"),
    [
        ("column,type\na,continuous\n", "missing required"),
        ("column,type,reason\na,continuous,\n", "empty cells"),
        ("column,type,reason\na,continuous,x\na,categorical,y\n", "more than once"),
        ("column,type,reason\na,ordinal,x\n", "unknown type"),
    ],
)
def test_bad_types_file_rejected(cfg, tmp_path, text, message):
    with pytest.raises(ValueError, match=message):
        load_feature_types(_types_cfg(cfg, tmp_path, text))
