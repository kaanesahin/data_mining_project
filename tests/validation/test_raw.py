"""Validation tests on the real raw CSV: shape, SHA256, target, id and special-code mapping."""

from pathlib import Path

import pandas as pd
import pytest

from src.common.codes import count_special_codes, map_special_codes
from src.common.exclusion import split_features_target
from src.common.io import expected_sha256, file_sha256, load_config, load_raw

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


def test_load_raw_shape_and_sha256_verified(cfg, raw):
    assert raw.shape == (32934, 155)
    recorded = expected_sha256(cfg["paths"]["dataset_version"])
    assert recorded is not None, "dataset_version.md must record a SHA256"
    assert file_sha256(cfg["paths"]["raw_csv"]) == recorded


def test_target_counts(cfg, raw):
    counts = raw[cfg["target"]].value_counts().to_dict()
    assert counts == {1: 18990, 0: 13944}


def test_child_id_unique(cfg, raw):
    assert raw[cfg["id_column"]].is_unique


def test_no_special_codes_left_after_mapping(cfg, raw):
    mapped = map_special_codes(raw, cfg)
    assert count_special_codes(mapped, cfg).empty
    codes = cfg["special_codes"]
    all_codes = codes["not_applicable"] + codes["true_missing"]
    exempt = codes["exempt_columns"]
    ordinary = mapped.drop(columns=[cfg["target"], cfg["id_column"], *exempt])
    assert not ordinary.isin(all_codes).any().any()
    non_exempt_codes = [code for code in all_codes if code not in codes["exempt_codes"]]
    assert not mapped[exempt].isin(non_exempt_codes).any().any()


def test_no_exempt_column_is_needed(cfg, raw):
    """Real answers end far below the smallest code (90), so a code is never a real value."""
    codes = cfg["special_codes"]
    assert codes["exempt_columns"] == []
    features = split_features_target(raw, cfg)[0]
    answers = features.where(~features.isin(codes["not_applicable"] + codes["true_missing"]))
    assert answers.max().max() < min(codes["not_applicable"])


def test_codes_found_in_the_features(cfg, raw):
    counts = count_special_codes(split_features_target(raw, cfg)[0], cfg)
    assert counts.groupby("code")["count"].sum().to_dict() == {95: 40760, 96: 31242, 99: 40905}
    assert set(counts.loc[counts["code"] == 96, "column"]) == {"ASDDrType_23"}


def test_mapping_does_not_change_loaded_frame(cfg, raw):
    before = raw.copy(deep=True)
    map_special_codes(raw, cfg)
    pd.testing.assert_frame_equal(raw, before)
