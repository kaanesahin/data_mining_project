"""Validation tests on the frozen data/metadata/folds.csv (TU-04 on the real data)."""

from pathlib import Path

import pandas as pd
import pytest

from src.common.folds import fold_summary, load_folds, make_folds
from src.common.io import load_config, load_raw

REPO_ROOT = Path(__file__).resolve().parents[2]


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
def folds(cfg) -> pd.DataFrame:
    return load_folds(cfg)


def test_folds_cover_every_child_once(cfg, raw, folds):
    assert len(folds) == 32934
    assert sorted(folds[cfg["id_column"]]) == sorted(raw[cfg["id_column"]])
    assert sorted(folds["fold"].unique()) == [0, 1, 2, 3, 4]


def test_frozen_file_matches_regeneration(cfg, raw, folds):
    pd.testing.assert_frame_equal(make_folds(raw, cfg), folds)


def test_fold_class_balance(cfg, raw, folds):
    summary = fold_summary(folds, raw, cfg)
    assert ((summary["positive_rate"] - 0.5766).abs() <= 0.001).all()
    assert sorted(summary["n"]) == [6586, 6587, 6587, 6587, 6587]


def test_folds_file_uses_lf_line_endings(cfg):
    assert b"\r" not in Path(cfg["paths"]["folds"]).read_bytes()
