"""Resmi sınıflandırma ve değişken seçimi deneylerini çalıştırır ve sonuç dosyalarını yazar.

EXP-RQ1-SEL-01: 3 teknik × 4 k × 5 fold seçim (yalnızca eğitim satırlarında) ve konsensüs
kümeleri -> results/raw/selection_log.csv, results/tables/consensus_sets.csv.
EXP-BASE-CLS-01: bütün geçerli değişkenlerle 11 model + Dummy, 5 fold -> results/tables/cls_full.csv.
EXP-RQ1-CLS-01: her teknik ve k için fold'un kendi seçimiyle 11 model + Dummy ve ADR-003
hükmü -> results/tables/cls_rq1.csv, rq1_verdict.csv, rq1_answer.csv. Repoya giren tahmin dosyası
(results/raw/EXP-RQ1-CLS-01_oof.csv) yalnızca tam kümedeki en iyi modelin tahminlerini tutar; bütün
modellerinki (veri sürümü 2'de ~270 MB, GitHub sınırı 100 MB) data/processed'a yazılır, git izlemez.

Ek analiz, sampling (ADR-003 "Sampling (ek analiz)"; en iyi model seçimine ve RQ1 hükmüne girmez):
EXP-BASE-CLS-02: her eğitim fold'unda çoğunluk sınıfı azaltılır (random undersampling), 11 model +
Dummy -> results/tables/cls_balanced.csv, cls_balanced_vs_full.csv.
EXP-BASE-CLS-03: öğrenme eğrisi; eğitim fold'undan iç içe, sınıf oranı korunan 1000, 2500, 5000,
10000 çocuk ve fold'un tamamı, 3 model -> results/tables/cls_learning_curve.csv ve şekli.

Çalıştırma: python -m scripts.run_rq1 --exp EXP-RQ1-SEL-01
            python -m scripts.run_baseline --exp EXP-BASE-CLS-01
            python -m scripts.run_rq1 --exp EXP-RQ1-CLS-01
            python -m scripts.run_baseline --exp EXP-BASE-CLS-02
            python -m scripts.run_baseline --exp EXP-BASE-CLS-03
Önce kod commit edilmiş olmalı; registry, commit edilmemiş değişiklik varsa deneyi başlatmaz.

Sahip: K2 (Osman) | Tarih: 14 Aralık 2026 | Güncelleme: 18 Aralık 2026 (veri sürümü 2), 19 Aralık 2026 (sampling)
"""

import warnings
from collections.abc import Callable
from pathlib import Path

import pandas as pd

from src.common.io import load_config, load_raw
from src.common.preprocess import prepare_features
from src.evaluation.cv_runner import (
    best_model,
    compare_to_full,
    fold_series,
    run_cv,
    summarize,
    write_results,
)
from src.evaluation.metrics import METRIC_NAMES
from src.evaluation.models import build_models
from src.evaluation.plots import learning_curve_figures
from src.evaluation.registry import DONE, FAILED, finish_run, start_run
from src.evaluation.sampling import DEFAULT_SAMPLING_CONFIG, load_sampling_settings, make_sampler
from src.rq1.consensus import consensus_sets, write_consensus_sets
from src.rq1.selection import (
    DEFAULT_RQ1_CONFIG,
    discrete_features,
    features_by_fold,
    load_rq1_settings,
    run_selection,
    write_selection_log,
)

BASE_CONFIG = "configs/shared/base.yaml"
SELECTION_SCOPE = "RQ1 feature selection: mi, l1, rf x k 10/25/50/100 x 5 folds + consensus"
FULL_CLS_SCOPE = "full valid set classification: 11 models + Dummy, 5 folds"
RQ1_CLS_SCOPE = "RQ1 classification on fold-wise selections: 12 sets x 11 models + Dummy"
# Sanity limits (ADR-003, change log 18 Dec 2026): Dummy CA close to the majority share of data
# version 2 (18,990 / 32,934 = 0.577), and no AUC above 0.90 (possible leakage).
DUMMY_CA_EXPECTED = 0.577
DUMMY_CA_TOLERANCE = 0.005
AUC_ALERT = 0.90
MAX_K_FOR_H1 = 50  # ADR-003: H1 is about subsets with at most 50 features.
DEFAULT_PROCESSED_DIR = "data/processed"  # not tracked by git


def _with_key(table: pd.DataFrame, key: dict) -> pd.DataFrame:
    """Copy of ``table`` with constant key columns in front."""
    return pd.concat([pd.DataFrame(key, index=table.index), table], axis=1)


def _write(table: pd.DataFrame, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    table.to_csv(path, index=False, encoding="utf-8", lineterminator="\n")


def _data(cfg: dict) -> tuple[pd.DataFrame, pd.DataFrame, pd.Series, pd.Series]:
    """Raw data, valid features, target and fold of every row (joined on child_id)."""
    raw = load_raw(cfg)
    X, y = prepare_features(raw, cfg)
    return raw, X, y, fold_series(raw, cfg)


def _official(
    exp_id: str, scope: str, cfg: dict, config_paths: list[str], n_samples: int, paths: dict, work
) -> dict[str, pd.DataFrame]:
    """Wrap one run in the registry: ``running`` -> ``done``, or ``failed`` on any error."""
    start_run(
        exp_id,
        scope,
        cfg,
        config_paths=config_paths,
        n_samples=n_samples,
        metrics_path=Path(paths["metrics"]).as_posix(),
        output_path=Path(paths["output"]).as_posix(),
    )
    try:
        tables = work()
    except Exception:
        finish_run(exp_id, cfg, status=FAILED)
        raise
    finish_run(exp_id, cfg, status=DONE)
    return tables


# --------------------------------------------------------------------------- selection


def selection_summary(log: pd.DataFrame, sets: pd.DataFrame) -> pd.DataFrame:
    """One row per technique and k: rows in the log, distinct features over the folds, and how
    many consensus features met ``min_folds``."""
    distinct = log.groupby(["technique", "k"], sort=False).agg(
        n_rows=("feature", "size"), n_distinct_features=("feature", "nunique")
    )
    agreed = (
        sets.assign(agreed=sets["source"] == "min_folds")
        .groupby(["technique", "k"], sort=False)["agreed"]
        .sum()
        .rename("n_consensus_min_folds")
    )
    return distinct.join(agreed).reset_index()


def run_selection_experiment(exp_id: str) -> dict[str, pd.DataFrame]:
    """EXP-RQ1-SEL-01: fold-wise selection log and consensus sets."""
    cfg = load_config(BASE_CONFIG)
    settings = load_rq1_settings(cfg)
    _, X, y, folds = _data(cfg)
    log_path = Path(cfg["paths"]["results_raw"]) / "selection_log.csv"
    summary_path = Path(cfg["paths"]["results_tables"]) / "selection_summary.csv"

    def work() -> dict[str, pd.DataFrame]:
        discrete = discrete_features(cfg, settings)
        log = run_selection(X, y, folds, cfg, exp_id, settings, discrete=discrete)
        write_selection_log(log, cfg)
        sets = consensus_sets(log, settings, cfg["n_folds"])
        write_consensus_sets(sets, cfg)
        summary = selection_summary(log, sets)
        _write(_with_key(summary, {"exp_id": exp_id}), summary_path)
        return {"summary": summary, "log": log, "consensus": sets}

    paths = {"metrics": summary_path, "output": log_path}
    config_paths = [BASE_CONFIG, cfg["paths"].get("rq1_config", DEFAULT_RQ1_CONFIG)]
    return _official(exp_id, SELECTION_SCOPE, cfg, config_paths, len(X), paths, work)


# --------------------------------------------------------------------- full-set classification


def mark_best(summary: pd.DataFrame) -> pd.DataFrame:
    """Add the ADR-003 ``best`` flag (exactly one model, never the Dummy)."""
    winner = best_model(summary)
    return summary.assign(best=summary["model"] == winner)


def sanity_checks(summary: pd.DataFrame) -> list[str]:
    """Warnings: Dummy CA far from ``DUMMY_CA_EXPECTED``, or any AUC above ``AUC_ALERT``."""
    messages = []
    table = summary.set_index("model")
    dummy_ca = table.loc["Dummy", "CA_mean"] if "Dummy" in table.index else None
    if dummy_ca is not None and abs(dummy_ca - DUMMY_CA_EXPECTED) > DUMMY_CA_TOLERANCE:
        messages.append(f"Dummy CA is {dummy_ca:.4f}, expected about {DUMMY_CA_EXPECTED}.")
    high = table[table["AUC_mean"] > AUC_ALERT]
    if len(high):
        messages.append(
            f"AUC above {AUC_ALERT} for {list(high.index)}: STOP and tell the group, "
            "this may be leakage."
        )
    return messages


def run_full_set_classification(exp_id: str) -> dict[str, pd.DataFrame]:
    """EXP-BASE-CLS-01: 11 models + Dummy on all valid features."""
    cfg = load_config(BASE_CONFIG)
    raw, X, y, folds = _data(cfg)
    folder = Path(cfg["paths"]["results_raw"])
    summary_path = Path(cfg["paths"]["results_tables"]) / "cls_full.csv"

    def work() -> dict[str, pd.DataFrame]:
        metrics, oof = run_cv(
            X, y, folds, cfg, exp_id, build_models(cfg), ids=raw[cfg["id_column"]]
        )
        write_results(metrics, oof, cfg, exp_id)
        summary = mark_best(summarize(metrics))
        _write(_with_key(summary, {"exp_id": exp_id}), summary_path)
        for message in sanity_checks(summary):
            warnings.warn(message, UserWarning, stacklevel=2)
        return {"summary": summary, "metrics": metrics, "oof": oof}

    paths = {"metrics": summary_path, "output": folder / f"{exp_id}_oof.csv"}
    config_paths = [BASE_CONFIG, cfg["paths"]["models_config"]]
    return _official(exp_id, FULL_CLS_SCOPE, cfg, config_paths, len(X), paths, work)


# ------------------------------------------------------------------------- RQ1 classification


def rq1_tables(
    X: pd.DataFrame,
    y: pd.Series,
    folds: pd.Series,
    cfg: dict,
    exp_id: str,
    log: pd.DataFrame,
    full_summary: pd.DataFrame,
    models: dict,
    ids: pd.Series,
    make_preprocessor: Callable | None = None,
) -> dict[str, pd.DataFrame]:
    """Run every technique and k with each fold's own selection and apply ADR-003.

    Returns
    -------
    dict of pandas.DataFrame
        ``metrics`` and ``oof`` (all sets), ``summary`` (technique, k, model means and sds),
        ``verdict`` (technique, k: drops in the best full-set model and ``comparable``) and
        ``answer`` (per technique the smallest comparable k, and whether H1 holds).
    """
    winner = best_model(full_summary)
    metrics_parts, oof_parts, summary_parts, verdict_rows = [], [], [], []
    pairs = log[["technique", "k"]].drop_duplicates().itertuples(index=False)
    for technique, k in pairs:
        chosen = features_by_fold(log, technique, int(k))
        metrics, oof = run_cv(
            X, y, folds, cfg, exp_id, models, chosen, make_preprocessor=make_preprocessor, ids=ids
        )
        key = {"technique": technique, "k": int(k)}
        metrics_parts.append(_with_key(metrics, key))
        oof_parts.append(_with_key(oof, key))
        summary = summarize(metrics)
        summary_parts.append(_with_key(summary, key))
        verdict_rows.append({**key, **compare_to_full(full_summary, summary, winner)})

    verdict = pd.DataFrame(verdict_rows)
    answer_rows = []
    for technique, part in verdict.groupby("technique", sort=False):
        comparable = part.loc[part["comparable"], "k"]
        answer_rows.append(
            {
                "technique": technique,
                "best_full_model": winner,
                "smallest_comparable_k": int(comparable.min()) if len(comparable) else "none",
            }
        )
    answer = pd.DataFrame(answer_rows)
    h1 = bool((verdict["comparable"] & (verdict["k"] <= MAX_K_FOR_H1)).any())
    answer["h1_supported"] = h1
    return {
        "summary": pd.concat(summary_parts, ignore_index=True),
        "verdict": verdict,
        "answer": answer,
        "metrics": pd.concat(metrics_parts, ignore_index=True),
        "oof": pd.concat(oof_parts, ignore_index=True),
    }


def run_rq1_classification(exp_id: str) -> dict[str, pd.DataFrame]:
    """EXP-RQ1-CLS-01: needs selection_log.csv (EXP-RQ1-SEL-01) and cls_full.csv (EXP-BASE-CLS-01).

    results/raw/<exp_id>_oof.csv keeps only the best full-set model (the file under version
    control); the predictions of every model go to ``<processed_dir>/<exp_id>_oof_all.csv``.
    """
    cfg = load_config(BASE_CONFIG)
    raw, X, y, folds = _data(cfg)
    raw_dir, tables_dir = Path(cfg["paths"]["results_raw"]), Path(cfg["paths"]["results_tables"])
    processed_dir = Path(cfg["paths"].get("processed_dir", DEFAULT_PROCESSED_DIR))
    log = pd.read_csv(raw_dir / "selection_log.csv")
    full_summary = pd.read_csv(tables_dir / "cls_full.csv")
    paths = {"metrics": tables_dir / "rq1_verdict.csv", "output": raw_dir / f"{exp_id}_oof.csv"}

    def work() -> dict[str, pd.DataFrame]:
        tables = rq1_tables(
            X, y, folds, cfg, exp_id, log, full_summary, build_models(cfg), raw[cfg["id_column"]]
        )
        _write(tables["metrics"], raw_dir / f"{exp_id}_fold_metrics.csv")
        winner = best_model(full_summary)
        _write(tables["oof"][tables["oof"]["model"] == winner], raw_dir / f"{exp_id}_oof.csv")
        _write(tables["oof"], processed_dir / f"{exp_id}_oof_all.csv")
        for name, file in [
            ("summary", "cls_rq1"),
            ("verdict", "rq1_verdict"),
            ("answer", "rq1_answer"),
        ]:
            _write(_with_key(tables[name], {"exp_id": exp_id}), tables_dir / f"{file}.csv")
        return {**tables, "summary": tables["answer"]}

    config_paths = [
        BASE_CONFIG,
        cfg["paths"]["models_config"],
        cfg["paths"].get("rq1_config", DEFAULT_RQ1_CONFIG),
    ]
    return _official(exp_id, RQ1_CLS_SCOPE, cfg, config_paths, len(X), paths, work)


# ----------------------------------------------------------- sampling (additional analysis)

BALANCED_SCOPE = "class balance: random undersampling of every training fold, 11 models + Dummy"
CURVE_SCOPE = "learning curve: nested stratified training subsamples, 3 models"
SAMPLING_CONFIG = DEFAULT_SAMPLING_CONFIG
SAMPLING_METRICS = ["CA", "Precision", "Recall", "Specificity", "NPV", "F1", "GPS", "AUC"]
FULL_TRAINING_FOLD = "full"


def auc_alerts(summary: pd.DataFrame) -> list[str]:
    """Leakage alert only; the Dummy CA check does not apply to resampled training folds."""
    high = summary[summary["AUC_mean"] > AUC_ALERT]
    return [
        f"{row.model} has AUC {row.AUC_mean:.4f} > {AUC_ALERT}: possible leakage, STOP and tell "
        "the group."
        for row in high.itertuples()
    ]


def balanced_vs_full(balanced: pd.DataFrame, full: pd.DataFrame) -> pd.DataFrame:
    """Per model: mean metric with undersampling minus EXP-BASE-CLS-01 (positive = higher)."""
    left = balanced.set_index("model")
    right = full.set_index("model")
    models = [name for name in left.index if name in right.index]
    rows = []
    for name in models:
        row = {"model": name}
        for metric in SAMPLING_METRICS:
            row[f"{metric}_diff"] = (
                left.loc[name, f"{metric}_mean"] - right.loc[name, f"{metric}_mean"]
            )
        rows.append(row)
    return pd.DataFrame(rows)


def run_balanced_classification(exp_id: str) -> dict[str, pd.DataFrame]:
    """EXP-BASE-CLS-02: 11 models + Dummy, majority class undersampled in every training fold.

    Needs results/tables/cls_full.csv (EXP-BASE-CLS-01) for the comparison table.
    """
    cfg = load_config(BASE_CONFIG)
    settings = load_sampling_settings(cfg)
    raw, X, y, folds = _data(cfg)
    tables_dir = Path(cfg["paths"]["results_tables"])
    summary_path = tables_dir / "cls_balanced.csv"
    full = pd.read_csv(tables_dir / "cls_full.csv")
    sampler = make_sampler(settings["balanced"]["method"], cfg["seed"])

    def work() -> dict[str, pd.DataFrame]:
        metrics, oof = run_cv(
            X,
            y,
            folds,
            cfg,
            exp_id,
            build_models(cfg),
            ids=raw[cfg["id_column"]],
            train_sampler=sampler,
        )
        write_results(metrics, oof, cfg, exp_id)
        summary = summarize(metrics)
        summary.insert(
            2, "n_train_mean", metrics.groupby("model", sort=False)["n_train"].mean().values
        )
        _write(_with_key(summary, {"exp_id": exp_id}), summary_path)
        diff = balanced_vs_full(summary, full)
        _write(_with_key(diff, {"exp_id": exp_id}), tables_dir / "cls_balanced_vs_full.csv")
        for message in auc_alerts(summary):
            warnings.warn(message, UserWarning, stacklevel=2)
        return {"summary": summary, "diff": diff, "metrics": metrics, "oof": oof}

    folder = Path(cfg["paths"]["results_raw"])
    paths = {"metrics": summary_path, "output": folder / f"{exp_id}_oof.csv"}
    config_paths = [BASE_CONFIG, cfg["paths"]["models_config"], SAMPLING_CONFIG]
    return _official(exp_id, BALANCED_SCOPE, cfg, config_paths, len(X), paths, work)


def learning_curve_table(metrics: pd.DataFrame, gap: float) -> pd.DataFrame:
    """Mean ± SD per model and training sample, with the reading rule of ADR-003.

    ``auc_gap_to_full`` = AUC with the full training fold - AUC with the sample (same model).
    ``sufficient``: the gap is at most ``gap``; ``smallest_sufficient`` marks the smallest such
    sample of every model.
    """
    keys = ["model", "sample"]
    grouped = metrics.groupby(keys, sort=False)
    table = grouped[METRIC_NAMES].agg(["mean", "std"])
    table.columns = [f"{metric}_{stat}" for metric, stat in table.columns]
    table.insert(0, "n_train_mean", grouped["n_train"].mean())
    table.insert(0, "n_folds", grouped["fold"].nunique())
    table = table.reset_index()
    full_auc = table[table["sample"] == FULL_TRAINING_FOLD].set_index("model")["AUC_mean"]
    table["auc_gap_to_full"] = table["model"].map(full_auc) - table["AUC_mean"]
    table["sufficient"] = table["auc_gap_to_full"] <= gap + 1e-12
    table["smallest_sufficient"] = False
    for _, part in table[table["sufficient"]].groupby("model", sort=False):
        table.loc[part["n_train_mean"].idxmin(), "smallest_sufficient"] = True
    return table


def run_learning_curve(exp_id: str) -> dict[str, pd.DataFrame]:
    """EXP-BASE-CLS-03: nested stratified samples of every training fold, 3 models.

    Fold metrics go to results/raw/<exp_id>_fold_metrics.csv; out-of-fold predictions to
    ``<processed_dir>/<exp_id>_oof.csv`` (not under version control).
    """
    cfg = load_config(BASE_CONFIG)
    settings = load_sampling_settings(cfg)["learning_curve"]
    raw, X, y, folds = _data(cfg)
    all_models = build_models(cfg)
    missing = [name for name in settings["models"] if name not in all_models]
    if missing:
        raise ValueError(f"Learning-curve models not in models.yaml: {missing}")
    models = {name: all_models[name] for name in settings["models"]}
    raw_dir = Path(cfg["paths"]["results_raw"])
    processed_dir = Path(cfg["paths"].get("processed_dir", DEFAULT_PROCESSED_DIR))
    table_path = Path(cfg["paths"]["results_tables"]) / "cls_learning_curve.csv"
    samples = [*settings["sizes"], FULL_TRAINING_FOLD]

    def work() -> dict[str, pd.DataFrame]:
        metric_parts, oof_parts = [], []
        for sample in samples:
            sampler = None
            if sample != FULL_TRAINING_FOLD:
                sampler = make_sampler("stratified", cfg["seed"], size=int(sample))
            metrics, oof = run_cv(
                X, y, folds, cfg, exp_id, models, ids=raw[cfg["id_column"]], train_sampler=sampler
            )
            metric_parts.append(_with_key(metrics, {"sample": str(sample)}))
            oof_parts.append(_with_key(oof, {"sample": str(sample)}))
        metrics = pd.concat(metric_parts, ignore_index=True)
        oof = pd.concat(oof_parts, ignore_index=True)
        _write(metrics, raw_dir / f"{exp_id}_fold_metrics.csv")
        _write(oof, processed_dir / f"{exp_id}_oof.csv")
        table = learning_curve_table(metrics, settings["sufficient_auc_gap"])
        _write(_with_key(table, {"exp_id": exp_id}), table_path)
        learning_curve_figures(cfg)
        for message in auc_alerts(table):
            warnings.warn(message, UserWarning, stacklevel=2)
        return {"summary": table, "metrics": metrics, "oof": oof}

    paths = {"metrics": table_path, "output": raw_dir / f"{exp_id}_fold_metrics.csv"}
    config_paths = [BASE_CONFIG, cfg["paths"]["models_config"], SAMPLING_CONFIG]
    return _official(exp_id, CURVE_SCOPE, cfg, config_paths, len(X), paths, work)
