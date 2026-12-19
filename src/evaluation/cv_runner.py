"""Sabit fold'larla çapraz doğrulama yürütür.

Her fold'da ön işleme hattı yalnızca eğitim satırlarına fit edilir; fold
metrikleri ve OOF olasılıkları üretilir. Fold başına değişken listesi
desteği vardır (RQ1 küçük kümeleri, TI-02, TI-03). En iyi model ve
"karşılaştırılabilir" kuralı ADR-003'e göredir.

Kullanım:
    raw = load_raw(cfg)
    X, y = prepare_features(raw, cfg)          # = split_features_target + kod eşleme
    folds = fold_series(raw, cfg)              # child_id ile birleştirilir
    metrics, oof = run_cv(X, y, folds, cfg, exp_id="EXP-BASE-CLS-01")

Sahip: K2 (Osman) | Issue: #18 | Tarih: 13 Aralık 2026
"""

from collections.abc import Callable
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.base import clone

from src.common.folds import load_folds
from src.common.preprocess import preprocessor_for
from src.evaluation.metrics import METRIC_NAMES, compute_all
from src.evaluation.models import build_models

# ADR-003: a subset is comparable if, in the best full-set model, AUC and F1 drop by at most this.
COMPARABLE_MAX_DROP = 0.02
COUNT_NAMES = ["TP", "FP", "TN", "FN"]


def fold_series(raw: pd.DataFrame, cfg: dict) -> pd.Series:
    """Fold number of every row, joined on the id column (never on row positions).

    Parameters
    ----------
    raw : pandas.DataFrame
        Data with the id column (``load_raw``); the result has its index.
    cfg : dict
        Shared configuration (``id_column``, ``paths.folds``).

    Returns
    -------
    pandas.Series
        Integer fold per row, named ``"fold"``.

    Raises
    ------
    ValueError
        If an id has no fold.
    """
    id_col = cfg["id_column"]
    fold_of = load_folds(cfg).set_index(id_col)["fold"]
    folds = raw[id_col].map(fold_of)
    if folds.isna().any():
        missing = raw.loc[folds.isna(), id_col].tolist()[:10]
        raise ValueError(f"{int(folds.isna().sum())} id(s) have no fold, e.g. {missing}.")
    return folds.astype(int).rename("fold")


def run_cv(
    X: pd.DataFrame,
    y: pd.Series,
    folds: pd.Series,
    cfg: dict,
    exp_id: str,
    models: dict | None = None,
    features_by_fold: dict[int, list[str]] | None = None,
    make_preprocessor: Callable | None = None,
    ids: pd.Series | None = None,
    train_sampler: Callable | None = None,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Train and evaluate every model on the fixed folds.

    In fold f the preprocessor and each model are fitted on the rows whose fold is not f and
    evaluated on the rows of fold f.

    Parameters
    ----------
    X : pandas.DataFrame
        Valid features before imputation (``prepare_features``).
    y : pandas.Series
        Target (0/1) with the same index.
    folds : pandas.Series
        Fold of every row, same index as ``X`` (``fold_series``).
    cfg : dict
        Shared configuration.
    exp_id : str
        Experiment id written to every output row.
    models : dict or None
        ``{name: unfitted model}``; ``build_models(cfg)`` (11 + Dummy) when ``None``.
    features_by_fold : dict or None
        ``{fold: [features]}`` for RQ1 subsets; all columns of ``X`` when ``None``.
    make_preprocessor : callable or None
        ``f(columns, cfg) -> transformer``; ``preprocessor_for`` when ``None``.
    ids : pandas.Series or None
        Row ids for the OOF table (e.g. ``raw[cfg["id_column"]]``); the index when ``None``.
    train_sampler : callable or None
        ``f(y_train, fold) -> row labels`` (``src/evaluation/sampling.py``). The preprocessor and
        the models are then fitted only on the sampled training rows; the test fold is never
        sampled. ``None`` uses every training row, exactly as before (EXP-BASE-CLS-01, RQ1).

    Returns
    -------
    metrics : pandas.DataFrame
        One row per model and fold: ``exp_id, model, fold, n_features, n_train, n_test``,
        the metrics in ``METRIC_NAMES`` and the counts TP, FP, TN, FN.
    oof : pandas.DataFrame
        Out-of-fold predictions: ``exp_id, model, fold, id, y_true, y_prob``.
    """
    if not folds.index.equals(X.index) or not y.index.equals(X.index):
        raise ValueError("X, y and folds must have the same index.")
    models = models if models is not None else build_models(cfg)
    make_preprocessor = make_preprocessor or preprocessor_for
    ids = ids if ids is not None else pd.Series(X.index, index=X.index)
    metric_rows, oof_parts = [], []
    for fold in sorted(folds.unique()):
        train = (folds != fold).to_numpy()
        test = ~train
        if train_sampler is not None:
            sampled = pd.Index(train_sampler(y.loc[train], int(fold)))
            if not sampled.isin(X.index[train]).all():
                raise ValueError("train_sampler returned rows outside the training fold.")
            train = X.index.isin(sampled)
        columns = list(X.columns) if features_by_fold is None else list(features_by_fold[fold])
        preprocessor = make_preprocessor(columns, cfg).fit(X.loc[train, columns])
        X_train = preprocessor.transform(X.loc[train, columns])
        X_test = preprocessor.transform(X.loc[test, columns])
        y_train, y_test = y.loc[train].to_numpy(), y.loc[test].to_numpy()
        for name, model in models.items():
            fitted = clone(model).fit(X_train, y_train)
            prob = fitted.predict_proba(X_test)[:, 1]
            result = compute_all(y_test, prob)
            metric_rows.append(
                {
                    "exp_id": exp_id,
                    "model": name,
                    "fold": int(fold),
                    "n_features": len(columns),
                    "n_train": int(train.sum()),
                    "n_test": int(test.sum()),
                    **{key: result[key] for key in METRIC_NAMES + COUNT_NAMES},
                }
            )
            oof_parts.append(
                pd.DataFrame(
                    {
                        "exp_id": exp_id,
                        "model": name,
                        "fold": int(fold),
                        "id": ids.loc[test].to_numpy(),
                        "y_true": y_test,
                        "y_prob": prob,
                    }
                )
            )
    return pd.DataFrame(metric_rows), pd.concat(oof_parts, ignore_index=True)


def summarize(metrics: pd.DataFrame) -> pd.DataFrame:
    """Mean and standard deviation over folds per model (columns like ``AUC_mean``, ``AUC_std``).

    The model order of ``metrics`` is kept.
    """
    order = list(dict.fromkeys(metrics["model"]))
    grouped = metrics.groupby("model", sort=False)[METRIC_NAMES]
    table = grouped.agg(["mean", "std"])
    table.columns = [f"{metric}_{stat}" for metric, stat in table.columns]
    table.insert(0, "n_folds", metrics.groupby("model", sort=False)["fold"].nunique())
    return table.loc[order].reset_index()


def best_model(summary: pd.DataFrame, exclude: tuple[str, ...] = ("Dummy",)) -> str:
    """ADR-003 best model: highest mean AUC, then highest mean F1, then the listed order."""
    candidates = summary[~summary["model"].isin(exclude)].reset_index(drop=True)
    if candidates.empty:
        raise ValueError("No candidate model in the summary.")
    candidates["order"] = np.arange(len(candidates))
    ranked = candidates.sort_values(
        ["AUC_mean", "F1_mean", "order"], ascending=[False, False, True], kind="stable"
    )
    return str(ranked.iloc[0]["model"])


def compare_to_full(
    full: pd.DataFrame, subset: pd.DataFrame, model: str, max_drop: float = COMPARABLE_MAX_DROP
) -> dict:
    """ADR-003 criterion for one subset, in the given (best full-set) model.

    Returns
    -------
    dict
        ``auc_drop`` and ``f1_drop`` (full minus subset; negative = subset better) and
        ``comparable`` (both drops <= ``max_drop``).
    """
    full_row = full.set_index("model").loc[model]
    sub_row = subset.set_index("model").loc[model]
    auc_drop = float(full_row["AUC_mean"] - sub_row["AUC_mean"])
    f1_drop = float(full_row["F1_mean"] - sub_row["F1_mean"])
    # Small tolerance so a drop of exactly max_drop is not lost to floating-point rounding.
    tolerance = 1e-12
    comparable = auc_drop <= max_drop + tolerance and f1_drop <= max_drop + tolerance
    return {"model": model, "auc_drop": auc_drop, "f1_drop": f1_drop, "comparable": comparable}


def write_results(
    metrics: pd.DataFrame, oof: pd.DataFrame, cfg: dict, exp_id: str
) -> tuple[Path, Path]:
    """Write fold metrics and OOF predictions to ``paths.results_raw`` as ``<exp_id>_*.csv``."""
    folder = Path(cfg["paths"]["results_raw"])
    folder.mkdir(parents=True, exist_ok=True)
    metrics_path = folder / f"{exp_id}_fold_metrics.csv"
    oof_path = folder / f"{exp_id}_oof.csv"
    metrics.to_csv(metrics_path, index=False, lineterminator="\n")
    oof.to_csv(oof_path, index=False, lineterminator="\n")
    return metrics_path, oof_path
