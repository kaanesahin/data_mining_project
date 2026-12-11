"""Unit tests for src/common/folds.py on synthetic data (TU-04)."""

import copy
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from src.common.folds import fold_summary, load_folds, make_folds, write_folds
from src.common.io import load_config

REPO_ROOT = Path(__file__).resolve().parents[2]
N_ROWS, N_POSITIVE = 1000, 462


@pytest.fixture
def cfg() -> dict:
    return load_config(str(REPO_ROOT / "configs" / "shared" / "base.yaml"))


@pytest.fixture
def frame(cfg) -> pd.DataFrame:
    """Shuffled synthetic data with a 46.2% positive class, like the real target."""
    rng = np.random.default_rng(0)
    target = np.array([1] * N_POSITIVE + [0] * (N_ROWS - N_POSITIVE))
    order = rng.permutation(N_ROWS)
    return pd.DataFrame(
        {
            cfg["id_column"]: order,
            cfg["target"]: target[order],
            "feature": rng.normal(size=N_ROWS),
        }
    )


def _tmp_cfg(cfg: dict, tmp_path: Path, frame: pd.DataFrame) -> dict:
    """Config whose raw CSV and folds file live in tmp_path (no SHA record, so no SHA check)."""
    raw = tmp_path / "raw.csv"
    frame.to_csv(raw, index=False, lineterminator="\n")
    config = copy.deepcopy(cfg)
    config["paths"] = {
        "raw_csv": str(raw),
        "dataset_version": str(tmp_path / "no_version.md"),
        "folds": str(tmp_path / "folds.csv"),
    }
    config["raw_shape"] = {"rows": frame.shape[0], "cols": frame.shape[1]}
    return config


def test_every_child_in_exactly_one_fold(cfg, frame):
    folds = make_folds(frame, cfg)
    assert list(folds.columns) == [cfg["id_column"], "fold"]
    assert len(folds) == N_ROWS
    assert folds[cfg["id_column"]].is_unique
    assert set(folds[cfg["id_column"]]) == set(frame[cfg["id_column"]])
    assert sorted(folds["fold"].unique()) == list(range(cfg["n_folds"]))


def test_folds_are_stratified_and_balanced(cfg, frame):
    summary = fold_summary(make_folds(frame, cfg), frame, cfg)
    overall = N_POSITIVE / N_ROWS
    assert (summary["positive_rate"] - overall).abs().max() <= 0.01
    assert summary["n"].max() - summary["n"].min() <= 1


def test_same_seed_gives_same_folds(cfg, frame):
    pd.testing.assert_frame_equal(make_folds(frame, cfg), make_folds(frame, cfg))


def test_different_seed_gives_different_folds(cfg, frame):
    other = copy.deepcopy(cfg)
    other["seed"] = cfg["seed"] + 1
    assert not make_folds(frame, cfg)["fold"].equals(make_folds(frame, other)["fold"])


def test_row_order_does_not_change_folds(cfg, frame):
    reordered = frame.sample(frac=1, random_state=1).reset_index(drop=True)
    pd.testing.assert_frame_equal(make_folds(frame, cfg), make_folds(reordered, cfg))


def test_input_frame_not_modified(cfg, frame):
    before = frame.copy(deep=True)
    make_folds(frame, cfg)
    pd.testing.assert_frame_equal(frame, before)


def test_make_folds_rejects_duplicate_ids(cfg, frame):
    frame.loc[1, cfg["id_column"]] = frame.loc[0, cfg["id_column"]]
    with pytest.raises(ValueError, match="duplicated"):
        make_folds(frame, cfg)


def test_make_folds_rejects_missing_target(cfg, frame):
    with pytest.raises(ValueError, match="missing column"):
        make_folds(frame.drop(columns=[cfg["target"]]), cfg)


def test_write_then_load_round_trip(cfg, frame, tmp_path):
    config = _tmp_cfg(cfg, tmp_path, frame)
    written = write_folds(config)
    pd.testing.assert_frame_equal(load_folds(config), written)


def test_write_folds_refuses_to_overwrite(cfg, frame, tmp_path):
    config = _tmp_cfg(cfg, tmp_path, frame)
    write_folds(config)
    with pytest.raises(FileExistsError, match="frozen"):
        write_folds(config)
    write_folds(config, overwrite=True)


def test_written_file_uses_lf_line_endings(cfg, frame, tmp_path):
    config = _tmp_cfg(cfg, tmp_path, frame)
    write_folds(config)
    assert b"\r" not in Path(config["paths"]["folds"]).read_bytes()


def test_load_folds_rejects_bad_fold_number(cfg, frame, tmp_path):
    config = _tmp_cfg(cfg, tmp_path, frame)
    folds = write_folds(config)
    folds.loc[0, "fold"] = cfg["n_folds"]
    folds.to_csv(config["paths"]["folds"], index=False, lineterminator="\n")
    with pytest.raises(ValueError, match="Fold numbers"):
        load_folds(config)


def test_load_folds_rejects_wrong_row_count(cfg, frame, tmp_path):
    config = _tmp_cfg(cfg, tmp_path, frame)
    write_folds(config)
    config["raw_shape"]["rows"] = N_ROWS + 1
    with pytest.raises(ValueError, match="rows"):
        load_folds(config)
