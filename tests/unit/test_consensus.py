"""Unit tests for src/rq1/consensus.py on small hand-made selection logs (TU-12)."""

from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from sklearn.preprocessing import StandardScaler

from src.common.io import load_config
from src.rq1.consensus import (
    CONSENSUS_COLUMNS,
    build_consensus,
    consensus_features,
    consensus_sets,
    write_consensus_sets,
)
from src.rq1.selection import load_rq1_settings, run_selection

REPO_ROOT = Path(__file__).resolve().parents[2]


def make_log(lists: list[str], technique: str = "mi") -> pd.DataFrame:
    """Selection log from one string per fold; every letter is a feature, in rank order."""
    rows = [
        {"fold": fold, "technique": technique, "k": len(names), "rank": rank, "feature": name}
        for fold, names in enumerate(lists)
        for rank, name in enumerate(names, start=1)
    ]
    return pd.DataFrame(rows)


def test_missing_places_filled_by_mean_rank():
    """Only A is in 3 folds; E (mean rank 2.2) is better than B (2.6)."""
    result = build_consensus(make_log(["AB", "AC", "AD", "EF", "EB"]), "mi", 2, 3, 5)
    assert result["feature"].tolist() == ["A", "E"]
    assert result["source"].tolist() == ["min_folds", "mean_rank"]
    assert result["n_folds"].tolist() == [3, 2]
    assert result["mean_rank"].tolist() == pytest.approx([1.8, 2.2])


def test_too_many_agreed_features_cut_to_k():
    """A, B and C are all in at least 3 folds; the worst mean rank (C) is left out."""
    result = build_consensus(make_log(["AB", "AC", "AB", "BC", "CB"]), "mi", 2, 3, 5)
    assert result["feature"].tolist() == ["A", "B"]
    assert result["source"].tolist() == ["min_folds", "min_folds"]


def test_agreement_comes_before_mean_rank():
    """M is in 3 folds but last in each; P and R have better mean ranks in only 2 folds."""
    result = build_consensus(make_log(["PQM", "PQM", "RSM", "RTU", "VWY"]), "mi", 3, 3, 5)
    assert result["feature"].tolist() == ["M", "P", "R"]


def test_row_order_of_the_log_does_not_matter():
    log = make_log(["AB", "AC", "AD", "EF", "EB"])
    shuffled = log.sample(frac=1, random_state=0)
    pd.testing.assert_frame_equal(
        build_consensus(log, "mi", 2, 3, 5), build_consensus(shuffled, "mi", 2, 3, 5)
    )


def test_missing_fold_rejected():
    with pytest.raises(ValueError, match="expected 5 folds, found 4"):
        build_consensus(make_log(["AB", "AC", "AD", "EF"]), "mi", 2, 3, 5)


def test_incomplete_list_rejected():
    log = make_log(["AB", "AC", "AD", "EF", "EB"]).iloc[:-1]
    with pytest.raises(ValueError, match="fold 4"):
        build_consensus(log, "mi", 2, 3, 5)


@pytest.mark.parametrize("min_folds", [0, 6])
def test_bad_min_folds_rejected(min_folds):
    with pytest.raises(ValueError, match="min_folds"):
        build_consensus(make_log(["AB"] * 5), "mi", 2, min_folds, 5)


def test_unknown_fill_rule_rejected():
    settings = {
        "techniques": ["mi"],
        "k_values": [2],
        "consensus": {"min_folds": 3, "fill": "random"},
    }
    with pytest.raises(ValueError, match="fill rule"):
        consensus_sets(make_log(["AB"] * 5), settings, 5)


def test_works_with_the_real_selection_module(tmp_path):
    """The log of selection.py gives one complete set per technique and k."""
    rng = np.random.default_rng(0)
    y = pd.Series(np.tile([0, 1], 50))
    X = pd.DataFrame(rng.normal(size=(100, 8)), columns=[f"x{i}" for i in range(8)])
    X["x0"] += 3 * y
    cfg = {"seed": 42, "paths": {"results_tables": str(tmp_path)}}
    settings = load_rq1_settings({"paths": {"rq1_config": REPO_ROOT / "configs/rq1/rq1.yaml"}})
    settings = {**settings, "k_values": [2, 4], "rf": {"n_estimators": 20}}
    log = run_selection(
        X,
        y,
        pd.Series(np.arange(100) % 5),
        cfg,
        "EXP-T-01",
        settings,
        make_preprocessor=lambda columns, cfg: StandardScaler().set_output(transform="pandas"),
    )
    sets = consensus_sets(log, settings, 5)
    assert sets.columns.tolist() == CONSENSUS_COLUMNS
    assert sets.groupby(["technique", "k"]).size().to_dict() == {
        (technique, k): k for technique in ("mi", "l1", "rf") for k in (2, 4)
    }
    for technique in ("mi", "l1", "rf"):
        assert consensus_features(sets, technique, 2)[0] == "x0"
    written = pd.read_csv(write_consensus_sets(sets, cfg))
    assert written["feature"].tolist() == sets["feature"].tolist()


def test_absent_set_rejected():
    sets = build_consensus(make_log(["AB"] * 5), "mi", 2, 3, 5)
    with pytest.raises(ValueError, match="No consensus set"):
        consensus_features(sets, "rf", 2)


def test_settings_match_the_decision():
    cfg = load_config(str(REPO_ROOT / "configs" / "shared" / "base.yaml"))
    settings = load_rq1_settings({"paths": {"rq1_config": REPO_ROOT / "configs/rq1/rq1.yaml"}})
    assert settings["consensus"] == {"min_folds": 3, "fill": "mean_rank"}
    assert len(settings["techniques"]) * len(settings["k_values"]) == 12
    assert cfg["n_folds"] == 5
