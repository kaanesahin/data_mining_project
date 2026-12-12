"""Unit tests for src/common/exclusion.py on a small synthetic table (no real data)."""

import copy
from pathlib import Path

import pandas as pd
import pytest

from src.common.codes import map_special_codes
from src.common.exclusion import (
    excluded_columns,
    exclusion_summary,
    load_exclusion_table,
    split_features_target,
    valid_feature_columns,
)
from src.common.io import load_config

REPO_ROOT = Path(__file__).resolve().parents[2]
HEADER = "column,category,reason,source\n"


@pytest.fixture
def base_cfg() -> dict:
    return load_config(str(REPO_ROOT / "configs" / "shared" / "base.yaml"))


def _table_text(cfg: dict) -> str:
    """A valid table excluding the target, the id and one leaky column."""
    return (
        HEADER
        + f"{cfg['id_column']},identifier,Row id.,test\n"
        + "LEAK,leakage,Leaks the target.,test\n"
        + f"{cfg['target']},target,Target.,test\n"
    )


def _cfg_with_table(base_cfg: dict, tmp_path: Path, text: str, bom: bool = False) -> dict:
    path = tmp_path / "exclusion_table.csv"
    path.write_bytes(("﻿" if bom else "").encode("utf-8") + text.encode("utf-8"))
    cfg = copy.deepcopy(base_cfg)
    cfg["paths"] = {"exclusion_table": str(path)}
    return cfg


@pytest.fixture
def cfg(base_cfg, tmp_path) -> dict:
    return _cfg_with_table(base_cfg, tmp_path, _table_text(base_cfg))


@pytest.fixture
def frame(base_cfg) -> pd.DataFrame:
    return pd.DataFrame(
        {
            "B": [1, 90, 3],
            base_cfg["id_column"]: [10, 11, 12],
            "LEAK": [3, 4, 1],
            "A": [9999, 2, 1],
            base_cfg["target"]: [0, 1, 0],
            "C": [5, 6, 95],
        }
    )


def test_valid_table_loads(cfg):
    table = load_exclusion_table(cfg)
    assert list(table.columns) == ["column", "category", "reason", "source"]
    assert excluded_columns(cfg) == [cfg["id_column"], "LEAK", cfg["target"]]


def test_table_with_bom_loads(base_cfg, tmp_path):
    cfg = _cfg_with_table(base_cfg, tmp_path, _table_text(base_cfg), bom=True)
    assert "LEAK" in excluded_columns(cfg)


def test_duplicate_column_rejected(base_cfg, tmp_path):
    text = _table_text(base_cfg) + "LEAK,leakage,Again.,test\n"
    with pytest.raises(ValueError, match="more than once"):
        load_exclusion_table(_cfg_with_table(base_cfg, tmp_path, text))


def test_empty_reason_rejected(base_cfg, tmp_path):
    text = _table_text(base_cfg) + "D,administrative,,test\n"
    with pytest.raises(ValueError, match="empty cells"):
        load_exclusion_table(_cfg_with_table(base_cfg, tmp_path, text))


def test_empty_category_rejected(base_cfg, tmp_path):
    text = _table_text(base_cfg) + "D, ,Some reason.,test\n"
    with pytest.raises(ValueError, match="empty cells"):
        load_exclusion_table(_cfg_with_table(base_cfg, tmp_path, text))


def test_unknown_category_rejected(base_cfg, tmp_path):
    text = _table_text(base_cfg) + "D,weights,Survey weight.,test\n"
    with pytest.raises(ValueError, match="unknown category"):
        load_exclusion_table(_cfg_with_table(base_cfg, tmp_path, text))


def test_missing_required_column_rejected(base_cfg, tmp_path):
    text = "column,category,reason\n" + "LEAK,leakage,Leaks.\n"
    with pytest.raises(ValueError, match="missing required column"):
        load_exclusion_table(_cfg_with_table(base_cfg, tmp_path, text))


def test_table_must_exclude_target_and_id(base_cfg, tmp_path):
    text = HEADER + f"{base_cfg['id_column']},identifier,Row id.,test\n"
    with pytest.raises(ValueError, match="must exclude the target"):
        load_exclusion_table(_cfg_with_table(base_cfg, tmp_path, text))


def test_valid_feature_columns_keep_original_order(cfg, frame):
    assert valid_feature_columns(frame, cfg) == ["B", "A", "C"]


def test_missing_excluded_column_in_data_rejected(cfg, frame):
    with pytest.raises(ValueError, match="not found in the data"):
        valid_feature_columns(frame.drop(columns=["LEAK"]), cfg)


def test_split_never_puts_target_or_id_in_x(cfg, frame):
    X, y = split_features_target(frame, cfg)
    assert cfg["target"] not in X.columns
    assert cfg["id_column"] not in X.columns
    assert "LEAK" not in X.columns
    pd.testing.assert_series_equal(y, frame[cfg["target"]])


def test_split_does_not_mutate_input(cfg, frame):
    before = frame.copy(deep=True)
    X, _ = split_features_target(frame, cfg)
    X.iloc[0, 0] = -999
    pd.testing.assert_frame_equal(frame, before)


def test_split_works_on_code_mapped_frame(cfg, frame):
    X_raw, _ = split_features_target(frame, cfg)
    X_mapped, _ = split_features_target(map_special_codes(frame, cfg), cfg)
    assert list(X_mapped.columns) == list(X_raw.columns)
    assert X_mapped.shape == X_raw.shape


def test_exclusion_summary_counts_per_category(cfg):
    summary = exclusion_summary(cfg)
    assert summary.to_dict("records") == [
        {"category": "identifier", "n_columns": 1},
        {"category": "leakage", "n_columns": 1},
        {"category": "target", "n_columns": 1},
    ]
