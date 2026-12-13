"""Küme profillerini, flourishing oranlarını ve iki kümelemenin uyumunu çıkarır.

Her kümede en ayırt edici değişkenlerin standart ortalamaları; flourishing
oranına kümeler oluştuktan sonra bakılır (hedef girdi değildir). Küçük ve tam
değişken kümesinin kümeleri ADR-004'teki kritere göre karşılaştırılır.

Ayarlar configs/clustering/clustering.yaml'dan gelir: profile_top_n, comparable_min_ari.

Sahip: K4 (Kaan) | Tarih: 13 Aralık 2026
"""

import numpy as np
import pandas as pd
from scipy.optimize import linear_sum_assignment
from sklearn.metrics import adjusted_rand_score


def standardized_means(X: pd.DataFrame, labels: np.ndarray) -> pd.DataFrame:
    """Express every cluster mean as a distance from the overall mean in standard deviations.

    Parameters
    ----------
    X : pandas.DataFrame
        Preprocessed numeric features without missing values.
    labels : numpy.ndarray
        One cluster label per row of ``X``.

    Returns
    -------
    pandas.DataFrame
        Clusters in rows, features in columns. Constant features are 0.

    Raises
    ------
    ValueError
        If the number of labels differs from the number of rows.
    """
    _check_length(len(X), labels)
    spread = X.std(ddof=0).replace(0, 1)
    means = ((X - X.mean()) / spread).groupby(np.asarray(labels)).mean()
    return means.rename_axis(index="cluster")


def cluster_profiles(X: pd.DataFrame, labels: np.ndarray, top_n: int) -> pd.DataFrame:
    """List the most distinctive features of every cluster.

    Parameters
    ----------
    X : pandas.DataFrame
        Preprocessed numeric features without missing values.
    labels : numpy.ndarray
        One cluster label per row of ``X``.
    top_n : int
        Number of features per cluster (``profile_top_n`` in clustering.yaml).

    Returns
    -------
    pandas.DataFrame
        Columns ``cluster``, ``rank``, ``feature`` and ``standardized_mean``; within a cluster
        the features with the largest absolute standardized mean come first.

    Raises
    ------
    ValueError
        If ``top_n`` is below 1 or the number of labels differs from the number of rows.
    """
    if top_n < 1:
        raise ValueError(f"top_n must be at least 1, got {top_n}.")
    rows = []
    for cluster, means in standardized_means(X, labels).iterrows():
        order = means.abs().sort_values(ascending=False, kind="stable").index[:top_n]
        rows += [
            {"cluster": cluster, "rank": rank, "feature": name, "standardized_mean": means[name]}
            for rank, name in enumerate(order, start=1)
        ]
    return pd.DataFrame(rows)


def flourishing_by_cluster(labels: np.ndarray, y: pd.Series) -> pd.DataFrame:
    """Count the children and the share with a positive target in every cluster.

    The target is used only here, after the clusters exist.

    Parameters
    ----------
    labels : numpy.ndarray
        One cluster label per child.
    y : pandas.Series
        Binary target in the same row order.

    Returns
    -------
    pandas.DataFrame
        Columns ``cluster``, ``n``, ``n_positive`` and ``positive_rate``.

    Raises
    ------
    ValueError
        If the number of labels differs from the number of target values.
    """
    _check_length(len(y), labels)
    table = pd.DataFrame({"cluster": np.asarray(labels), "target": np.asarray(y)})
    result = table.groupby("cluster")["target"].agg(n="size", n_positive="sum").reset_index()
    result["positive_rate"] = result["n_positive"] / result["n"]
    return result


def match_clusters(reference: np.ndarray, labels: np.ndarray) -> dict:
    """Pair the clusters of two labellings so that they share as many children as possible.

    Parameters
    ----------
    reference, labels : numpy.ndarray
        Two labellings of the same children with the same number of clusters.

    Returns
    -------
    dict
        Reference cluster -> matching cluster in ``labels``.

    Raises
    ------
    ValueError
        If the lengths or the numbers of clusters differ.
    """
    _check_length(len(reference), labels)
    overlap = pd.crosstab(np.asarray(reference), np.asarray(labels))
    if overlap.shape[0] != overlap.shape[1]:
        raise ValueError(
            f"Both labellings need the same number of clusters, got {overlap.shape[0]} and "
            f"{overlap.shape[1]}."
        )
    rows, columns = linear_sum_assignment(overlap.to_numpy(), maximize=True)
    return dict(zip(overlap.index[rows], overlap.columns[columns], strict=True))


def compare_clusterings(
    reference: np.ndarray, labels: np.ndarray, y: pd.Series, min_ari: float
) -> dict:
    """Compare a reduced-set clustering with the full-set clustering (ADR-004).

    Parameters
    ----------
    reference : numpy.ndarray
        Cluster labels from the full feature set.
    labels : numpy.ndarray
        Cluster labels from the reduced feature set, same children in the same order.
    y : pandas.Series
        Binary target in the same row order; used only to rank the finished clusters.
    min_ari : float
        Smallest adjusted Rand index that counts as agreement (``comparable_min_ari``).

    Returns
    -------
    dict
        ``ari``; ``order_preserved`` (True/False, or None when the numbers of clusters differ,
        because the ranking cannot be compared then); ``comparable`` (both conditions hold, or
        None when the ranking cannot be compared).
    """
    _check_length(len(reference), labels)
    ari = float(adjusted_rand_score(reference, labels))
    if len(np.unique(reference)) != len(np.unique(labels)):
        return {"ari": ari, "order_preserved": None, "comparable": None}
    full = flourishing_by_cluster(reference, y).set_index("cluster")["positive_rate"]
    reduced = flourishing_by_cluster(labels, y).set_index("cluster")["positive_rate"]
    pairs = match_clusters(reference, labels)
    full_rank = full.rank(method="min")
    reduced_rank = reduced.rank(method="min")
    preserved = all(full_rank[a] == reduced_rank[b] for a, b in pairs.items())
    return {"ari": ari, "order_preserved": preserved, "comparable": preserved and ari >= min_ari}


def _check_length(n_rows: int, labels: np.ndarray) -> None:
    """Raise ``ValueError`` unless there is exactly one label per row."""
    if len(labels) != n_rows:
        raise ValueError(f"Need one label per row: {n_rows} rows, {len(labels)} labels.")
