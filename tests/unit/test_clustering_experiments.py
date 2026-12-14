"""Unit tests for src/clustering/experiments.py on synthetic data; nothing real is clustered."""

from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from sklearn.datasets import make_blobs
from sklearn.preprocessing import StandardScaler

from scripts.run_baseline import EXPERIMENTS
from src.clustering import experiments
from src.clustering.experiments import (
    age_form_by_cluster,
    clustering_tables,
    form_specific_features,
    result_paths,
)
from src.clustering.runner import load_clustering_settings
from src.common.io import load_config

REPO_ROOT = Path(__file__).resolve().parents[2]
ALGORITHMS = ["kmeans", "ward", "gmm"]


def scaler(columns, cfg):
    """Stand-in for ``preprocessor_for``, which needs the real feature list."""
    return StandardScaler().set_output(transform="pandas")


@pytest.fixture(scope="module")
def cfg() -> dict:
    config = load_config(str(REPO_ROOT / "configs" / "shared" / "base.yaml"))
    config["paths"] = {key: str(REPO_ROOT / value) for key, value in config["paths"].items()}
    return config


@pytest.fixture(scope="module")
def data() -> tuple[pd.DataFrame, pd.Series, pd.Series]:
    """Three clear groups of 50 children; group 0 always flourishes and has its own age form."""
    values, group = make_blobs(
        n_samples=150, centers=3, n_features=6, cluster_std=0.5, random_state=0
    )
    X = pd.DataFrame(values, columns=[f"x{i}" for i in range(6)])
    X["FORMTYPE"] = np.where(group == 0, 1, 2)
    y = pd.Series((group == 0).astype(int), name="flourishing_all4")
    return X, y, pd.Series(np.arange(1000, 1150), name="child_id")


@pytest.fixture(scope="module")
def tables(cfg, data) -> dict[str, pd.DataFrame]:
    return clustering_tables(*data, cfg, load_clustering_settings(cfg), make_preprocessor=scaler)


def test_summary_has_one_row_per_algorithm(tables):
    summary = tables["summary"]
    assert summary["algorithm"].tolist() == ALGORITHMS
    assert summary["k"].tolist() == [3, 3, 3]
    assert summary["headline"].sum() == 1
    best = summary.loc[summary["headline"], "silhouette"].iloc[0]
    assert best == summary["silhouette"].max()
    assert summary["meets_min_size"].all()


def test_no_headline_without_an_allowed_solution(cfg, data):
    """With a limit of 49% (74 of 150) no three-group solution is allowed."""
    settings = {**load_clustering_settings(cfg), "k_min": 3, "k_max": 4, "min_cluster_share": 0.49}
    summary = clustering_tables(*data, cfg, settings, make_preprocessor=scaler)["summary"]
    assert not summary["meets_min_size"].any()
    assert not summary["headline"].any()


def test_metrics_cover_every_algorithm_and_k(tables):
    assert len(tables["metrics"]) == 3 * 7


def test_every_child_has_one_label_per_algorithm(tables, data):
    labels = tables["labels"]
    assert labels.columns.tolist() == ["algorithm", "k", "child_id", "cluster"]
    for algorithm in ALGORITHMS:
        ids = labels.loc[labels["algorithm"] == algorithm, "child_id"]
        assert ids.tolist() == data[2].tolist()


def test_flourishing_and_age_form_per_cluster(tables):
    """The group that always flourishes is one cluster with rate 1 and only age form 1."""
    rates = tables["flourishing"].query("algorithm == 'kmeans'").set_index("cluster")
    assert sorted(rates["positive_rate"]) == [0.0, 0.0, 1.0]
    forms = tables["age_forms"].query("algorithm == 'kmeans'").set_index("cluster")
    forms = forms.loc[rates["positive_rate"].idxmax()]
    assert forms.set_index("age_form")["share"].to_dict() == {1: 1.0, 2: 0.0}


def test_target_does_not_change_the_clusters(cfg, data, tables):
    X, y, ids = data
    other = clustering_tables(X, 1 - y, ids, cfg, load_clustering_settings(cfg), scaler)
    pd.testing.assert_frame_equal(other["labels"], tables["labels"])
    pd.testing.assert_frame_equal(other["summary"], tables["summary"])


def test_age_form_shares_by_hand():
    table = age_form_by_cluster(np.array([0, 0, 0, 0, 1, 1]), pd.Series([1, 1, 1, 2, 2, 2]))
    assert table["n"].tolist() == [3, 1, 0, 2]
    assert table["share"].tolist() == [0.75, 0.25, 0.0, 1.0]


@pytest.fixture
def official(cfg, data, tmp_path, monkeypatch) -> tuple[dict, list[str]]:
    """Point the official run at synthetic data, a temporary folder and a fake registry.

    Returns the configuration and the list that collects the registry calls.
    """
    X, y, ids = data
    X = X.assign(only_form_2=np.where(X["FORMTYPE"] == 1, -1, X["x0"]))
    local = {**cfg, "paths": {**cfg["paths"], "results_raw": str(tmp_path / "raw")}}
    local["paths"]["results_tables"] = str(tmp_path / "tables")
    settings = {**load_clustering_settings(cfg), "k_max": 3}
    calls: list[str] = []
    monkeypatch.setattr(experiments, "load_config", lambda path: local)
    monkeypatch.setattr(experiments, "load_raw", lambda cfg: ids.to_frame())
    monkeypatch.setattr(experiments, "prepare_features", lambda raw, cfg: (X, y))
    monkeypatch.setattr(experiments, "preprocessor_for", scaler)
    monkeypatch.setattr(experiments, "load_clustering_settings", lambda cfg: settings)
    monkeypatch.setattr(experiments, "start_run", lambda *args, **kw: calls.append("started"))
    monkeypatch.setattr(experiments, "finish_run", lambda *args, status: calls.append(status))
    return local, calls


def test_official_run_writes_every_file(official):
    local, calls = official
    EXPERIMENTS["EXP-BASE-CLU-01"]("EXP-BASE-CLU-01")
    assert calls == ["started", "done"]
    paths = result_paths(local, "EXP-BASE-CLU-01", "clu_full")
    assert not paths.pop("excluded").exists()
    for path in paths.values():
        assert set(pd.read_csv(path)["exp_id"]) == {"EXP-BASE-CLU-01"}
    assert "only_form_2" in set(pd.read_csv(paths["profiles"])["feature"])


def test_shared_questions_run_leaves_out_form_specific_features(official):
    local, calls = official
    EXPERIMENTS["EXP-BASE-CLU-02"]("EXP-BASE-CLU-02")
    assert calls == ["started", "done"]
    paths = result_paths(local, "EXP-BASE-CLU-02", "clu_shared")
    assert pd.read_csv(paths["excluded"])["feature"].tolist() == ["only_form_2"]
    features = set(pd.read_csv(paths["profiles"])["feature"])
    assert "only_form_2" not in features
    assert "x0" in features


def test_form_specific_features_by_hand(cfg):
    """Never asked in a form: yes. Partly asked (-1 for some), or only missing: no."""
    X = pd.DataFrame(
        {
            "FORMTYPE": [1, 1, 2, 2],
            "never_in_1": [-1.0, -1.0, 1.0, 2.0],
            "partly_in_1": [-1.0, 3.0, 1.0, 2.0],
            "missing_in_1": [np.nan, np.nan, 1.0, 2.0],
        }
    )
    table = form_specific_features(X, cfg, load_clustering_settings(cfg))
    assert table.to_dict("records") == [{"feature": "never_in_1", "form_1": 1.0, "form_2": 0.0}]


def test_failed_run_is_recorded(official, monkeypatch):
    def broken(*args, **kwargs):
        raise RuntimeError("stop")

    monkeypatch.setattr(experiments, "clustering_tables", broken)
    with pytest.raises(RuntimeError, match="stop"):
        experiments.run_full_set_clustering("EXP-BASE-CLU-01")
    assert official[1] == ["started", "failed"]
