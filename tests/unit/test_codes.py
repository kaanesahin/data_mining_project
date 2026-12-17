"""Unit tests for src/common/codes.py on a small hand-made DataFrame."""

from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from src.common.codes import count_special_codes, map_special_codes
from src.common.io import load_config

REPO_ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture
def cfg() -> dict:
    return load_config(str(REPO_ROOT / "configs" / "shared" / "base.yaml"))


@pytest.fixture
def frame(cfg) -> pd.DataFrame:
    return pd.DataFrame(
        {
            cfg["id_column"]: [90, 99, 2, 9999, 4],
            cfg["target"]: [0, 1, 99, 0, 1],
            "na_codes": [90, 95, 96, 1, 2],
            "missing_codes": [99, 995, 996, 999, 9990],
            "mixed": [9999, 1, 2, 5, 90],
            "floats": [90.0, 9999.0, np.nan, 1.5, 96.0],
            "text": ["90", "1", " ", "2", "1"],
        }
    )


def test_not_applicable_codes_become_minus_one(cfg, frame):
    out = map_special_codes(frame, cfg)
    assert out["na_codes"].tolist()[:3] == [-1, -1, -1]


def test_true_missing_codes_become_nan(cfg, frame):
    out = map_special_codes(frame, cfg)
    assert out["missing_codes"].isna().all()
    assert np.isnan(out.loc[0, "mixed"])


def test_float_codes_mapped_and_existing_nan_kept(cfg, frame):
    out = map_special_codes(frame, cfg)
    floats = out["floats"]
    assert floats[0] == -1
    assert np.isnan(floats[1])
    assert np.isnan(floats[2])
    assert floats[3] == 1.5
    assert floats[4] == -1


def test_normal_values_unchanged(cfg, frame):
    out = map_special_codes(frame, cfg)
    assert out["na_codes"].tolist()[3:] == [1, 2]
    assert out["mixed"].tolist()[1:4] == [1, 2, 5]
    assert out.loc[4, "mixed"] == -1


def test_target_and_id_columns_untouched(cfg, frame):
    out = map_special_codes(frame, cfg)
    for col in (cfg["id_column"], cfg["target"]):
        pd.testing.assert_series_equal(out[col], frame[col])


def test_non_numeric_column_unchanged(cfg, frame):
    out = map_special_codes(frame, cfg)
    pd.testing.assert_series_equal(out["text"], frame["text"])


def test_input_frame_not_modified(cfg, frame):
    before = frame.copy(deep=True)
    map_special_codes(frame, cfg)
    pd.testing.assert_frame_equal(frame, before)


def test_count_special_codes_counts_and_kinds(cfg, frame):
    na, tm = "not_applicable", "true_missing"
    rows = [
        ("floats", 90, na, 1),
        ("floats", 96, na, 1),
        ("floats", 9999, tm, 1),
        ("missing_codes", 99, tm, 1),
        ("missing_codes", 995, tm, 1),
        ("missing_codes", 996, tm, 1),
        ("missing_codes", 999, tm, 1),
        ("missing_codes", 9990, tm, 1),
        ("mixed", 90, na, 1),
        ("mixed", 9999, tm, 1),
        ("na_codes", 90, na, 1),
        ("na_codes", 95, na, 1),
        ("na_codes", 96, na, 1),
    ]
    expected = pd.DataFrame(rows, columns=["column", "code", "kind", "count"])
    result = count_special_codes(frame, cfg)
    pd.testing.assert_frame_equal(result, expected)


def test_count_special_codes_empty_after_mapping(cfg, frame):
    result = count_special_codes(map_special_codes(frame, cfg), cfg)
    assert result.empty
    assert list(result.columns) == ["column", "code", "kind", "count"]


@pytest.fixture
def exempt_cfg(cfg) -> dict:
    """Configuration with one exempt column; the current data set itself needs none."""
    return {**cfg, "special_codes": {**cfg["special_codes"], "exempt_columns": ["measure"]}}


@pytest.fixture
def exempt_frame(cfg) -> pd.DataFrame:
    """One exempt column and one ordinary column holding the same values."""
    values = [90, 95, 96, 99, 9999, 150]
    return pd.DataFrame(
        {
            cfg["id_column"]: [0, 1, 2, 3, 4, 5],
            cfg["target"]: [0, 1, 0, 1, 0, 1],
            "measure": values,
            "ordinary": values,
        }
    )


def test_exempt_column_keeps_real_values(exempt_cfg, exempt_frame):
    out = map_special_codes(exempt_frame, exempt_cfg)
    assert out["measure"].tolist()[:4] == [90, 95, 96, 99]
    assert np.isnan(out.loc[4, "measure"])
    assert out.loc[5, "measure"] == 150
    assert out["ordinary"].tolist()[:3] == [-1, -1, -1]
    assert out["ordinary"].isna().tolist() == [False, False, False, True, True, False]


def test_count_special_codes_skips_exempt_codes(exempt_cfg, exempt_frame):
    na, tm = "not_applicable", "true_missing"
    rows = [
        ("measure", 9999, tm, 1),
        ("ordinary", 90, na, 1),
        ("ordinary", 95, na, 1),
        ("ordinary", 96, na, 1),
        ("ordinary", 99, tm, 1),
        ("ordinary", 9999, tm, 1),
    ]
    expected = pd.DataFrame(rows, columns=["column", "code", "kind", "count"])
    pd.testing.assert_frame_equal(count_special_codes(exempt_frame, exempt_cfg), expected)
