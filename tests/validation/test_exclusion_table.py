"""Validation tests on the real exclusion table and raw data: 23 excluded, 132 valid features."""

from pathlib import Path

import pandas as pd
import pytest

from scripts.leakage_scan import scan_leakage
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


def test_table_has_23_rows_and_132_valid_features(cfg, raw):
    assert len(load_exclusion_table(cfg)) == 23
    assert len(valid_feature_columns(raw, cfg)) == 132


def test_category_counts(cfg):
    counts = dict(zip(exclusion_summary(cfg)["category"], exclusion_summary(cfg)["n_columns"]))
    assert counts == {
        "administrative": 3,
        "duplicate": 18,
        "identifier": 1,
        "target": 1,
    }


def test_target_and_id_excluded(cfg):
    assert {"flourishing_all4", "child_id"} <= set(excluded_columns(cfg))


def test_columns_named_in_project_description_are_not_features(cfg, raw):
    """The five flourishing items are not in this file; the three survey columns are excluded."""
    named = {"K6Q71_R", "K7Q84_R", "K7Q85_R", "K7Q82_R", "K7Q83_R", "FWC", "STRATUM", "FIPSST"}
    assert not named & set(valid_feature_columns(raw, cfg))


def test_no_feature_value_determines_the_target(cfg, raw):
    """Same rule as scripts/leakage_scan.py: no value seen 30 times or more has only one class."""
    scan = scan_leakage(raw[[*valid_feature_columns(raw, cfg), cfg["target"]]], cfg, 30)
    assert scan.empty, scan.to_string()


def test_duplicates_are_exact_copies_and_none_is_left(cfg, raw):
    table = load_exclusion_table(cfg).set_index("column")
    valid = raw[valid_feature_columns(raw, cfg)]
    for column, reason in table.loc[table["category"] == "duplicate", "reason"].items():
        twin = reason.removeprefix("Identical to ").split(" ")[0]
        assert twin in valid.columns, f"{column}: {twin} must stay as a feature"
        assert raw[column].equals(raw[twin]), f"{column} is not identical to {twin}"
    assert not valid.T.duplicated().any()


def test_every_excluded_column_exists_in_raw(cfg, raw):
    assert set(excluded_columns(cfg)) <= set(raw.columns)


def test_table_sorted_by_category_then_column(cfg):
    table = load_exclusion_table(cfg)
    expected = table.sort_values(["category", "column"], kind="stable").reset_index(drop=True)
    pd.testing.assert_frame_equal(table, expected)


def test_split_shapes_and_target_counts(cfg, raw):
    X, y = split_features_target(raw, cfg)
    assert X.shape == (32934, 132)
    assert y.value_counts().to_dict() == {1: 18990, 0: 13944}


def test_split_works_on_code_mapped_data(cfg, raw):
    X_raw, _ = split_features_target(raw, cfg)
    X_mapped, _ = split_features_target(map_special_codes(raw, cfg), cfg)
    assert list(X_mapped.columns) == list(X_raw.columns)
