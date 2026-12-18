"""RQ1 değişken seçimini yapar.

Mutual Information, L1-cezalı Logistic Regression ve Random Forest önemiyle
ilk k değişkeni seçer; seçim yalnızca o fold'un eğitim satırlarında yapılır
(ADR-003, TU-07, TU-08). Ayarlar configs/rq1/rq1.yaml'dan, seed base.yaml'dan okunur.

Seçim kaydı (Extension 1 ve konsensüs bunu okur), her satır bir seçilen değişken:
    exp_id, fold, technique, k, rank, feature, score

Kullanım:
    X, y = prepare_features(load_raw(cfg), cfg)
    log = run_selection(X, y, fold_series(raw, cfg), cfg, exp_id="EXP-RQ1-SEL-01")

Sahip: K2 (Osman) | Issue: #19 | Tarih: 13 Aralık 2026
"""

import warnings
from collections.abc import Callable, Iterable
from pathlib import Path

import numpy as np
import pandas as pd
import yaml
from sklearn.ensemble import RandomForestClassifier
from sklearn.feature_selection import mutual_info_classif
from sklearn.linear_model import LogisticRegression

from src.common.preprocess import CATEGORICAL, load_feature_types, preprocessor_for

# Used when base.yaml has no paths.rq1_config entry.
DEFAULT_RQ1_CONFIG = "configs/rq1/rq1.yaml"
TECHNIQUES = ("mi", "l1", "rf")
LOG_COLUMNS = ["exp_id", "fold", "technique", "k", "rank", "feature", "score"]
DEFAULT_LOG_NAME = "selection_log.csv"


def load_rq1_settings(cfg: dict) -> dict:
    """Read and check the RQ1 settings.

    Parameters
    ----------
    cfg : dict
        Shared configuration; ``paths.rq1_config`` is used if present, otherwise
        ``configs/rq1/rq1.yaml``.

    Returns
    -------
    dict
        Contents of rq1.yaml (``techniques``, ``k_values``, ``l1``, ``rf``, ``consensus``).

    Raises
    ------
    ValueError
        If a technique is unknown or a k value is not a positive whole number.
    """
    path = Path(cfg.get("paths", {}).get("rq1_config", DEFAULT_RQ1_CONFIG))
    with open(path, encoding="utf-8") as fh:
        settings = yaml.safe_load(fh)
    unknown = sorted(set(settings["techniques"]) - set(TECHNIQUES))
    if unknown:
        raise ValueError(f"{path}: unknown technique(s) {unknown}; allowed: {list(TECHNIQUES)}.")
    bad_k = [k for k in settings["k_values"] if not isinstance(k, int) or k < 1]
    if bad_k:
        raise ValueError(f"{path}: k values must be positive whole numbers, got {bad_k}.")
    return settings


def _check_k(k: int, n_features: int) -> None:
    if not isinstance(k, (int, np.integer)) or k < 1:
        raise ValueError(f"k must be a positive whole number, got {k!r}.")
    if k > n_features:
        raise ValueError(f"k = {k} is larger than the number of features ({n_features}).")


def mi_scores(
    X: pd.DataFrame, y: pd.Series, seed: int, discrete: Iterable[str] | None = None
) -> pd.Series:
    """Mutual information of every feature with the target (higher = more important).

    Features named in ``discrete`` are treated as categorical (their distinct values are the
    categories); the others use scikit-learn's k-nearest-neighbour estimator for continuous data.
    """
    discrete = set(discrete or [])
    mask = np.array([column in discrete for column in X.columns]) if discrete else False
    with warnings.catch_warnings():
        # Scaled category codes are floats; scikit-learn warns about that but counts them right.
        warnings.filterwarnings("ignore", message="Clustering metrics expects discrete values")
        scores = mutual_info_classif(
            X.to_numpy(), np.asarray(y), discrete_features=mask, random_state=seed
        )
    return pd.Series(scores, index=X.columns, name="score")


def rf_scores(X: pd.DataFrame, y: pd.Series, seed: int, n_estimators: int) -> pd.Series:
    """Random Forest impurity importance of every feature (higher = more important)."""
    forest = RandomForestClassifier(n_estimators=n_estimators, random_state=seed, n_jobs=-1)
    forest.fit(X.to_numpy(), np.asarray(y))
    return pd.Series(forest.feature_importances_, index=X.columns, name="score")


def l1_scores(X: pd.DataFrame, y: pd.Series, k: int, seed: int, l1: dict) -> pd.Series:
    """Absolute L1-LR coefficients at the smallest C on the path with at least k non-zero ones.

    C starts at ``l1["c_start"]`` and is multiplied by ``l1["c_factor"]`` until at least ``k``
    coefficients are non-zero (at most ``l1["c_max_steps"]`` fits). If that never happens, the
    last fit is used and a warning is given; the ranking then also contains zero scores.

    Parameters
    ----------
    X, y : training rows of one fold (already preprocessed).
    k : int
        Number of features that must get a non-zero coefficient.
    seed : int
        random_state of the solver.
    l1 : dict
        The ``l1`` section of rq1.yaml.

    Returns
    -------
    pandas.Series
        |coefficient| per feature.
    """
    c_value = float(l1["c_start"])
    coefs = np.zeros(X.shape[1])
    for _ in range(int(l1["c_max_steps"])):
        model = LogisticRegression(
            C=c_value,
            l1_ratio=1.0,
            solver="liblinear",
            max_iter=int(l1["max_iter"]),
            random_state=seed,
        )
        model.fit(X.to_numpy(), np.asarray(y))
        coefs = np.abs(model.coef_.ravel())
        if np.count_nonzero(coefs) >= k:
            break
        c_value *= float(l1["c_factor"])
    else:
        warnings.warn(
            f"l1: fewer than k = {k} non-zero coefficients after {l1['c_max_steps']} steps "
            f"(last C = {c_value:g}); ranking includes zero scores.",
            RuntimeWarning,
            stacklevel=2,
        )
    return pd.Series(coefs, index=X.columns, name="score")


def top_k(scores: pd.Series, k: int) -> pd.DataFrame:
    """The k highest-scoring features; ties keep the column order.

    Returns
    -------
    pandas.DataFrame
        Columns ``rank`` (1 = best), ``feature``, ``score``; exactly k rows.
    """
    _check_k(k, len(scores))
    order = np.argsort(-scores.to_numpy(), kind="stable")[:k]
    return pd.DataFrame(
        {
            "rank": np.arange(1, k + 1),
            "feature": scores.index[order].tolist(),
            "score": scores.to_numpy()[order],
        }
    )


def select_features(
    X: pd.DataFrame,
    y: pd.Series,
    technique: str,
    k_values: Iterable[int],
    settings: dict,
    seed: int,
    discrete: Iterable[str] | None = None,
) -> pd.DataFrame:
    """Select the top k features with one technique for every k (one fold's training rows).

    MI and RF scores do not depend on k and are computed once; L1 runs its C path once per k.

    Parameters
    ----------
    X : pandas.DataFrame
        Preprocessed training rows (no missing values).
    y : pandas.Series
        Target of the same rows.
    technique : str
        ``"mi"``, ``"l1"`` or ``"rf"``.
    k_values : iterable of int
        Numbers of features to keep.
    settings : dict
        RQ1 settings (``load_rq1_settings``).
    seed : int
        Shared seed.
    discrete : iterable of str or None
        Categorical features, used only by ``"mi"`` (see ``mi_scores``).

    Returns
    -------
    pandas.DataFrame
        Columns ``technique``, ``k``, ``rank``, ``feature``, ``score``.

    Raises
    ------
    ValueError
        If the technique is unknown or a k is not between 1 and the number of features.
    """
    if technique not in TECHNIQUES:
        raise ValueError(f"Unknown technique {technique!r}; allowed: {list(TECHNIQUES)}.")
    k_values = list(k_values)
    for k in k_values:
        _check_k(k, X.shape[1])
    if technique == "mi":
        shared = mi_scores(X, y, seed, discrete)
    elif technique == "rf":
        shared = rf_scores(X, y, seed, int(settings["rf"]["n_estimators"]))
    parts = []
    for k in k_values:
        scores = l1_scores(X, y, k, seed, settings["l1"]) if technique == "l1" else shared
        part = top_k(scores, k)
        part.insert(0, "k", k)
        part.insert(0, "technique", technique)
        parts.append(part)
    return pd.concat(parts, ignore_index=True)


def run_selection(
    X: pd.DataFrame,
    y: pd.Series,
    folds: pd.Series,
    cfg: dict,
    exp_id: str,
    settings: dict | None = None,
    make_preprocessor: Callable | None = None,
    discrete: Iterable[str] | None = None,
) -> pd.DataFrame:
    """Run every technique and k in every fold, fitting only on that fold's training rows.

    In fold f the training rows are all rows whose fold is not f. The preprocessor is fitted on
    them, then the techniques select features from the transformed training rows. The test rows
    of fold f are never used here.

    Parameters
    ----------
    X : pandas.DataFrame
        Valid features before imputation (``prepare_features``).
    y : pandas.Series
        Target with the same index.
    folds : pandas.Series
        Fold number of every row, same index as ``X`` (``cv_runner.fold_series``).
    cfg : dict
        Shared configuration (``seed``).
    exp_id : str
        Experiment id written to every row, e.g. ``"EXP-RQ1-SEL-01"``.
    settings : dict or None
        RQ1 settings; read from rq1.yaml when ``None``.
    make_preprocessor : callable or None
        ``f(columns, cfg) -> transformer``; ``preprocessor_for`` when ``None``.
    discrete : iterable of str or None
        Categorical features for MI. When ``None`` and ``cfg`` names the feature-types file, they
        come from ``discrete_features``, so every caller (also the shuffled-label reference of
        Extension 1) scores MI the same way as EXP-RQ1-SEL-01.

    Returns
    -------
    pandas.DataFrame
        The selection log with ``LOG_COLUMNS``; ``folds × techniques × sum(k_values)`` rows.
    """
    settings = settings if settings is not None else load_rq1_settings(cfg)
    make_preprocessor = make_preprocessor or preprocessor_for
    # Small test configurations without a feature-types file keep every feature continuous.
    if discrete is None and "feature_types" in cfg.get("paths", {}):
        discrete = discrete_features(cfg, settings)
    if not folds.index.equals(X.index):
        raise ValueError("folds must have the same index as X (use cv_runner.fold_series).")
    seed = int(cfg["seed"])
    parts = []
    for fold in sorted(folds.unique()):
        train = (folds != fold).to_numpy()
        preprocessor = make_preprocessor(list(X.columns), cfg).fit(X.loc[train])
        X_train = preprocessor.transform(X.loc[train])[list(X.columns)]
        y_train = y.loc[train]
        for technique in settings["techniques"]:
            part = select_features(
                X_train, y_train, technique, settings["k_values"], settings, seed, discrete
            )
            part.insert(0, "fold", int(fold))
            parts.append(part)
    log = pd.concat(parts, ignore_index=True)
    log.insert(0, "exp_id", exp_id)
    return log[LOG_COLUMNS]


MI_DISCRETE_CHOICES = ("all", "categorical", "none")


def discrete_features(cfg: dict, settings: dict) -> list[str] | None:
    """Features MI scores as discrete, from rq1.yaml ``mi.discrete``.

    ``all``: every feature of feature_types.csv; ``categorical``: only the categorical ones;
    ``none``: ``None`` (all scored with the k-nearest-neighbour estimator).
    """
    choice = settings.get("mi", {}).get("discrete", "none")
    if choice not in MI_DISCRETE_CHOICES:
        raise ValueError(f"mi.discrete must be one of {MI_DISCRETE_CHOICES}, got {choice!r}.")
    if choice == "none":
        return None
    types = load_feature_types(cfg)
    if choice == "categorical":
        types = types[types == CATEGORICAL]
    return types.index.tolist()


def features_by_fold(log: pd.DataFrame, technique: str, k: int) -> dict[int, list[str]]:
    """Selected features of one technique and k, per fold, in rank order (for cv_runner)."""
    part = log[(log["technique"] == technique) & (log["k"] == k)].sort_values(["fold", "rank"])
    if part.empty:
        raise ValueError(f"No selection for technique {technique!r} and k = {k} in the log.")
    return {int(f): group["feature"].tolist() for f, group in part.groupby("fold")}


def write_selection_log(log: pd.DataFrame, cfg: dict, name: str = DEFAULT_LOG_NAME) -> Path:
    """Write the selection log to ``paths.results_raw`` and return the file path."""
    missing = [col for col in LOG_COLUMNS if col not in log.columns]
    if missing:
        raise ValueError(f"Selection log is missing column(s): {missing}.")
    path = Path(cfg["paths"]["results_raw"]) / name
    path.parent.mkdir(parents=True, exist_ok=True)
    log[LOG_COLUMNS].to_csv(path, index=False, lineterminator="\n")
    return path
