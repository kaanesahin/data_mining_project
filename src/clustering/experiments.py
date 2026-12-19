"""Resmi kümeleme deneylerini çalıştırır ve sonuç dosyalarını yazar.

EXP-BASE-CLU-01: bütün geçerli değişkenler, bütün çocuklar, her algoritma ve her k. Her
algoritma için seçilen k'nın profilleri ve flourishing oranları çıkarılır. Kümelemede
eğitim/test ayrımı yoktur; hedef yalnızca kümeler oluştuktan sonra kullanılır (ADR-004).

EXP-RQ1-CLU-01: aynı işlem 12 konsensüs kümesiyle (3 teknik × 10, 25, 50, 100 değişken).
Kümeler, aynı algoritmanın tam kümedeki kümeleriyle karşılaştırılır. İki varyant vardır:
``fixed`` tam kümede seçilen k'yı kullanır ve hükmü verir, ``reselected`` k'yı yeniden seçer.

Çalıştırma: python -m scripts.run_baseline --exp EXP-BASE-CLU-01
            python -m scripts.run_rq1 --exp EXP-RQ1-CLU-01

Sahip: K4 (Kaan) | Tarih: 14 Aralık 2026 (veri sürümü 2: 17 Aralık 2026)
"""

from collections.abc import Callable
from pathlib import Path

import numpy as np
import pandas as pd

from src.clustering.profiles import (
    cluster_profiles,
    compare_clusterings,
    flourishing_by_cluster,
    match_clusters,
)
from src.clustering.runner import (
    load_clustering_settings,
    run_clustering,
    select_k,
    smallest_allowed_cluster,
)
from src.common.io import load_config, load_raw
from src.common.preprocess import prepare_features, preprocessor_for
from src.evaluation.registry import DONE, FAILED, finish_run, start_run
from src.rq1.consensus import consensus_features, consensus_sets, read_selection_log
from src.rq1.selection import DEFAULT_RQ1_CONFIG, load_rq1_settings

BASE_CONFIG = "configs/shared/base.yaml"
FULL_SET_ID = "EXP-BASE-CLU-01"
FULL_SET_SCOPE = "full valid set clustering: kmeans, ward, gmm"
RQ1_SCOPE = "RQ1 clustering on 12 consensus sets, compared with the full-set clusters"
# Values of the ``variant`` column (ADR-004): the fixed k gives the verdict.
FIXED, RESELECTED = "fixed", "reselected"
# Values of ``smallest_comparable`` when there is no such set or no verdict.
NONE, NO_VERDICT = "none", "no verdict"


def clustering_tables(
    X: pd.DataFrame,
    y: pd.Series,
    ids: pd.Series,
    cfg: dict,
    settings: dict,
    make_preprocessor: Callable | None = None,
) -> dict[str, pd.DataFrame]:
    """Cluster the children and describe the chosen clusters of every algorithm.

    Parameters
    ----------
    X : pandas.DataFrame
        Valid features before imputation (``prepare_features``).
    y : pandas.Series
        Binary target in the same row order; used only after the clusters exist.
    ids : pandas.Series
        Child ids in the same row order.
    cfg : dict
        Shared configuration.
    settings : dict
        Clustering settings (``load_clustering_settings``).
    make_preprocessor : callable or None
        ``f(columns, cfg) -> transformer``; ``preprocessor_for`` when ``None``.

    Returns
    -------
    dict of pandas.DataFrame
        ``metrics`` (every algorithm and k), ``summary`` (chosen k per algorithm; ``headline``
        marks the highest Silhouette among the algorithms with ``meets_min_size``), ``labels``
        (chosen k, one row per algorithm and child), ``profiles`` and ``flourishing``
        (chosen k).
    """
    make_preprocessor = make_preprocessor or preprocessor_for
    # Clustering has no training/test split, so the preprocessor is fitted on all children.
    Z = make_preprocessor(list(X.columns), cfg).fit_transform(X)
    result = run_clustering(Z, cfg, settings)
    summary = select_k(result.metrics, smallest_allowed_cluster(len(X), settings))

    labels, profiles, flourishing = [], [], []
    for algorithm, k in zip(summary["algorithm"], summary["k"], strict=True):
        found = result.labels[(algorithm, k)]
        key = {"algorithm": algorithm, "k": k}
        labels.append(_with_key(pd.DataFrame({"id": ids.to_numpy(), "cluster": found}), key))
        profiles.append(_with_key(cluster_profiles(Z, found, settings["profile_top_n"]), key))
        flourishing.append(_with_key(flourishing_by_cluster(found, y), key))

    summary["n_components"] = result.n_components
    summary["explained_variance"] = result.explained_variance
    allowed = summary.loc[summary["meets_min_size"], "silhouette"]
    summary["headline"] = summary.index == (allowed.idxmax() if len(allowed) else -1)
    return {
        "metrics": result.metrics,
        "summary": summary,
        "labels": pd.concat(labels, ignore_index=True).rename(columns={"id": cfg["id_column"]}),
        "profiles": pd.concat(profiles, ignore_index=True),
        "flourishing": pd.concat(flourishing, ignore_index=True),
    }


def result_paths(cfg: dict, exp_id: str) -> dict[str, Path]:
    """Output file of every table returned by ``clustering_tables``."""
    raw, tables = Path(cfg["paths"]["results_raw"]), Path(cfg["paths"]["results_tables"])
    return {
        "metrics": raw / f"{exp_id}_metrics.csv",
        "labels": raw / f"{exp_id}_labels.csv",
        "summary": tables / "clu_full.csv",
        "profiles": tables / "clu_full_profiles.csv",
        "flourishing": tables / "clu_full_flourishing.csv",
    }


def run_full_set_clustering(exp_id: str) -> dict[str, pd.DataFrame]:
    """Run the official full-set clustering: registry row, tables and result files.

    Parameters
    ----------
    exp_id : str
        Experiment id written to the registry and to every result row (``"EXP-BASE-CLU-01"``).

    Returns
    -------
    dict of pandas.DataFrame
        The tables of ``clustering_tables``.
    """
    cfg = load_config(BASE_CONFIG)
    settings = load_clustering_settings(cfg)
    raw = load_raw(cfg)
    X, y = prepare_features(raw, cfg)
    return _run_official(
        exp_id,
        FULL_SET_SCOPE,
        cfg,
        [BASE_CONFIG, cfg["paths"]["clustering_config"]],
        len(X),
        result_paths(cfg, exp_id),
        lambda: clustering_tables(X, y, raw[cfg["id_column"]], cfg, settings),
    )


def read_full_set(cfg: dict, ids: pd.Series) -> dict[str, dict]:
    """Read the chosen full-set clusters of every algorithm (the reference of RQ1).

    Parameters
    ----------
    cfg : dict
        Shared configuration.
    ids : pandas.Series
        Child ids of the current data.

    Returns
    -------
    dict
        Algorithm -> ``k``, ``labels`` (in the order of ``ids``), ``meets_min_size`` and
        ``headline``.

    Raises
    ------
    FileNotFoundError
        If EXP-BASE-CLU-01 has not been run yet.
    ValueError
        If its labels do not cover exactly the children of the current data.
    """
    paths = result_paths(cfg, FULL_SET_ID)
    if not (paths["summary"].exists() and paths["labels"].exists()):
        raise FileNotFoundError(f"{paths['summary']} not found; run {FULL_SET_ID} first.")
    labels = pd.read_csv(paths["labels"])
    reference = {}
    for row in pd.read_csv(paths["summary"]).itertuples():
        part = labels[labels["algorithm"] == row.algorithm].set_index(cfg["id_column"])["cluster"]
        if not part.index.is_unique or set(part.index) != set(ids):
            raise ValueError(f"{FULL_SET_ID} labels do not cover the children of the current data.")
        reference[row.algorithm] = {
            "k": int(row.k),
            "labels": part.loc[ids].to_numpy(),
            "meets_min_size": bool(row.meets_min_size),
            "headline": bool(row.headline),
        }
    return reference


def reduced_set_tables(
    X: pd.DataFrame,
    y: pd.Series,
    ids: pd.Series,
    sets: pd.DataFrame,
    reference: dict[str, dict],
    cfg: dict,
    settings: dict,
    make_preprocessor: Callable | None = None,
) -> dict[str, pd.DataFrame]:
    """Cluster every consensus set and compare it with the full-set clusters (ADR-004).

    Parameters
    ----------
    X : pandas.DataFrame
        Valid features before imputation.
    y : pandas.Series
        Binary target; used only after the clusters exist.
    ids : pandas.Series
        Child ids in the same row order.
    sets : pandas.DataFrame
        Consensus sets (``consensus_sets``); their column ``k`` is the number of features.
    reference : dict
        Output of ``read_full_set``.
    cfg, settings : dict
        Shared configuration and clustering settings.
    make_preprocessor : callable or None
        ``f(columns, cfg) -> transformer``; ``preprocessor_for`` when ``None``.

    Returns
    -------
    dict of pandas.DataFrame
        ``comparison`` (two variants per technique, number of features and algorithm),
        ``summary`` (smallest comparable set per technique and algorithm), ``metrics`` (every
        solution), ``flourishing`` (fixed variant, with the matching full-set cluster) and
        ``labels`` (fixed variant, one column per solution).
    """
    make_preprocessor = make_preprocessor or preprocessor_for
    min_size = smallest_allowed_cluster(len(X), settings)
    comparison, metrics, flourishing, labels = [], [], [], {cfg["id_column"]: ids.to_numpy()}
    for technique, n_features in sets[["technique", "k"]].drop_duplicates().itertuples(index=False):
        columns = consensus_features(sets, technique, n_features)
        Z = make_preprocessor(columns, cfg).fit_transform(X[columns])
        result = run_clustering(Z, cfg, settings)
        key = {"technique": technique, "n_features": int(n_features)}
        metrics.append(_with_key(result.metrics, key))
        solutions = {(row["algorithm"], row["k"]): row for row in result.metrics.to_dict("records")}
        reselected = select_k(result.metrics, min_size).set_index("algorithm")["k"]
        for algorithm, full in reference.items():
            for variant, k in ((FIXED, full["k"]), (RESELECTED, int(reselected[algorithm]))):
                found = result.labels[(algorithm, k)]
                verdict = compare_clusterings(
                    full["labels"], found, y, settings["comparable_min_ari"]
                )
                if variant == RESELECTED or not full["meets_min_size"]:
                    verdict["comparable"] = None
                solution = solutions[(algorithm, k)]
                comparison.append(
                    {
                        **key,
                        "headline": full["headline"],
                        "variant": variant,
                        **solution,
                        "meets_min_size": solution["min_cluster_size"] >= min_size,
                        "n_components": result.n_components,
                        "full_set_meets_min_size": full["meets_min_size"],
                        **verdict,
                    }
                )
            found = result.labels[(algorithm, full["k"])]
            labels[f"{technique}_{n_features}_{algorithm}"] = found
            rates = flourishing_by_cluster(found, y)
            rates["full_set_cluster"] = _matching_cluster(full["labels"], found, rates["cluster"])
            flourishing.append(_with_key(rates, {**key, "algorithm": algorithm, "k": full["k"]}))
    comparison = pd.DataFrame(comparison)
    return {
        "summary": smallest_comparable(comparison),
        "comparison": comparison,
        "metrics": pd.concat(metrics, ignore_index=True),
        "flourishing": pd.concat(flourishing, ignore_index=True),
        "labels": pd.DataFrame(labels),
    }


def smallest_comparable(comparison: pd.DataFrame) -> pd.DataFrame:
    """Smallest comparable number of features for every technique and algorithm.

    ``"none"`` if no set is comparable; ``"no verdict"`` if the full-set clusters of the
    algorithm do not meet the minimum cluster size (ADR-004).
    """
    rows = []
    fixed = comparison[comparison["variant"] == FIXED]
    for (technique, algorithm), part in fixed.groupby(["technique", "algorithm"], sort=False):
        comparable = part.loc[part["comparable"].eq(True), "n_features"]
        answer = NONE if len(comparable) == 0 else int(comparable.min())
        if not part["full_set_meets_min_size"].all():
            answer = NO_VERDICT
        rows.append(
            {
                "technique": technique,
                "algorithm": algorithm,
                "headline": bool(part["headline"].iloc[0]),
                "smallest_comparable": answer,
                "highest_ari": float(part["ari"].max()),
            }
        )
    return pd.DataFrame(rows)


def rq1_paths(cfg: dict, exp_id: str) -> dict[str, Path]:
    """Output file of every table returned by ``reduced_set_tables``."""
    raw, tables = Path(cfg["paths"]["results_raw"]), Path(cfg["paths"]["results_tables"])
    return {
        "comparison": tables / "clu_rq1.csv",
        "summary": tables / "clu_rq1_answer.csv",
        "flourishing": tables / "clu_rq1_flourishing.csv",
        "metrics": raw / f"{exp_id}_metrics.csv",
        "labels": raw / f"{exp_id}_labels.csv",
    }


def run_rq1_clustering(exp_id: str) -> dict[str, pd.DataFrame]:
    """Run the official reduced-set clustering (EXP-RQ1-CLU-01).

    Needs the results of EXP-RQ1-SEL-01 and EXP-BASE-CLU-01.

    Parameters
    ----------
    exp_id : str
        Experiment id written to the registry and to every result row.

    Returns
    -------
    dict of pandas.DataFrame
        The tables of ``reduced_set_tables``.
    """
    cfg = load_config(BASE_CONFIG)
    settings, rq1 = load_clustering_settings(cfg), load_rq1_settings(cfg)
    raw = load_raw(cfg)
    ids = raw[cfg["id_column"]]
    X, y = prepare_features(raw, cfg)
    sets = consensus_sets(read_selection_log(cfg), rq1, cfg["n_folds"])
    reference = read_full_set(cfg, ids)
    return _run_official(
        exp_id,
        RQ1_SCOPE,
        cfg,
        [
            BASE_CONFIG,
            cfg["paths"]["clustering_config"],
            cfg["paths"].get("rq1_config", DEFAULT_RQ1_CONFIG),
        ],
        len(X),
        rq1_paths(cfg, exp_id),
        lambda: reduced_set_tables(X, y, ids, sets, reference, cfg, settings),
    )


def _run_official(
    exp_id: str,
    scope: str,
    cfg: dict,
    config_paths: list[str],
    n_samples: int,
    paths: dict[str, Path],
    build: Callable[[], dict[str, pd.DataFrame]],
) -> dict[str, pd.DataFrame]:
    """Register a run, build its tables and write every table to its path."""
    start_run(
        exp_id,
        scope,
        cfg,
        config_paths=config_paths,
        n_samples=n_samples,
        metrics_path=paths["summary"].as_posix(),
        output_path=paths["labels"].as_posix(),
    )
    try:
        tables = build()
        for name, table in tables.items():
            paths[name].parent.mkdir(parents=True, exist_ok=True)
            _with_key(table, {"exp_id": exp_id}).to_csv(
                paths[name], index=False, encoding="utf-8", lineterminator="\n"
            )
    except Exception:
        finish_run(exp_id, cfg, status=FAILED)
        raise
    finish_run(exp_id, cfg, status=DONE)
    return tables


def _matching_cluster(reference: np.ndarray, found: np.ndarray, clusters: pd.Series) -> list:
    """Full-set cluster that shares most children with each cluster (None if k differs)."""
    if len(np.unique(reference)) != len(np.unique(found)):
        return [None] * len(clusters)
    partner = {own: full for full, own in match_clusters(reference, found).items()}
    return [partner[cluster] for cluster in clusters]


def _with_key(table: pd.DataFrame, key: dict) -> pd.DataFrame:
    """Copy of ``table`` with constant key columns in front."""
    return pd.concat([pd.DataFrame(key, index=table.index), table], axis=1)
