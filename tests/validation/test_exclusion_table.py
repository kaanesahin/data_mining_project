"""Validation tests on the real exclusion table and raw data: 33 excluded, 778 valid features."""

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


def test_table_has_33_rows_and_778_valid_features(cfg, raw):
    assert len(load_exclusion_table(cfg)) == 33
    assert len(valid_feature_columns(raw, cfg)) == 778


def test_category_counts(cfg):
    counts = dict(zip(exclusion_summary(cfg)["category"], exclusion_summary(cfg)["n_columns"]))
    assert counts == {
        "administrative": 4,
        "identifier": 1,
        "leakage": 1,
        "target": 1,
        "target_derived": 26,
    }


def test_target_id_and_leaky_column_excluded(cfg):
    excluded = set(excluded_columns(cfg))
    assert {"flourishing_all4", "child_id", "ASDDrType_23"} <= excluded


def test_columns_named_in_project_description_excluded(cfg):
    named = {"K6Q71_R", "K7Q84_R", "K7Q85_R", "K7Q82_R", "K7Q83_R", "FWC", "STRATUM", "FIPSST"}
    assert named <= set(excluded_columns(cfg))


def test_every_leakage_scan_column_excluded(cfg):
    scan = pd.read_csv(cfg["paths"]["leakage_scan"], encoding="utf-8-sig")
    assert set(scan["column"]) <= set(excluded_columns(cfg))


def test_every_excluded_column_exists_in_raw(cfg, raw):
    assert set(excluded_columns(cfg)) <= set(raw.columns)


def test_table_sorted_by_category_then_column(cfg):
    table = load_exclusion_table(cfg)
    expected = table.sort_values(["category", "column"], kind="stable").reset_index(drop=True)
    pd.testing.assert_frame_equal(table, expected)


def test_split_shapes_and_target_counts(cfg, raw):
    X, y = split_features_target(raw, cfg)
    assert X.shape == (1978, 778)
    assert y.value_counts().to_dict() == {0: 1064, 1: 914}


def test_split_works_on_code_mapped_data(cfg, raw):
    X_raw, _ = split_features_target(raw, cfg)
    X_mapped, _ = split_features_target(map_special_codes(raw, cfg), cfg)
    assert list(X_mapped.columns) == list(X_raw.columns)
