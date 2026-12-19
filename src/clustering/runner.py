"""Kümeleme algoritmalarını çalıştırır.

PCA sonrası K-Means, Agglomerative Ward ve Gaussian Mixture'ı k aralığında
koşar; Silhouette, Davies-Bouldin ve Calinski-Harabasz hesaplar. k, çok küçük küme içermeyen
çözümler arasında en yüksek Silhouette ile seçilir (ADR-004). Hedef sütun girdi olarak
verilirse hata verir (TU-11).

Girdi, ön işlemeden geçmiş (eksikleri doldurulmuş, ölçeklenmiş) sayısal değişkenlerdir.
Ayarlar configs/clustering/clustering.yaml'dan, seed configs/shared/base.yaml'dan okunur.

Sahip: K4 (Kaan) | Tarih: 12 Aralık 2026 (küme boyutu şartı: 14 Aralık 2026)
"""

import math
from collections.abc import Iterable
from dataclasses import dataclass

import numpy as np
import pandas as pd
from scipy.cluster.hierarchy import fcluster, linkage
from sklearn.cluster import KMeans
from sklearn.decomposition import PCA
from sklearn.metrics import (
    calinski_harabasz_score,
    davies_bouldin_score,
    pairwise_distances_chunked,
)
from sklearn.mixture import GaussianMixture

from src.common.io import load_config

# Algorithm names accepted in clustering.yaml.
ALGORITHMS = ("kmeans", "ward", "gmm")
SETTING_KEYS = (
    "pca_variance",
    "algorithms",
    "k_min",
    "k_max",
    "min_cluster_share",
    "kmeans_n_init",
    "gmm_covariance_type",
)
METRIC_COLUMNS = [
    "algorithm",
    "k",
    "n_clusters_found",
    "min_cluster_size",
    "max_cluster_size",
    "silhouette",
    "davies_bouldin",
    "calinski_harabasz",
]


@dataclass
class ClusteringResult:
    """Output of ``run_clustering``.

    Attributes
    ----------
    metrics : pandas.DataFrame
        One row per (algorithm, k) with cluster sizes and the three internal metrics.
    labels : dict
        Cluster labels for every (algorithm, k), aligned with the rows of the input.
    n_components : int
        Number of PCA components used.
    explained_variance : float
        Share of variance kept by those components.
    """

    metrics: pd.DataFrame
    labels: dict[tuple[str, int], np.ndarray]
    n_components: int
    explained_variance: float


def load_clustering_settings(cfg: dict) -> dict:
    """Read and check the clustering settings file named in ``cfg["paths"]``.

    Parameters
    ----------
    cfg : dict
        Shared configuration with ``paths.clustering_config``.

    Returns
    -------
    dict
        The settings (see ``configs/clustering/clustering.yaml``).

    Raises
    ------
    ValueError
        If a setting is missing or has an invalid value.
    """
    settings = load_config(cfg["paths"]["clustering_config"])
    check_settings(settings)
    return settings


def check_settings(settings: dict) -> None:
    """Raise ``ValueError`` if the clustering settings are incomplete or invalid.

    Parameters
    ----------
    settings : dict
        Clustering settings.
    """
    missing = [key for key in SETTING_KEYS if key not in settings]
    if missing:
        raise ValueError(f"Clustering settings are missing: {missing}.")
    if not 0 < settings["pca_variance"] <= 1:
        raise ValueError("pca_variance must be in (0, 1].")
    unknown = [name for name in settings["algorithms"] if name not in ALGORITHMS]
    if unknown or not settings["algorithms"]:
        raise ValueError(f"Unknown or empty algorithms {unknown}; allowed: {list(ALGORITHMS)}.")
    if not 2 <= settings["k_min"] <= settings["k_max"]:
        raise ValueError("k range must satisfy 2 <= k_min <= k_max.")
    if not 0 <= settings["min_cluster_share"] < 0.5:
        raise ValueError("min_cluster_share must be in [0, 0.5).")
    if settings["kmeans_n_init"] < 1:
        raise ValueError("kmeans_n_init must be at least 1.")


def reduce_dimensions(X: pd.DataFrame, settings: dict, seed: int) -> tuple[np.ndarray, PCA]:
    """Project the data onto the principal components that keep ``pca_variance``.

    Parameters
    ----------
    X : pandas.DataFrame
        Preprocessed numeric features without missing values.
    settings : dict
        Clustering settings (``pca_variance``).
    seed : int
        Random seed.

    Returns
    -------
    numpy.ndarray
        The projected data (rows x components).
    sklearn.decomposition.PCA
        The fitted PCA.
    """
    variance = settings["pca_variance"]
    n_components = variance if variance < 1 else None
    pca = PCA(n_components=n_components, svd_solver="full", random_state=seed)
    return pca.fit_transform(X.to_numpy(dtype=float)), pca


def cluster_labels(Z: np.ndarray, algorithm: str, k: int, settings: dict, seed: int) -> np.ndarray:
    """Fit one clustering algorithm with ``k`` clusters and return the labels.

    Parameters
    ----------
    Z : numpy.ndarray
        Data to cluster (usually the PCA projection).
    algorithm : str
        ``"kmeans"``, ``"ward"`` or ``"gmm"``.
    k : int
        Number of clusters.
    settings : dict
        Clustering settings (``kmeans_n_init``, ``gmm_covariance_type``).
    seed : int
        Random seed (Ward is deterministic and does not use it).

    Returns
    -------
    numpy.ndarray
        One integer label per row.

    Raises
    ------
    ValueError
        If ``algorithm`` is unknown.
    """
    if algorithm == "kmeans":
        model = KMeans(n_clusters=k, n_init=settings["kmeans_n_init"], random_state=seed)
    elif algorithm == "ward":
        return ward_labels(Z, [k])[k]
    elif algorithm == "gmm":
        model = GaussianMixture(
            n_components=k, covariance_type=settings["gmm_covariance_type"], random_state=seed
        )
    else:
        raise ValueError(
            f"Unknown clustering algorithm {algorithm!r}; allowed: {list(ALGORITHMS)}."
        )
    return np.asarray(model.fit_predict(Z))


def ward_labels(Z: np.ndarray, k_values: Iterable[int]) -> dict[int, np.ndarray]:
    """Build one Ward tree and cut it into every requested number of clusters.

    The tree does not depend on k and is by far the slowest step, so it is built once. It needs
    all pairwise distances in memory (about 4.3 GB for 32,934 children).

    Parameters
    ----------
    Z : numpy.ndarray
        Data to cluster.
    k_values : iterable of int
        Numbers of clusters.

    Returns
    -------
    dict
        k -> one integer label (from 0) per row.
    """
    tree = linkage(Z, method="ward")
    return {k: fcluster(tree, k, criterion="maxclust") - 1 for k in k_values}


def silhouette_scores(Z: np.ndarray, labelings: list[np.ndarray]) -> list[float]:
    """Mean Silhouette of several labellings of the same data.

    Equal to calling scikit-learn's ``silhouette_score`` for every labelling, but the distances
    between all children, which take almost all of the time, are computed only once.

    Parameters
    ----------
    Z : numpy.ndarray
        The clustered data.
    labelings : list of numpy.ndarray
        One label per row in every labelling.

    Returns
    -------
    list of float
        One score per labelling; NaN if it has only one cluster.
    """
    codes = [np.unique(labels, return_inverse=True)[1] for labels in labelings]
    sizes = [np.bincount(code) for code in codes]
    members = np.hstack([np.eye(len(size))[code] for code, size in zip(codes, sizes, strict=True)])
    # For every child: the sum of its distances to the members of every cluster of every labelling.
    chunks = pairwise_distances_chunked(Z, reduce_func=lambda distances, start: distances @ members)
    sums = np.vstack(list(chunks))
    scores, first, rows = [], 0, np.arange(len(Z))
    for code, size in zip(codes, sizes, strict=True):
        part, first = sums[:, first : first + len(size)], first + len(size)
        if len(size) < 2:
            scores.append(np.nan)
            continue
        own = part[rows, code] / np.maximum(size[code] - 1, 1)
        others = part / size
        others[rows, code] = np.inf
        nearest = others.min(axis=1)
        widest = np.maximum(own, nearest)
        value = np.divide(nearest - own, widest, out=np.zeros(len(Z)), where=widest > 0)
        # scikit-learn's convention: a child that is alone in its cluster scores 0.
        scores.append(float(np.where(size[code] == 1, 0.0, value).mean()))
    return scores


def run_clustering(X: pd.DataFrame, cfg: dict, settings: dict | None = None) -> ClusteringResult:
    """Run every configured algorithm for every k and measure the clusters.

    The data are first projected with PCA. For each (algorithm, k) the labels, cluster sizes,
    Silhouette, Davies-Bouldin and Calinski-Harabasz scores are recorded. The target is never
    an input.

    Parameters
    ----------
    X : pandas.DataFrame
        Preprocessed numeric features (missing values filled, scaled). It is not modified.
    cfg : dict
        Shared configuration (``seed``, ``target``, ``id_column``, ``paths.clustering_config``).
    settings : dict or None, default None
        Clustering settings; read with ``load_clustering_settings(cfg)`` when ``None``.

    Returns
    -------
    ClusteringResult
        Metrics table, labels, number of PCA components and the variance they keep.

    Raises
    ------
    ValueError
        If ``X`` contains the target or id column, non-numeric columns, missing or infinite
        values, or too few rows for the largest k; or if the settings are invalid.
    """
    if settings is None:
        settings = load_clustering_settings(cfg)
    check_settings(settings)
    _check_input(X, cfg, settings)

    seed = cfg["seed"]
    Z, pca = reduce_dimensions(X, settings, seed)
    rows, labels = [], {}
    k_values = range(settings["k_min"], settings["k_max"] + 1)
    for algorithm in settings["algorithms"]:
        ward = ward_labels(Z, k_values) if algorithm == "ward" else {}
        for k in k_values:
            found = ward[k] if ward else cluster_labels(Z, algorithm, k, settings, seed)
            labels[(algorithm, k)] = found
    silhouettes = silhouette_scores(Z, list(labels.values()))
    for ((algorithm, k), found), silhouette in zip(labels.items(), silhouettes, strict=True):
        rows.append(_measure(Z, found, algorithm, k, silhouette))
    metrics = pd.DataFrame(rows, columns=METRIC_COLUMNS)
    return ClusteringResult(
        metrics=metrics,
        labels=labels,
        n_components=int(pca.n_components_),
        explained_variance=float(pca.explained_variance_ratio_.sum()),
    )


def smallest_allowed_cluster(n_rows: int, settings: dict) -> int:
    """Number of children every cluster of a chosen solution must have (``min_cluster_share``)."""
    # Rounding first keeps exact products exact (0.05 * 140 is 7.000000000000001 in floats).
    return math.ceil(round(settings["min_cluster_share"] * n_rows, 9))


def select_k(metrics: pd.DataFrame, min_cluster_size: int) -> pd.DataFrame:
    """Choose k for every algorithm (ADR-004).

    Among the solutions whose smallest cluster has at least ``min_cluster_size`` children, the
    highest Silhouette wins and the smaller k on a tie. If an algorithm has no such solution, its
    highest Silhouette is returned with ``meets_min_size`` False.

    Parameters
    ----------
    metrics : pandas.DataFrame
        ``ClusteringResult.metrics``.
    min_cluster_size : int
        Smallest accepted cluster (``smallest_allowed_cluster``).

    Returns
    -------
    pandas.DataFrame
        One row per algorithm (the chosen k) with the extra column ``meets_min_size``, in the
        order the algorithms first appear.
    """
    valid = metrics.dropna(subset=["silhouette"])
    valid = valid.assign(meets_min_size=valid["min_cluster_size"] >= min_cluster_size)
    ranked = valid.sort_values(
        ["meets_min_size", "silhouette", "k"], ascending=[False, False, True], kind="stable"
    )
    chosen = ranked.groupby("algorithm", sort=False).head(1)
    order = {name: i for i, name in enumerate(metrics["algorithm"].unique())}
    chosen = chosen.sort_values("algorithm", key=lambda names: names.map(order), kind="stable")
    return chosen.reset_index(drop=True)


def _check_input(X: pd.DataFrame, cfg: dict, settings: dict) -> None:
    """Raise ``ValueError`` if ``X`` cannot be clustered."""
    forbidden = [col for col in (cfg["target"], cfg["id_column"]) if col in X.columns]
    if forbidden:
        raise ValueError(
            f"Column(s) {forbidden} must not be clustering inputs; the target is used only "
            "after clustering, for interpretation."
        )
    non_numeric = [col for col in X.columns if not pd.api.types.is_numeric_dtype(X[col])]
    if non_numeric:
        raise ValueError(f"Clustering needs numeric columns; non-numeric: {non_numeric}.")
    values = X.to_numpy(dtype=float)
    if not np.isfinite(values).all():
        raise ValueError("Clustering input has missing or infinite values; preprocess it first.")
    if len(X) <= settings["k_max"]:
        raise ValueError(f"Need more than k_max={settings['k_max']} rows, got {len(X)}.")


def _measure(Z: np.ndarray, found: np.ndarray, algorithm: str, k: int, silhouette: float) -> dict:
    """Cluster sizes and internal metrics for one labelling (metrics are NaN for one cluster)."""
    sizes = np.bincount(np.unique(found, return_inverse=True)[1])
    row = {
        "algorithm": algorithm,
        "k": k,
        "n_clusters_found": len(sizes),
        "min_cluster_size": int(sizes.min()),
        "max_cluster_size": int(sizes.max()),
        "silhouette": silhouette,
        "davies_bouldin": np.nan,
        "calinski_harabasz": np.nan,
    }
    if len(sizes) >= 2:
        row["davies_bouldin"] = float(davies_bouldin_score(Z, found))
        row["calinski_harabasz"] = float(calinski_harabasz_score(Z, found))
    return row
