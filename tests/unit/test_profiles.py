"""Unit tests for src/clustering/profiles.py on small hand-made clusters."""

from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from src.clustering.profiles import (
    cluster_profiles,
    compare_clusterings,
    flourishing_by_cluster,
    match_clusters,
    standardized_means,
)
from src.clustering.runner import load_clustering_settings
from src.common.io import load_config

REPO_ROOT = Path(__file__).resolve().parents[2]
LABELS = np.array([0, 0, 0, 0, 1, 1, 1, 1])
TARGET = pd.Series([1, 1, 1, 0, 1, 0, 0, 0])


@pytest.fixture
def data() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "flat": [5.0] * 8,
            "weak": [1.0, 2.0, 1.0, 2.0, 1.0, 2.0, 2.0, 2.0],
            "strong": [0.0, 0.0, 0.0, 0.0, 10.0, 10.0, 10.0, 10.0],
        }
    )


def test_standardized_means_by_hand(data):
    means = standardized_means(data, LABELS)
    assert means["strong"].tolist() == [-1.0, 1.0]
    assert means["flat"].tolist() == [0.0, 0.0]


def test_most_distinctive_feature_comes_first(data):
    profiles = cluster_profiles(data, LABELS, top_n=2)
    assert profiles["feature"].tolist() == ["strong", "weak", "strong", "weak"]
    assert profiles["rank"].tolist() == [1, 2, 1, 2]


def test_flourishing_rates_by_hand():
    table = flourishing_by_cluster(LABELS, TARGET)
    assert table["n"].tolist() == [4, 4]
    assert table["positive_rate"].tolist() == [0.75, 0.25]


def test_clusters_matched_by_overlap():
    other = np.array([7, 7, 7, 3, 3, 3, 3, 3])
    assert match_clusters(LABELS, other) == {0: 7, 1: 3}


def test_renamed_clusters_are_comparable():
    result = compare_clusterings(LABELS, 1 - LABELS, TARGET, min_ari=0.5)
    assert result == {"ari": 1.0, "order_preserved": True, "comparable": True}


def test_unrelated_clusters_are_not_comparable():
    other = np.array([0, 1, 0, 1, 0, 1, 0, 1])
    result = compare_clusterings(LABELS, other, TARGET, min_ari=0.5)
    assert result["ari"] < 0.5
    assert result["comparable"] is False


def test_changed_rate_order_is_not_comparable():
    """High agreement is not enough: moving a few children can swap the order of the rates."""
    reference = np.repeat([0, 1], 50)
    labels = reference.copy()
    labels[:3] = 1
    labels[50:53] = 0
    y = np.zeros(100, dtype=int)
    y[:26] = 1
    y[53:77] = 1
    result = compare_clusterings(reference, labels, pd.Series(y), min_ari=0.5)
    assert result["ari"] >= 0.5
    assert result["order_preserved"] is False
    assert result["comparable"] is False


def test_different_number_of_clusters_gives_only_ari():
    other = np.array([0, 0, 1, 1, 2, 2, 2, 2])
    result = compare_clusterings(LABELS, other, TARGET, min_ari=0.5)
    assert result["order_preserved"] is None
    assert result["comparable"] is None


def test_wrong_number_of_labels_rejected(data):
    with pytest.raises(ValueError, match="one label per row"):
        standardized_means(data, LABELS[:5])


def test_settings_match_the_decision():
    cfg = load_config(str(REPO_ROOT / "configs" / "shared" / "base.yaml"))
    cfg["paths"]["clustering_config"] = str(REPO_ROOT / cfg["paths"]["clustering_config"])
    settings = load_clustering_settings(cfg)
    assert settings["comparable_min_ari"] == 0.5
    assert settings["profile_top_n"] == 20
