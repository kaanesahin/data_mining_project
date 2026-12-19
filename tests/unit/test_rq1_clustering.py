"""Unit tests for EXP-RQ1-CLU-01 in src/clustering/experiments.py on synthetic data (TI-04)."""

from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from sklearn.preprocessing import StandardScaler

from scripts.run_rq1 import EXPERIMENTS
from src.clustering import experiments
from src.clustering.experiments import (
    FULL_SET_ID,
    clustering_tables,
    read_full_set,
    reduced_set_tables,
    result_paths,
    rq1_paths,
    smallest_comparable,
)
from src.clustering.runner import load_clustering_settings
from src.common.io import load_config
from src.rq1.consensus import CONSENSUS_COLUMNS

REPO_ROOT = Path(__file__).resolve().parents[2]
ALGORITHMS = ["kmeans", "ward", "gmm"]


def scaler(columns, cfg):
    """Stand-in for ``preprocessor_for``, which needs the real feature list."""
    return StandardScaler().set_output(transform="pandas")


@pytest.fixture(scope="module")
def cfg(tmp_path_factory) -> dict:
    config = load_config(str(REPO_ROOT / "configs" / "shared" / "base.yaml"))
    config["paths"] = {key: str(REPO_ROOT / value) for key, value in config["paths"].items()}
    folder = tmp_path_factory.mktemp("results")
    config["paths"]["results_raw"] = str(folder / "raw")
    config["paths"]["results_tables"] = str(folder / "tables")
    return config


@pytest.fixture(scope="module")
def settings(cfg) -> dict:
    return {**load_clustering_settings(cfg), "k_max": 4}


@pytest.fixture(scope="module")
def data() -> tuple[pd.DataFrame, pd.Series, pd.Series]:
    """Each of x0-x3 separates three groups with flourishing rates 0.9, 0.5 and 0.1; n0-n3 are
    noise."""
    rng = np.random.default_rng(0)
    group = np.tile([0, 1, 2], 100)
    values = rng.normal(scale=0.5, size=(300, 4)) + 5 * group[:, None]
    X = pd.DataFrame(values, columns=[f"x{i}" for i in range(4)])
    X[[f"n{i}" for i in range(4)]] = rng.normal(size=(300, 4))
    order = pd.Series(range(300)).groupby(group).cumcount()
    y = (order < np.array([90, 50, 10])[group]).astype(int)
    return X, y, pd.Series(np.arange(1000, 1300), name="child_id")


@pytest.fixture(scope="module")
def sets() -> pd.DataFrame:
    """``mi`` finds the informative features, ``rf`` only noise."""
    rows = [
        (technique, k, position, feature, 5, float(position), "min_folds")
        for technique, names in (("mi", ["x0", "x1", "x2"]), ("rf", ["n0", "n1", "n2"]))
        for k in (2, 3)
        for position, feature in enumerate(names[:k], start=1)
    ]
    return pd.DataFrame(rows, columns=CONSENSUS_COLUMNS)


@pytest.fixture(scope="module")
def reference(cfg, data, settings) -> dict:
    """Full-set result files on disk, read back the way the experiment does it."""
    X, y, ids = data
    informative = X[[f"x{i}" for i in range(4)]]
    tables = clustering_tables(informative, y, ids, cfg, settings, scaler)
    paths = result_paths(cfg, FULL_SET_ID)
    for name, path in paths.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        tables[name].to_csv(path, index=False)
    return read_full_set(cfg, ids)


@pytest.fixture(scope="module")
def tables(cfg, data, settings, sets, reference) -> dict[str, pd.DataFrame]:
    return reduced_set_tables(*data, sets, reference, cfg, settings, scaler)


def test_informative_sets_are_comparable_and_noise_is_not(tables):
    answer = tables["summary"].set_index(["technique", "algorithm"])["smallest_comparable"]
    assert answer.loc["mi"].to_dict() == dict.fromkeys(ALGORITHMS, 2)
    assert answer.loc["rf"].to_dict() == dict.fromkeys(ALGORITHMS, "none")


def test_two_variants_for_every_set_and_algorithm(tables, reference):
    table = tables["comparison"]
    assert len(table) == 2 * 2 * 3 * 2
    fixed = table[table["variant"] == "fixed"]
    assert fixed["k"].tolist() == [reference[name]["k"] for name in fixed["algorithm"]]
    assert table.loc[table["variant"] == "reselected", "comparable"].isna().all()


def test_every_child_has_one_label_per_solution(tables, data):
    labels = tables["labels"]
    assert labels["child_id"].tolist() == data[2].tolist()
    assert labels.shape == (300, 1 + 2 * 2 * 3)
    assert not labels.isna().any().any()


def test_flourishing_rates_follow_the_matching_full_set_cluster(tables, reference, data):
    """A nearly identical cluster must have nearly the rate of the full-set cluster it matches."""
    full = data[1].groupby(reference["kmeans"]["labels"]).mean()
    part = tables["flourishing"].query("technique == 'mi' and n_features == 3")
    part = part[part["algorithm"] == "kmeans"]
    expected = full.loc[part["full_set_cluster"]].to_numpy()
    assert part["positive_rate"].to_numpy() == pytest.approx(expected, abs=0.05)


def test_no_verdict_without_an_allowed_full_set_solution(cfg, data, settings, sets, reference):
    small = {name: {**full, "meets_min_size": False} for name, full in reference.items()}
    result = reduced_set_tables(*data, sets, small, cfg, settings, scaler)
    assert set(result["summary"]["smallest_comparable"]) == {"no verdict"}
    assert result["comparison"]["comparable"].isna().all()
    assert result["comparison"]["ari"].notna().all()


def test_smallest_comparable_by_hand():
    rows = [("mi", 10, False), ("mi", 25, True), ("mi", 50, False), ("mi", 100, True)]
    rows += [("rf", 10, False), ("rf", 25, None)]
    table = pd.DataFrame(rows, columns=["technique", "n_features", "comparable"])
    table = table.assign(
        algorithm="kmeans", headline=True, variant="fixed", full_set_meets_min_size=True, ari=0.4
    )
    assert smallest_comparable(table)["smallest_comparable"].tolist() == [25, "none"]


def test_missing_full_set_run_rejected(cfg, data, tmp_path):
    empty = {**cfg, "paths": {**cfg["paths"], "results_tables": str(tmp_path)}}
    with pytest.raises(FileNotFoundError, match="run EXP-BASE-CLU-01 first"):
        read_full_set(empty, data[2])


def test_labels_of_other_children_rejected(cfg, data, reference):
    with pytest.raises(ValueError, match="do not cover the children"):
        read_full_set(cfg, data[2] + 1)


def test_official_run_writes_every_file(cfg, data, settings, sets, reference, monkeypatch):
    X, y, ids = data
    calls: list[str] = []
    monkeypatch.setattr(experiments, "load_config", lambda path: cfg)
    monkeypatch.setattr(experiments, "load_raw", lambda cfg: ids.to_frame())
    monkeypatch.setattr(experiments, "prepare_features", lambda raw, cfg: (X, y))
    monkeypatch.setattr(experiments, "preprocessor_for", scaler)
    monkeypatch.setattr(experiments, "load_clustering_settings", lambda cfg: settings)
    monkeypatch.setattr(experiments, "load_rq1_settings", lambda cfg: {})
    monkeypatch.setattr(experiments, "read_selection_log", lambda cfg: None)
    monkeypatch.setattr(experiments, "consensus_sets", lambda *args: sets)
    monkeypatch.setattr(experiments, "start_run", lambda *args, **kw: calls.append("started"))
    monkeypatch.setattr(experiments, "finish_run", lambda *args, status: calls.append(status))
    EXPERIMENTS["EXP-RQ1-CLU-01"]("EXP-RQ1-CLU-01")
    assert calls == ["started", "done"]
    for path in rq1_paths(cfg, "EXP-RQ1-CLU-01").values():
        assert set(pd.read_csv(path)["exp_id"]) == {"EXP-RQ1-CLU-01"}
