"""Extension 1: teknikler fold'dan fold'a ve birbirleriyle aynı değişkenleri mi seçiyor?

RQ1'in seçim kaydını okur ve üç şey hesaplar:
- Fold içi Jaccard: aynı teknik ve k, 5 fold'un 10 çifti.
- Teknikler arası Jaccard: aynı fold ve k, 3 teknik çifti.
- Çekirdek küme: üç tekniğin konsensüs kümelerinin (ADR-004) kesişimi.
Her değer iki referansla birlikte verilir (TU-09, TU-10, TU-13):
- Rastgele küme: aynı büyüklükte rastgele seçilmiş kümeler.
- Karışık etiket: aynı seçim, etiketler her fold'un içinde karıştırılarak tekrarlanır. Hedefle
  bağ koptuğu için kalan benzerlik tekniğin kendi eğilimini gösterir.

Çalıştırma: python -m scripts.run_e1 --exp EXP-E1-01

Sahip: K4 (Kaan) | Tarih: 14 Aralık 2026
"""

from collections.abc import Iterable
from itertools import combinations
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import hypergeom

from src.common.io import load_config, load_raw
from src.common.preprocess import prepare_features
from src.evaluation.cv_runner import fold_series
from src.evaluation.registry import DONE, FAILED, finish_run, start_run
from src.rq1.consensus import BY_FOLDS, consensus_sets, read_selection_log, write_consensus_sets
from src.rq1.selection import DEFAULT_RQ1_CONFIG, load_rq1_settings, run_selection

BASE_CONFIG = "configs/shared/base.yaml"
# Values of the ``comparison`` column.
WITHIN, ACROSS = "within_technique", "across_techniques"
PAIR_KEYS = ["comparison", "technique_a", "technique_b", "k"]


def jaccard(a: Iterable[str], b: Iterable[str]) -> float:
    """Jaccard index of two feature sets: shared features / all different features.

    Raises
    ------
    ValueError
        If both sets are empty (the index is undefined).
    """
    a, b = set(a), set(b)
    if not a and not b:
        raise ValueError("The Jaccard index of two empty sets is undefined.")
    return len(a & b) / len(a | b)


def jaccard_pairs(log: pd.DataFrame, techniques: list[str], k_values: list[int]) -> pd.DataFrame:
    """Compare every pair of folds within a technique and every pair of techniques in a fold.

    Parameters
    ----------
    log : pandas.DataFrame
        Selection log (``LOG_COLUMNS`` in src/rq1/selection.py).
    techniques : list of str
        Techniques to compare.
    k_values : list of int
        Numbers of selected features.

    Returns
    -------
    pandas.DataFrame
        One row per pair: ``comparison``, ``technique_a``, ``technique_b``, ``k``, ``fold_a``,
        ``fold_b``, ``n_shared`` and ``jaccard``.
    """
    sets = {key: set(part) for key, part in log.groupby(["technique", "k", "fold"])["feature"]}
    folds = sorted(log["fold"].unique())
    pairs = [
        (WITHIN, technique, technique, k, fold_a, fold_b)
        for technique in techniques
        for k in k_values
        for fold_a, fold_b in combinations(folds, 2)
    ]
    pairs += [
        (ACROSS, technique_a, technique_b, k, fold, fold)
        for technique_a, technique_b in combinations(techniques, 2)
        for k in k_values
        for fold in folds
    ]
    rows = []
    for comparison, technique_a, technique_b, k, fold_a, fold_b in pairs:
        a, b = sets[(technique_a, k, fold_a)], sets[(technique_b, k, fold_b)]
        rows.append(
            (comparison, technique_a, technique_b, k, fold_a, fold_b, len(a & b), jaccard(a, b))
        )
    return pd.DataFrame(rows, columns=[*PAIR_KEYS, "fold_a", "fold_b", "n_shared", "jaccard"])


def expected_random_jaccard(n_features: int, k: int) -> float:
    """Exact mean Jaccard index of two independent random k-subsets of ``n_features`` features.

    The number of shared features is hypergeometric; x shared features give x / (2k - x).
    """
    shared = np.arange(k + 1)
    return float((hypergeom(n_features, k, k).pmf(shared) * shared / (2 * k - shared)).sum())


def simulate_random_jaccard(n_features: int, k: int, repeats: int, seed: int) -> np.ndarray:
    """Jaccard indices of ``repeats`` pairs of random k-subsets (same seed, same values)."""
    rng = np.random.default_rng([seed, k])
    shared = np.array(
        [
            len(
                np.intersect1d(
                    rng.choice(n_features, k, replace=False),
                    rng.choice(n_features, k, replace=False),
                    assume_unique=True,
                )
            )
            for _ in range(repeats)
        ]
    )
    return shared / (2 * k - shared)


def shuffled_labels(y: pd.Series, folds: pd.Series, seed: int, repeat: int) -> pd.Series:
    """Shuffle the labels inside every fold, so that each fold keeps its class counts."""
    rng = np.random.default_rng([seed, repeat])
    return y.groupby(folds).transform(lambda part: rng.permutation(part.to_numpy()))


def shuffled_selection(
    X: pd.DataFrame, y: pd.Series, folds: pd.Series, cfg: dict, rq1: dict, repeats: int
) -> pd.DataFrame:
    """Repeat the RQ1 selection with shuffled labels.

    Parameters
    ----------
    X : pandas.DataFrame
        Valid features before imputation (``prepare_features``).
    y : pandas.Series
        Target with the same index; only shuffled copies are used.
    folds : pandas.Series
        Fold of every row (``fold_series``).
    cfg : dict
        Shared configuration (``seed``).
    rq1 : dict
        RQ1 settings; exactly the settings of the real selection.
    repeats : int
        Number of shuffles (``shuffled_repeats``).

    Returns
    -------
    pandas.DataFrame
        The selection logs below each other with the extra column ``repeat`` (0, 1, ...).
    """
    logs = []
    for repeat in range(repeats):
        fake = shuffled_labels(y, folds, cfg["seed"], repeat)
        log = run_selection(X, fake, folds, cfg, "shuffled", rq1)
        logs.append(log.drop(columns="exp_id").assign(repeat=repeat))
    return pd.concat(logs, ignore_index=True)


def summarize_pairs(pairs: pd.DataFrame, n_features: int, repeats: int, seed: int) -> pd.DataFrame:
    """Average the pairs and put the random reference next to them.

    Parameters
    ----------
    pairs : pandas.DataFrame
        Output of ``jaccard_pairs``.
    n_features : int
        Number of valid features the techniques could choose from.
    repeats : int
        Number of random pairs (``random_repeats``).
    seed : int
        Shared seed.

    Returns
    -------
    pandas.DataFrame
        One row per comparison and k: ``n_pairs``, ``mean``, ``std``, ``min``, ``max``,
        ``random_expected`` (exact mean for random sets) and ``random_p95`` (95% of the random
        pairs are at or below this value).
    """
    table = pairs.groupby(PAIR_KEYS, sort=False)["jaccard"].agg(
        n_pairs="size", mean="mean", std="std", min="min", max="max"
    )
    table = table.reset_index()
    expected = {k: expected_random_jaccard(n_features, k) for k in table["k"].unique()}
    p95 = {
        k: float(np.quantile(simulate_random_jaccard(n_features, k, repeats, seed), 0.95))
        for k in table["k"].unique()
    }
    table["random_expected"] = table["k"].map(expected)
    table["random_p95"] = table["k"].map(p95)
    return table


def core_set(sets: pd.DataFrame) -> pd.DataFrame:
    """Features that are in the consensus set of every technique, for every k.

    Parameters
    ----------
    sets : pandas.DataFrame
        Output of ``consensus_sets``.

    Returns
    -------
    pandas.DataFrame
        Columns ``k``, ``feature``, ``mean_position`` (mean place in the consensus sets), one
        ``folds_<technique>`` column with the number of folds that selected the feature, and
        ``agreed_in_all`` (True if it met the minimum number of folds in every technique and was
        never only a fill-up). Best mean position first within each k.
    """
    techniques = list(sets["technique"].unique())
    table = sets.groupby(["k", "feature"]).agg(
        n_techniques=("technique", "nunique"),
        mean_position=("position", "mean"),
        agreed_in_all=("source", lambda source: bool((source == BY_FOLDS).all())),
    )
    folds = sets.pivot(index=["k", "feature"], columns="technique", values="n_folds")
    folds = folds[techniques].add_prefix("folds_")
    core = table[table["n_techniques"] == len(techniques)].join(folds).reset_index()
    core = core.astype({name: int for name in folds.columns})
    core = core.sort_values(["k", "mean_position", "feature"], ignore_index=True)
    return core[["k", "feature", "mean_position", *folds.columns, "agreed_in_all"]]


def core_set_sizes(core: pd.DataFrame, sets: pd.DataFrame, n_features: int) -> pd.DataFrame:
    """Size of the core set for every k, with the size expected for random sets.

    Independent random k-subsets of ``n_features`` features share ``n_features * (k /
    n_features) ** t`` features on average, where t is the number of techniques.
    """
    n_techniques = sets["technique"].nunique()
    k_values = sets["k"].drop_duplicates().tolist()
    groups = core.groupby("k")
    table = pd.DataFrame({"k": k_values})
    table["core_size"] = table["k"].map(groups.size()).fillna(0).astype(int)
    table["agreed_in_all"] = table["k"].map(groups["agreed_in_all"].sum()).fillna(0).astype(int)
    table["random_expected"] = n_features * (table["k"] / n_features) ** n_techniques
    return table


def add_shuffled_reference(
    summary: pd.DataFrame, sizes: pd.DataFrame, shuffled: pd.DataFrame, rq1: dict, n_folds: int
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Put the shuffled-label values next to the real ones.

    Parameters
    ----------
    summary : pandas.DataFrame
        Output of ``summarize_pairs``.
    sizes : pandas.DataFrame
        Output of ``core_set_sizes``.
    shuffled : pandas.DataFrame
        Output of ``shuffled_selection``.
    rq1 : dict
        RQ1 settings.
    n_folds : int
        Number of folds.

    Returns
    -------
    tuple of pandas.DataFrame
        Both tables with ``shuffled_mean`` and ``shuffled_max``: the average and the highest
        value over the shuffles.
    """
    means, cores = [], []
    for _, log in shuffled.groupby("repeat"):
        pairs = jaccard_pairs(log, rq1["techniques"], rq1["k_values"])
        means.append(pairs.groupby(PAIR_KEYS)["jaccard"].mean())
        core = core_set(consensus_sets(log, rq1, n_folds))
        cores.append(core.groupby("k").size().reindex(rq1["k_values"], fill_value=0))
    tables = []
    for table, values, keys in ((summary, means, PAIR_KEYS), (sizes, cores, ["k"])):
        over_repeats = pd.concat(values, axis=1)
        reference = pd.DataFrame(
            {
                "shuffled_mean": over_repeats.mean(axis=1),
                "shuffled_max": over_repeats.max(axis=1),
            }
        )
        tables.append(table.join(reference, on=keys))
    return tables[0], tables[1]


def stability_tables(
    log: pd.DataFrame,
    shuffled: pd.DataFrame,
    rq1: dict,
    e1: dict,
    n_features: int,
    n_folds: int,
    seed: int,
) -> dict[str, pd.DataFrame]:
    """Compute every Extension 1 table from the selection log.

    Parameters
    ----------
    log : pandas.DataFrame
        Selection log.
    shuffled : pandas.DataFrame
        Selection logs with shuffled labels (``shuffled_selection``).
    rq1 : dict
        RQ1 settings (``techniques``, ``k_values``, ``consensus``).
    e1 : dict
        Extension 1 settings (``random_repeats``).
    n_features : int
        Number of valid features.
    n_folds : int
        Number of folds.
    seed : int
        Shared seed.

    Returns
    -------
    dict of pandas.DataFrame
        ``pairs``, ``summary``, ``consensus``, ``core`` and ``core_sizes``.

    Raises
    ------
    ValueError
        If the log is incomplete (checked while building the consensus sets).
    """
    sets = consensus_sets(log, rq1, n_folds)
    pairs = jaccard_pairs(log, rq1["techniques"], rq1["k_values"])
    core = core_set(sets)
    summary = summarize_pairs(pairs, n_features, e1["random_repeats"], seed)
    sizes = core_set_sizes(core, sets, n_features)
    summary, sizes = add_shuffled_reference(summary, sizes, shuffled, rq1, n_folds)
    return {
        "pairs": pairs,
        "summary": summary,
        "consensus": sets,
        "core": core,
        "core_sizes": sizes,
    }


def load_e1_settings(cfg: dict) -> dict:
    """Read the Extension 1 settings named in ``paths.extension1_config``.

    Raises
    ------
    ValueError
        If ``random_repeats`` or ``shuffled_repeats`` is missing or not a positive whole number.
    """
    settings = load_config(cfg["paths"]["extension1_config"])
    for name in ("random_repeats", "shuffled_repeats"):
        value = settings.get(name)
        if not isinstance(value, int) or value < 1:
            raise ValueError(f"{name} must be a positive whole number, got {value!r}.")
    return settings


def result_paths(cfg: dict, exp_id: str) -> dict[str, Path]:
    """Output file of every table except ``consensus`` (``write_consensus_sets`` names it)."""
    raw, tables = Path(cfg["paths"]["results_raw"]), Path(cfg["paths"]["results_tables"])
    return {
        "pairs": raw / f"{exp_id}_pairs.csv",
        "shuffled": raw / f"{exp_id}_shuffled_selection.csv",
        "summary": tables / "e1_jaccard.csv",
        "core": tables / "core_set.csv",
        "core_sizes": tables / "core_set_sizes.csv",
    }


def run_stability(exp_id: str) -> dict[str, pd.DataFrame]:
    """Run the official Extension 1 experiment: registry row, tables and result files.

    Parameters
    ----------
    exp_id : str
        Experiment id, e.g. ``"EXP-E1-01"``.

    Returns
    -------
    dict of pandas.DataFrame
        The tables of ``stability_tables`` and ``shuffled`` (the selections with shuffled
        labels); ``core`` also has the dictionary description and domain of every feature.
    """
    cfg = load_config(BASE_CONFIG)
    rq1, e1 = load_rq1_settings(cfg), load_e1_settings(cfg)
    log = read_selection_log(cfg)
    raw = load_raw(cfg)
    X, y = prepare_features(raw, cfg)
    unknown = sorted(set(log["feature"]) - set(X.columns))
    if unknown:
        raise ValueError(f"The selection log has feature(s) outside the valid set: {unknown[:10]}.")
    paths = result_paths(cfg, exp_id)
    start_run(
        exp_id,
        f"selection stability, read from {log['exp_id'].iloc[0]}",
        cfg,
        config_paths=[
            BASE_CONFIG,
            cfg["paths"].get("rq1_config", DEFAULT_RQ1_CONFIG),
            cfg["paths"]["extension1_config"],
        ],
        n_samples=len(X),
        metrics_path=paths["summary"].as_posix(),
        output_path=paths["pairs"].as_posix(),
    )
    try:
        folds = fold_series(raw, cfg)
        shuffled = shuffled_selection(X, y, folds, cfg, rq1, e1["shuffled_repeats"])
        tables = stability_tables(log, shuffled, rq1, e1, X.shape[1], cfg["n_folds"], cfg["seed"])
        tables["shuffled"] = shuffled
        dictionary = pd.read_csv(cfg["paths"]["data_dictionary"], encoding="utf-8-sig")
        tables["core"] = tables["core"].merge(
            dictionary[["code", "description", "domain"]].rename(columns={"code": "feature"}),
            on="feature",
            how="left",
            validate="many_to_one",
        )
        write_consensus_sets(tables["consensus"], cfg)
        for name, path in paths.items():
            path.parent.mkdir(parents=True, exist_ok=True)
            table = tables[name].copy()
            table.insert(0, "exp_id", exp_id)
            table.to_csv(path, index=False, encoding="utf-8", lineterminator="\n")
    except Exception:
        finish_run(exp_id, cfg, status=FAILED)
        raise
    finish_run(exp_id, cfg, status=DONE)
    return tables
