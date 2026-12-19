"""Unit tests for src/clustering/runner.py on synthetic data (TU-11)."""

import copy
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from sklearn.cluster import AgglomerativeClustering
from sklearn.datasets import make_blobs
from sklearn.metrics import adjusted_rand_score, silhouette_score

from src.clustering.runner import (
    load_clustering_settings,
    run_clustering,
    select_k,
    silhouette_scores,
    smallest_allowed_cluster,
    ward_labels,
)
from src.common.io import load_config

REPO_ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture(scope="module")
def cfg() -> dict:
    config = load_config(str(REPO_ROOT / "configs" / "shared" / "base.yaml"))
    config["paths"] = {key: str(REPO_ROOT / value) for key, value in config["paths"].items()}
    return config


@pytest.fixture(scope="module")
def settings(cfg) -> dict:
    return load_clustering_settings(cfg)


@pytest.fixture(scope="module")
def blobs() -> tuple[pd.DataFrame, np.ndarray]:
    """Three well-separated groups in 10 dimensions, with true group labels."""
    values, truth = make_blobs(n_samples=300, centers=3, n_features=10, random_state=0)
    return pd.DataFrame(values, columns=[f"x{i}" for i in range(10)]), truth


@pytest.fixture(scope="module")
def result(cfg, settings, blobs):
    return run_clustering(blobs[0], cfg, settings)


def test_real_settings_file(settings):
    assert settings["algorithms"] == ["kmeans", "ward", "gmm"]
    assert (settings["k_min"], settings["k_max"]) == (2, 8)
    assert settings["pca_variance"] == 0.80
    assert settings["kmeans_n_init"] == 10
    assert settings["min_cluster_share"] == 0.05


def test_every_algorithm_and_k_measured(settings, result):
    n_k = settings["k_max"] - settings["k_min"] + 1
    assert len(result.metrics) == len(settings["algorithms"]) * n_k
    assert set(result.labels) == set(zip(result.metrics["algorithm"], result.metrics["k"]))


def test_metric_ranges(result):
    metrics = result.metrics
    assert metrics["silhouette"].between(-1, 1).all()
    assert (metrics["davies_bouldin"] >= 0).all()
    assert (metrics["calinski_harabasz"] > 0).all()


def test_three_blobs_give_k3_and_high_ari(settings, result, blobs):
    chosen = select_k(result.metrics, smallest_allowed_cluster(len(blobs[0]), settings))
    assert set(chosen["k"]) == {3}
    for algorithm in chosen["algorithm"]:
        ari = adjusted_rand_score(blobs[1], result.labels[(algorithm, 3)])
        assert ari > 0.9, f"{algorithm}: ARI {ari:.3f}"


def test_pca_keeps_required_variance(settings, result):
    assert result.explained_variance >= settings["pca_variance"]
    assert 1 <= result.n_components <= 10


def test_same_seed_same_labels(cfg, settings, blobs, result):
    again = run_clustering(blobs[0], cfg, settings)
    for key, labels in result.labels.items():
        np.testing.assert_array_equal(labels, again.labels[key])


def test_target_column_rejected(cfg, settings, blobs):
    with_target = blobs[0].assign(**{cfg["target"]: blobs[1] % 2})
    with pytest.raises(ValueError, match="must not be clustering inputs"):
        run_clustering(with_target, cfg, settings)


def test_id_column_rejected(cfg, settings, blobs):
    with_id = blobs[0].assign(**{cfg["id_column"]: np.arange(len(blobs[0]))})
    with pytest.raises(ValueError, match="must not be clustering inputs"):
        run_clustering(with_id, cfg, settings)


def test_missing_values_rejected(cfg, settings, blobs):
    data = blobs[0].copy()
    data.iloc[0, 0] = np.nan
    with pytest.raises(ValueError, match="missing or infinite"):
        run_clustering(data, cfg, settings)


def test_non_numeric_column_rejected(cfg, settings, blobs):
    data = blobs[0].assign(text="a")
    with pytest.raises(ValueError, match="non-numeric"):
        run_clustering(data, cfg, settings)


def test_unknown_algorithm_rejected(cfg, settings, blobs):
    bad = copy.deepcopy(settings)
    bad["algorithms"] = ["kmeans", "dbscan"]
    with pytest.raises(ValueError, match="Unknown or empty algorithms"):
        run_clustering(blobs[0], cfg, bad)


def test_bad_k_range_rejected(cfg, settings, blobs):
    bad = copy.deepcopy(settings)
    bad["k_min"] = 1
    with pytest.raises(ValueError, match="k range"):
        run_clustering(blobs[0], cfg, bad)


def test_input_not_modified(cfg, settings, blobs):
    data = blobs[0].iloc[:60].copy()
    before = data.copy(deep=True)
    small = {**settings, "algorithms": ["kmeans"], "k_max": 3}
    run_clustering(data, cfg, small)
    pd.testing.assert_frame_equal(data, before)


def test_select_k_prefers_smaller_k_on_tie():
    metrics = pd.DataFrame(
        {
            "algorithm": ["kmeans", "kmeans", "kmeans", "ward", "ward"],
            "k": [2, 3, 5, 2, 4],
            "min_cluster_size": [50, 50, 50, 50, 50],
            "silhouette": [0.30, 0.55, 0.55, 0.40, 0.10],
        }
    )
    chosen = select_k(metrics, 10)
    assert chosen[["algorithm", "k"]].values.tolist() == [["kmeans", 3], ["ward", 2]]


def test_select_k_skips_solutions_with_tiny_clusters():
    """kmeans: the best score has a 2-child cluster, so the next one wins. ward: none qualifies."""
    metrics = pd.DataFrame(
        {
            "algorithm": ["kmeans", "kmeans", "kmeans", "ward", "ward"],
            "k": [2, 3, 4, 2, 3],
            "min_cluster_size": [2, 99, 120, 8, 98],
            "silhouette": [0.60, 0.20, 0.10, 0.15, 0.12],
        }
    )
    chosen = select_k(metrics, 99)
    assert chosen[["algorithm", "k"]].values.tolist() == [["kmeans", 3], ["ward", 2]]
    assert chosen["meets_min_size"].tolist() == [True, False]


@pytest.mark.parametrize(("n_rows", "expected"), [(32934, 1647), (140, 7), (100, 5)])
def test_smallest_allowed_cluster(settings, n_rows, expected):
    assert smallest_allowed_cluster(n_rows, settings) == expected


def test_shared_distances_give_scikit_learn_silhouettes():
    """Including a labelling with a child that is alone in its cluster, and one single cluster."""
    rng = np.random.default_rng(0)
    Z = rng.normal(size=(300, 4))
    alone = np.r_[0, np.ones(299, dtype=int)]
    labelings = [rng.integers(0, k, 300) for k in (2, 5, 8)] + [alone]
    found = silhouette_scores(Z, [*labelings, np.zeros(300, dtype=int)])
    assert found[:-1] == pytest.approx([silhouette_score(Z, labels) for labels in labelings])
    assert np.isnan(found[-1])


def test_one_ward_tree_equals_separate_ward_runs():
    """Cutting one tree gives the same groups as fitting scikit-learn's Ward for every k."""
    Z = np.random.default_rng(0).normal(size=(400, 5))
    for k, found in ward_labels(Z, range(2, 9)).items():
        assert sorted(np.unique(found)) == list(range(k))
        expected = AgglomerativeClustering(n_clusters=k, linkage="ward").fit_predict(Z)
        assert adjusted_rand_score(expected, found) == 1.0


def test_bad_min_cluster_share_rejected(cfg, settings, blobs):
    with pytest.raises(ValueError, match="min_cluster_share"):
        run_clustering(blobs[0], cfg, {**settings, "min_cluster_share": 0.5})
