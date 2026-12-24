"""OOF tahminlerinden sınıflandırma metriklerini bağımsız olarak doğrular.

Projenin metrics.py dosyası ve sklearn metrik fonksiyonları kullanılmaz.
Tahmin eşiği 0.5; fark toleransı 0.000001 olarak sabittir.
GPS, pozitif ve negatif F1 değerlerinin harmonik ortalamasıyla hesaplanır:
De Diego vd. (2022), Denklem 17, doi:10.1007/s10489-021-03041-7.
AUC, eşit olasılıklara ortalama sıra verilerek sıra toplamından hesaplanır.

Sahip: K3 (Halil) | Tarih: 14 Aralık 2026
Kullanım: python -m scripts.verify_metrics --exp-id EXP-BASE-CLS-01
"""

import argparse
import hashlib
import io
import math
from pathlib import Path

import numpy as np
import pandas as pd

from src.common.folds import load_folds
from src.common.io import load_config, load_raw

TOLERANCE = 1e-6
REQUIRED_METRICS = ["CA", "Precision", "Recall", "F1", "GPS", "AUC"]
OPTIONAL_METRICS = ["Specificity", "NPV", "TP", "FP", "TN", "FN", "n_test", "n_train"]


def independent_metrics(labels, probabilities) -> dict[str, float]:
    """İkili etiket ve olasılıklardan metrikleri doğrudan hesaplar."""
    labels = np.asarray(labels, dtype=float)
    probabilities = np.asarray(probabilities, dtype=float)
    if labels.ndim != 1 or labels.shape != probabilities.shape or labels.size == 0:
        raise ValueError("Labels and probabilities must be non-empty vectors of equal length.")
    if not np.isin(labels, [0, 1]).all():
        raise ValueError("Labels must be 0 or 1.")
    if (
        not np.isfinite(probabilities).all()
        or not ((0 <= probabilities) & (probabilities <= 1)).all()
    ):
        raise ValueError("Probabilities must be finite numbers between 0 and 1.")

    positive = labels == 1
    predicted = probabilities >= 0.5
    tp = int(np.count_nonzero(positive & predicted))
    fp = int(np.count_nonzero(~positive & predicted))
    tn = int(np.count_nonzero(~positive & ~predicted))
    fn = int(np.count_nonzero(positive & ~predicted))

    def ratio(numerator, denominator):
        return numerator / denominator if denominator else 0.0

    positive_f1 = ratio(2 * tp, 2 * tp + fp + fn)
    negative_f1 = ratio(2 * tn, 2 * tn + fp + fn)
    gps = ratio(2 * positive_f1 * negative_f1, positive_f1 + negative_f1)
    n_positive, n_negative = tp + fn, tn + fp
    auc = float("nan")
    if n_positive and n_negative:
        ranks = pd.Series(probabilities).rank(method="average").to_numpy()
        rank_sum = float(ranks[positive].sum())
        auc = (rank_sum - n_positive * (n_positive + 1) / 2) / (n_positive * n_negative)

    return {
        "CA": (tp + tn) / len(labels),
        "Precision": ratio(tp, tp + fp),
        "Recall": ratio(tp, tp + fn),
        "F1": positive_f1,
        "GPS": gps,
        "AUC": auc,
        "Specificity": ratio(tn, tn + fp),
        "NPV": ratio(tn, tn + fn),
        "TP": tp,
        "FP": fp,
        "TN": tn,
        "FN": fn,
        "n_test": len(labels),
    }


def require_columns(table: pd.DataFrame, columns: list[str], name: str) -> None:
    """Eksik başlık ve boş tablo durumlarında açık hata üretir."""
    missing = sorted(set(columns) - set(table.columns))
    if missing:
        raise ValueError(f"{name} is missing columns: {missing}.")
    if table.empty:
        raise ValueError(f"{name} is empty.")


def validate_inputs(oof, reported, raw, folds, cfg, expected_models) -> list[str]:
    """OOF kimliklerini, etiketlerini, fold'larını ve rapor kapsamını denetler."""
    variants = ["exp_id"]
    for column in ("technique", "k"):
        if (column in oof.columns) != (column in reported.columns):
            raise ValueError(f"Both input files must contain the variant column {column!r}.")
        if column in oof.columns:
            variants.append(column)
    keys = [*variants, "model", "fold"]
    require_columns(oof, [*keys, "id", "y_true", "y_prob"], "OOF file")
    require_columns(reported, [*keys, *REQUIRED_METRICS], "Fold metrics file")
    for table, name in ((oof, "OOF file"), (reported, "Fold metrics file")):
        if table[keys].isna().any().any():
            raise ValueError(f"{name} has missing group identifiers.")
        for column in ("exp_id", "model", "technique"):
            if column in keys and table[column].astype(str).str.strip().eq("").any():
                raise ValueError(f"{name} has a blank {column}.")
    if oof[["id", "y_true", "y_prob"]].isna().any().any():
        raise ValueError("OOF file has missing IDs, labels or probabilities.")
    if oof.duplicated([*variants, "model", "id"]).any():
        raise ValueError("An OOF child appears more than once within a model and variant.")
    if reported.duplicated(keys).any():
        raise ValueError("Fold metrics file contains duplicate model/fold groups.")

    id_column = cfg["id_column"]
    truth = raw.set_index(id_column)[cfg["target"]]
    if not truth.index.is_unique or truth.index.hasnans:
        raise ValueError("Raw child IDs must be unique and non-missing.")
    if set(folds[id_column]) != set(truth.index):
        raise ValueError("Frozen fold IDs do not match raw child IDs.")
    if not oof["id"].isin(truth.index).all():
        raise ValueError("OOF file contains IDs absent from the raw data.")
    if not oof["y_true"].eq(oof["id"].map(truth)).all():
        raise ValueError("OOF labels do not match the raw target values.")
    fold_lookup = folds.set_index(id_column)["fold"]
    if not oof["fold"].eq(oof["id"].map(fold_lookup)).all():
        raise ValueError("OOF fold numbers do not match the frozen assignments.")
    for _, part in oof.groupby(variants, sort=False):
        if set(part["model"]) != set(expected_models):
            raise ValueError("An OOF variant does not contain the expected models.")
    if not oof.groupby([*variants, "model"]).size().eq(len(raw)).all():
        raise ValueError("Every model and variant must cover every raw child exactly once.")
    oof_groups = set(oof[keys].itertuples(index=False, name=None))
    metric_groups = set(reported[keys].itertuples(index=False, name=None))
    if oof_groups != metric_groups:
        raise ValueError("OOF and fold metrics files have different model/fold groups.")
    return keys


def compare_metrics(
    oof: pd.DataFrame, reported: pd.DataFrame, keys, n_samples: int, train_sizes=None
):
    """Her model/fold için yeniden hesaplanan ve raporlanan değerleri karşılaştırır."""
    metric_names = REQUIRED_METRICS + [m for m in OPTIONAL_METRICS if m in reported.columns]
    lookup = reported.set_index(keys)
    records = []
    for group, part in oof.groupby(keys, sort=False):
        calculated = independent_metrics(part["y_true"], part["y_prob"])
        calculated["n_train"] = (
            n_samples - len(part) if train_sizes is None else train_sizes[group[-1]]
        )
        reference = lookup.loc[group]
        for metric in metric_names:
            expected = float(calculated[metric])
            observed = float(reference[metric])
            both_nan = math.isnan(expected) and math.isnan(observed)
            finite = math.isfinite(expected) and math.isfinite(observed)
            difference = abs(expected - observed) if finite else (0.0 if both_nan else math.inf)
            # Sayımlar tam eşleşmelidir; oranlarda yalnızca mutlak tolerans kullanılır.
            tolerance = (
                0.0 if metric in ("TP", "FP", "TN", "FN", "n_test", "n_train") else TOLERANCE
            )
            records.append(
                {
                    **dict(zip(keys, group, strict=True)),
                    "metric": metric,
                    "reported": observed,
                    "recomputed": expected,
                    "abs_diff": difference,
                    "passed": difference <= tolerance,
                }
            )
    return pd.DataFrame(records)


def verify_experiment(exp_id, cfg, oof_path=None, metrics_path=None, output_dir=None) -> bool:
    """Mevcut sonuç CSV'lerini kontrol eder; deney veya eğitim başlatmaz."""
    raw_dir = Path(cfg["paths"]["results_raw"])
    oof_path = Path(oof_path) if oof_path is not None else raw_dir / f"{exp_id}_oof.csv"
    metrics_path = (
        Path(metrics_path) if metrics_path is not None else raw_dir / f"{exp_id}_fold_metrics.csv"
    )
    for path in (oof_path, metrics_path):
        if not path.is_file():
            raise FileNotFoundError(f"Required result file is not available yet: {path}")
    if not exp_id or Path(exp_id).name != exp_id or exp_id in (".", ".."):
        raise ValueError("Experiment ID must be a file-safe name without a directory.")

    # Kontrol edilen dosyalar bir kez okunur; özette aynı baytların SHA256'sı kullanılır.
    oof_bytes, metric_bytes = oof_path.read_bytes(), metrics_path.read_bytes()
    oof = pd.read_csv(io.BytesIO(oof_bytes), converters={"y_prob": float})
    reported = pd.read_csv(io.BytesIO(metric_bytes))
    raw, folds = load_raw(cfg), load_folds(cfg)
    settings = load_config(cfg["paths"]["models_config"])
    expected_models = [item["name"] for item in settings["models"]]
    expected_models.append(settings["reference"]["name"])
    if exp_id == "EXP-RQ1-CLS-01":
        expected_models = ["GradientBoosting"]
        reported = reported.loc[reported["model"].eq("GradientBoosting")].copy()
    keys = validate_inputs(oof, reported, raw, folds, cfg, expected_models)
    for value in oof["exp_id"].unique():
        if not (value == exp_id or str(value).startswith((f"{exp_id}_", f"{exp_id}-"))):
            raise ValueError(f"Input contains a different experiment ID: {value!r}.")
    train_sizes = None
    if exp_id == "EXP-BASE-CLS-02":
        truth = raw.set_index(cfg["id_column"])[cfg["target"]]
        labels = folds[cfg["id_column"]].map(truth)
        train_sizes = {}
        for fold in folds["fold"].unique():
            counts = labels[folds["fold"] != fold].value_counts().reindex([0, 1], fill_value=0)
            train_sizes[fold] = 2 * int(counts.min())
    comparison = compare_metrics(oof, reported, keys, len(raw), train_sizes)
    passed = bool(comparison["passed"].all())
    destination = Path(output_dir) if output_dir is not None else Path("docs/validation")
    destination.mkdir(parents=True, exist_ok=True)
    comparison_path = destination / f"{exp_id}_metric_check.csv"
    note_path = destination / f"{exp_id}_metric_check.md"
    protected = {oof_path.resolve(), metrics_path.resolve()}
    if comparison_path.resolve() in protected or note_path.resolve() in protected:
        raise ValueError("Validation reports must not overwrite the experiment input files.")
    comparison.to_csv(comparison_path, index=False, lineterminator="\n")
    failed = comparison.loc[~comparison["passed"]]
    note = [
        f"# Independent metric verification — {exp_id}",
        "",
        f"Status: {'PASS' if passed else 'FAIL'}",
        f"Model/fold groups: {len(oof[keys].drop_duplicates())}",
        f"Values checked: {len(comparison)}; mismatches: {len(failed)}",
        f"Maximum absolute difference: {comparison['abs_diff'].max():.12g}",
        "",
        "## Method",
        "",
        "Predictions use y_prob >= 0.5. Rates are compared with absolute tolerance 0.000001",
        "and zero relative tolerance; integer counts must match exactly. Two undefined AUC",
        "values (NaN) match; any other non-finite comparison fails. Zero denominators in",
        "threshold metrics return zero, consistent with the project convention.",
        "Confusion counts are computed directly. AUC uses average ranks for tied scores.",
        "GPS uses the harmonic mean of positive and negative F1 (De Diego et al., 2022,",
        "Equation 17, https://doi.org/10.1007/s10489-021-03041-7).",
        "Neither src/evaluation/metrics.py nor sklearn metric functions are called.",
        "Child IDs, targets, fixed folds, model coverage, and group uniqueness are checked.",
        *(
            ["RQ1 audit covers only GradientBoosting (the model with stored OOF)."]
            if exp_id == "EXP-RQ1-CLS-01"
            else []
        ),
        *(
            ["Balanced training size is twice the minority count in each training fold."]
            if exp_id == "EXP-BASE-CLS-02"
            else []
        ),
        "This audit checks recorded predictions and metrics; it does not establish that",
        "training was leakage-free or that every planned RQ1 variant was delivered.",
        "",
        "## Input fingerprints",
        "",
        f"OOF: `{oof_path}`",
        f"SHA256: `{hashlib.sha256(oof_bytes).hexdigest()}`",
        f"Fold metrics: `{metrics_path}`",
        f"SHA256: `{hashlib.sha256(metric_bytes).hexdigest()}`",
        "",
        f"Detailed comparison: `{comparison_path}`",
        "",
    ]
    note_path.write_text("\n".join(note), encoding="utf-8")
    print(f"Verification {'PASSED' if passed else 'FAILED'}: {exp_id}")
    print(f"Checked values: {len(comparison)}; mismatches: {len(failed)}")
    print(f"Maximum absolute difference: {comparison['abs_diff'].max():.12g}")
    print(f"Comparison saved: {comparison_path}")
    print(f"Validation note saved: {note_path}")
    return passed


def main() -> int:
    """Komut satırı girdilerini okur; başarısız kontrolde sıfırdan farklı kod döndürür."""
    parser = argparse.ArgumentParser(description="Independently verify classification OOF metrics.")
    parser.add_argument("--exp-id", default="EXP-BASE-CLS-01")
    parser.add_argument("--oof", type=Path, help="Override the OOF CSV path.")
    parser.add_argument("--metrics", type=Path, help="Override the fold metrics CSV path.")
    parser.add_argument("--output-dir", type=Path, help="Validation report directory.")
    args = parser.parse_args()
    try:
        passed = verify_experiment(
            args.exp_id, load_config(), args.oof, args.metrics, args.output_dir
        )
    except (OSError, ValueError, TypeError, KeyError) as error:
        parser.exit(2, f"Verification could not run: {error}\n")
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
