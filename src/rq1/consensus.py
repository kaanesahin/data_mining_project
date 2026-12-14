"""Fold'lar arası konsensüs kümelerini kurar.

Seçim kaydında her teknik ve k için 5 fold'un 5 ayrı listesi vardır. Kümeleme ve Extension 1
tek liste ister. Kural (ADR-004): önce en az ``min_folds`` fold'da seçilenler, sonra diğerleri;
iki grup da fold'lar arası ortalama sıraya göre dizilir ve ilk k değişken alınır (TU-12).

Seçim kaydının sütunları src/rq1/selection.py'de (LOG_COLUMNS), ayarlar configs/rq1/rq1.yaml'da.

Kullanım:
    log = read_selection_log(cfg)
    sets = consensus_sets(log, load_rq1_settings(cfg), cfg["n_folds"])
    features = consensus_features(sets, "mi", 10)

Sahip: K4 (Kaan) | Tarih: 14 Aralık 2026
"""

from pathlib import Path

import numpy as np
import pandas as pd

from src.rq1.selection import DEFAULT_LOG_NAME, LOG_COLUMNS

CONSENSUS_COLUMNS = ["technique", "k", "position", "feature", "n_folds", "mean_rank", "source"]
DEFAULT_FILE_NAME = "consensus_sets.csv"
# Values of the ``source`` column.
BY_FOLDS, BY_MEAN_RANK = "min_folds", "mean_rank"


def read_selection_log(cfg: dict) -> pd.DataFrame:
    """Read the official selection log written by src/rq1/selection.py.

    Parameters
    ----------
    cfg : dict
        Shared configuration (``paths.results_raw``).

    Returns
    -------
    pandas.DataFrame
        The log with ``LOG_COLUMNS``.

    Raises
    ------
    FileNotFoundError
        If the selection experiment has not been run yet.
    ValueError
        If a column is missing or the rows do not come from exactly one experiment.
    """
    path = Path(cfg["paths"]["results_raw"]) / DEFAULT_LOG_NAME
    if not path.exists():
        raise FileNotFoundError(f"{path} not found; run the feature selection experiment first.")
    log = pd.read_csv(path)
    missing = [column for column in LOG_COLUMNS if column not in log.columns]
    if missing:
        raise ValueError(f"{path}: missing column(s) {missing}.")
    if log["exp_id"].nunique() != 1:
        raise ValueError(f"{path}: expected one exp_id, found {sorted(log['exp_id'].unique())}.")
    return log


def build_consensus(
    log: pd.DataFrame, technique: str, k: int, min_folds: int, n_folds: int
) -> pd.DataFrame:
    """Merge the lists of all folds into one list of exactly k features.

    A feature that a fold did not select counts as rank k + 1 in that fold. Features selected in
    at least ``min_folds`` folds come first, then the others; both groups are ordered by mean
    rank (ties: feature name) and the first k are kept.

    Parameters
    ----------
    log : pandas.DataFrame
        Selection log (``LOG_COLUMNS`` in src/rq1/selection.py).
    technique : str
        Selection technique, e.g. ``"mi"``.
    k : int
        Number of features selected in every fold, and the size of the consensus set.
    min_folds : int
        Number of folds that must agree.
    n_folds : int
        Number of folds in the log.

    Returns
    -------
    pandas.DataFrame
        ``CONSENSUS_COLUMNS``; ``source`` tells whether a feature met ``min_folds`` or was added
        by ``mean_rank``.

    Raises
    ------
    ValueError
        If ``min_folds`` is not between 1 and ``n_folds``, or the log does not have exactly k
        different features with ranks 1..k in each of the ``n_folds`` folds.
    """
    if not 1 <= min_folds <= n_folds:
        raise ValueError(f"min_folds must be between 1 and {n_folds}, got {min_folds}.")
    part = log[(log["technique"] == technique) & (log["k"] == k)]
    _check_lists(part, technique, k, n_folds)

    votes = part.groupby("feature")["rank"].agg(n_folds="size", rank_sum="sum").reset_index()
    missing_ranks = (n_folds - votes["n_folds"]) * (k + 1)
    votes["mean_rank"] = (votes["rank_sum"] + missing_ranks) / n_folds
    votes["source"] = np.where(votes["n_folds"] >= min_folds, BY_FOLDS, BY_MEAN_RANK)
    votes["second_group"] = votes["source"] == BY_MEAN_RANK
    chosen = votes.sort_values(["second_group", "mean_rank", "feature"]).head(k)
    chosen = chosen.assign(technique=technique, k=k, position=np.arange(1, k + 1))
    return chosen[CONSENSUS_COLUMNS].reset_index(drop=True)


def consensus_sets(log: pd.DataFrame, settings: dict, n_folds: int) -> pd.DataFrame:
    """Build the consensus set of every technique and k (12 sets with the current settings).

    Parameters
    ----------
    log : pandas.DataFrame
        Selection log.
    settings : dict
        RQ1 settings (``techniques``, ``k_values``, ``consensus``).
    n_folds : int
        Number of folds (``cfg["n_folds"]``).

    Returns
    -------
    pandas.DataFrame
        The sets below each other (``CONSENSUS_COLUMNS``).

    Raises
    ------
    ValueError
        If the fill rule is not ``mean_rank`` or the log is incomplete.
    """
    rule = settings["consensus"]
    if rule["fill"] != BY_MEAN_RANK:
        raise ValueError(f"Unknown fill rule {rule['fill']!r}; only {BY_MEAN_RANK!r} is supported.")
    parts = [
        build_consensus(log, technique, k, rule["min_folds"], n_folds)
        for technique in settings["techniques"]
        for k in settings["k_values"]
    ]
    return pd.concat(parts, ignore_index=True)


def consensus_features(sets: pd.DataFrame, technique: str, k: int) -> list[str]:
    """Feature names of one consensus set, in order.

    Raises
    ------
    ValueError
        If the table has no such set.
    """
    part = sets[(sets["technique"] == technique) & (sets["k"] == k)]
    if part.empty:
        raise ValueError(f"No consensus set for technique {technique!r} and k = {k}.")
    return part.sort_values("position")["feature"].tolist()


def write_consensus_sets(sets: pd.DataFrame, cfg: dict) -> Path:
    """Write the sets to ``paths.results_tables`` and return the file path."""
    path = Path(cfg["paths"]["results_tables"]) / DEFAULT_FILE_NAME
    path.parent.mkdir(parents=True, exist_ok=True)
    sets[CONSENSUS_COLUMNS].to_csv(path, index=False, encoding="utf-8", lineterminator="\n")
    return path


def _check_lists(part: pd.DataFrame, technique: str, k: int, n_folds: int) -> None:
    """Raise ``ValueError`` unless every fold has one complete list of k features."""
    name = f"technique {technique!r}, k = {k}"
    if part["fold"].nunique() != n_folds:
        raise ValueError(f"{name}: expected {n_folds} folds, found {part['fold'].nunique()}.")
    for fold, group in part.groupby("fold"):
        complete = sorted(group["rank"]) == list(range(1, k + 1))
        if not complete or group["feature"].duplicated().any():
            raise ValueError(f"{name}, fold {fold}: needs {k} different features ranked 1..{k}.")
