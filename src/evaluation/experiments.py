"""Resmi sınıflandırma ve değişken seçimi deneylerini çalıştırır ve sonuç dosyalarını yazar.

EXP-RQ1-SEL-01: 3 teknik × 4 k × 5 fold seçim (yalnızca eğitim satırlarında) ve konsensüs
kümeleri -> results/raw/selection_log.csv, results/tables/consensus_sets.csv.
EXP-BASE-CLS-01: bütün geçerli değişkenlerle 11 model + Dummy, 5 fold -> results/tables/cls_full.csv.
EXP-RQ1-CLS-01: her teknik ve k için fold'un kendi seçimiyle 11 model + Dummy ve ADR-003
hükmü -> results/tables/cls_rq1.csv, rq1_verdict.csv, rq1_answer.csv. Repoya giren tahmin dosyası
(results/raw/EXP-RQ1-CLS-01_oof.csv) yalnızca tam kümedeki en iyi modelin tahminlerini tutar; bütün
modellerinki (veri sürümü 2'de ~270 MB, GitHub sınırı 100 MB) data/processed'a yazılır, git izlemez.

Çalıştırma: python -m scripts.run_rq1 --exp EXP-RQ1-SEL-01
            python -m scripts.run_baseline --exp EXP-BASE-CLS-01
            python -m scripts.run_rq1 --exp EXP-RQ1-CLS-01
Önce kod commit edilmiş olmalı; registry, commit edilmemiş değişiklik varsa deneyi başlatmaz.

Sahip: K2 (Osman) | Tarih: 14 Aralık 2026 | Güncelleme: 18 Aralık 2026 (veri sürümü 2)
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
from src.evaluation.models import build_models
from src.evaluation.registry import DONE, FAILED, finish_run, start_run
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
