"""Resmi kümeleme deneylerini çalıştırır ve sonuç dosyalarını yazar.

EXP-BASE-CLU-01: 778 geçerli değişken, 1978 çocuk, her algoritma ve her k. Her algoritma için
seçilen k'nın profilleri, flourishing oranları ve yaş formu dağılımı çıkarılır. Kümelemede
eğitim/test ayrımı yoktur; hedef yalnızca kümeler oluştuktan sonra kullanılır (ADR-004).

EXP-BASE-CLU-02: ek (keşif amaçlı) analiz. EXP-BASE-CLU-01'in kümeleri yaş formunu gösterdiği
için, en az bir yaş formuna hiç sorulmayan değişkenler çıkarılır ve aynı işlem tekrarlanır.
RQ1 karşılaştırmasında kullanılmaz.

Çalıştırma: python -m scripts.run_baseline --exp EXP-BASE-CLU-01

Sahip: K4 (Kaan) | Tarih: 14 Aralık 2026
"""

from collections.abc import Callable
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import adjusted_rand_score

from src.clustering.profiles import cluster_profiles, flourishing_by_cluster
from src.clustering.runner import (
    load_clustering_settings,
    run_clustering,
    select_k,
    smallest_allowed_cluster,
)
from src.common.io import load_config, load_raw
from src.common.preprocess import prepare_features, preprocessor_for
from src.evaluation.registry import DONE, FAILED, finish_run, start_run

BASE_CONFIG = "configs/shared/base.yaml"
FULL_SET_SCOPE = "full valid set clustering: kmeans, ward, gmm"
SHARED_SCOPE = "exploratory clustering: only questions asked in every age form"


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
        (chosen k, one row per algorithm and child), ``profiles``, ``flourishing`` and
        ``age_forms`` (chosen k).
    """
    make_preprocessor = make_preprocessor or preprocessor_for
    # Clustering has no training/test split, so the preprocessor is fitted on all children.
    Z = make_preprocessor(list(X.columns), cfg).fit_transform(X)
    result = run_clustering(Z, cfg, settings)
    summary = select_k(result.metrics, smallest_allowed_cluster(len(X), settings))
    age_form = X[settings["age_form_column"]]

    labels, profiles, flourishing, age_forms, age_form_ari = [], [], [], [], []
    for algorithm, k in zip(summary["algorithm"], summary["k"], strict=True):
        found = result.labels[(algorithm, k)]
        key = {"algorithm": algorithm, "k": k}
        labels.append(_with_key(pd.DataFrame({"id": ids.to_numpy(), "cluster": found}), key))
        profiles.append(_with_key(cluster_profiles(Z, found, settings["profile_top_n"]), key))
        flourishing.append(_with_key(flourishing_by_cluster(found, y), key))
        age_forms.append(_with_key(age_form_by_cluster(found, age_form), key))
        age_form_ari.append(float(adjusted_rand_score(age_form, found)))

    summary["n_components"] = result.n_components
    summary["explained_variance"] = result.explained_variance
    summary["age_form_ari"] = age_form_ari
    allowed = summary.loc[summary["meets_min_size"], "silhouette"]
    summary["headline"] = summary.index == (allowed.idxmax() if len(allowed) else -1)
    return {
        "metrics": result.metrics,
        "summary": summary,
        "labels": pd.concat(labels, ignore_index=True).rename(columns={"id": cfg["id_column"]}),
        "profiles": pd.concat(profiles, ignore_index=True),
        "flourishing": pd.concat(flourishing, ignore_index=True),
        "age_forms": pd.concat(age_forms, ignore_index=True),
    }


def age_form_by_cluster(labels: np.ndarray, age_form: pd.Series) -> pd.DataFrame:
    """Count the children of every survey age form in every cluster.

    Many questions are asked in one age form only, so clusters may reflect the form instead of
    the children's situation; this table makes that visible.

    Parameters
    ----------
    labels : numpy.ndarray
        One cluster label per child.
    age_form : pandas.Series
        Survey age form in the same row order.

    Returns
    -------
    pandas.DataFrame
        Columns ``cluster``, ``age_form``, ``n`` and ``share`` (within the cluster); pairs
        without children are listed with 0.
    """
    counts = pd.crosstab(
        pd.Series(np.asarray(labels), name="cluster"),
        pd.Series(age_form.to_numpy(), name="age_form"),
    )
    table = counts.stack().rename("n").reset_index()
    table["share"] = table["n"] / table.groupby("cluster")["n"].transform("sum")
    return table


def form_specific_features(X: pd.DataFrame, cfg: dict, settings: dict) -> pd.DataFrame:
    """Find the features that were not asked at all in at least one survey age form.

    Parameters
    ----------
    X : pandas.DataFrame
        Valid features before imputation (``prepare_features``), with the age form column.
    cfg : dict
        Shared configuration (``special_codes.not_applicable_value``).
    settings : dict
        Clustering settings (``age_form_column``).

    Returns
    -------
    pandas.DataFrame
        One row per feature that is "not applicable" for every child of some age form: column
        ``feature`` and the not-applicable share in every form (``form_<value>``).
    """
    not_applicable = X == cfg["special_codes"]["not_applicable_value"]
    shares = not_applicable.groupby(X[settings["age_form_column"]]).mean().T
    shares.columns = [f"form_{form}" for form in shares.columns]
    never_asked = shares[(shares == 1).any(axis=1)]
    return never_asked.rename_axis(index="feature").reset_index()


def result_paths(cfg: dict, exp_id: str, prefix: str) -> dict[str, Path]:
    """Output file of every result table; ``prefix`` starts the names of the report tables."""
    raw, tables = Path(cfg["paths"]["results_raw"]), Path(cfg["paths"]["results_tables"])
    return {
        "metrics": raw / f"{exp_id}_metrics.csv",
        "labels": raw / f"{exp_id}_labels.csv",
        "summary": tables / f"{prefix}.csv",
        "profiles": tables / f"{prefix}_profiles.csv",
        "flourishing": tables / f"{prefix}_flourishing.csv",
        "age_forms": tables / f"{prefix}_age_forms.csv",
        "excluded": tables / f"{prefix}_excluded_features.csv",
    }


def run_full_set_clustering(exp_id: str) -> dict[str, pd.DataFrame]:
    """Cluster with all valid features (EXP-BASE-CLU-01); see ``_run_official``."""
    return _run_official(exp_id, FULL_SET_SCOPE, "clu_full", drop_form_specific=False)


def run_shared_questions_clustering(exp_id: str) -> dict[str, pd.DataFrame]:
    """Cluster with the questions asked in every age form (EXP-BASE-CLU-02, exploratory)."""
    return _run_official(exp_id, SHARED_SCOPE, "clu_shared", drop_form_specific=True)


def _run_official(
    exp_id: str, scope: str, prefix: str, drop_form_specific: bool
) -> dict[str, pd.DataFrame]:
    """Run one official clustering: registry row, tables and result files.

    Parameters
    ----------
    exp_id : str
        Experiment id written to the registry and to every result row.
    scope : str
        Short description for the registry.
    prefix : str
        Start of the report table names.
    drop_form_specific : bool
        Leave out ``form_specific_features`` and write them as the table ``excluded``.

    Returns
    -------
    dict of pandas.DataFrame
        The tables of ``clustering_tables`` (and ``excluded``).
    """
    cfg = load_config(BASE_CONFIG)
    settings = load_clustering_settings(cfg)
    raw = load_raw(cfg)
    X, y = prepare_features(raw, cfg)
    paths = result_paths(cfg, exp_id, prefix)
    start_run(
        exp_id,
        scope,
        cfg,
        config_paths=[BASE_CONFIG, cfg["paths"]["clustering_config"]],
        n_samples=len(X),
        metrics_path=paths["summary"].as_posix(),
        output_path=paths["labels"].as_posix(),
    )
    try:
        excluded = form_specific_features(X, cfg, settings) if drop_form_specific else None
        if excluded is not None:
            X = X.drop(columns=excluded["feature"])
        tables = clustering_tables(X, y, raw[cfg["id_column"]], cfg, settings)
        if excluded is not None:
            tables["excluded"] = excluded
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


def _with_key(table: pd.DataFrame, key: dict) -> pd.DataFrame:
    """Copy of ``table`` with constant key columns in front."""
    return pd.concat([pd.DataFrame(key, index=table.index), table], axis=1)
