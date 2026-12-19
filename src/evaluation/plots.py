"""Sınıflandırma şekillerini sonuç dosyalarından üretir (RQ1, K2).

- ROC: tam kümede ortalama AUC'si en yüksek 5 model (Dummy hariç), tek grafikte.
- Confusion matrix: en iyi modelin (cls_full.csv ``best``) 5 fold'un test satırlarının toplamı.
- Öğrenme eğrisi (EXP-BASE-CLS-03, sampling ek analizi): eğitim örneklemi büyüklüğüne göre AUC ve
  F1; tablo varsa üretilir.
- Metrik - k: en iyi modelin AUC ve F1'i, her teknik için k = 10, 25, 50, 100; tam küme değeri ve
  ADR-003 karşılaştırma bandı (tam küme - 0,02) ile.

Şekiller yalnızca results/ altındaki dosyaları okur, model eğitmez. Her şekil results/figures'a
SVG ve PNG olarak yazılır. Çalıştırma: python -m scripts.make_figures

Sahip: K2 (Osman) | Tarih: 15 Aralık 2026 | Güncelleme: 18 Aralık 2026 (değişken sayısı veriden)
"""

from pathlib import Path

import matplotlib
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.figure import Figure
from sklearn.metrics import roc_curve

from src.common.preprocess import load_feature_types
from src.evaluation.cv_runner import COMPARABLE_MAX_DROP

# Categorical slots 1-5 of the reference palette (dataviz skill), fixed order, validated for lines.
SERIES = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac"]
TEXT_PRIMARY = "#191919"
TEXT_SECONDARY = "#666666"
GRID = "#e5e5e5"
REFERENCE = "#8c8c8c"
# Sequential blue for the confusion matrix (light -> dark, one hue).
SEQUENTIAL = ["#f3f8fe", "#a9cdf5", "#1f6fd0", "#0b3d7a"]
TECHNIQUE_ORDER = ["mi", "l1", "rf"]
TECHNIQUE_LABELS = {
    "mi": "Mutual information",
    "l1": "L1 logistic regression",
    "rf": "Random forest",
}
CLASS_LABELS = ["Not flourishing (0)", "Flourishing (1)"]
FPR_GRID = np.linspace(0.0, 1.0, 201)
REFERENCE_MODEL = "Dummy"


def apply_style() -> None:
    """Shared, recessive figure style: thin marks, light grid, text in text colours."""
    plt.rcParams.update(
        {
            "figure.dpi": 100,
            "savefig.dpi": 200,
            "savefig.bbox": "tight",
            "font.size": 10,
            "axes.edgecolor": GRID,
            "axes.labelcolor": TEXT_PRIMARY,
            "axes.titlesize": 11,
            "axes.titleweight": "bold",
            "axes.titlecolor": TEXT_PRIMARY,
            "axes.grid": True,
            "grid.color": GRID,
            "grid.linewidth": 0.8,
            "axes.spines.top": False,
            "axes.spines.right": False,
            "xtick.color": TEXT_SECONDARY,
            "ytick.color": TEXT_SECONDARY,
            "legend.frameon": False,
            "lines.linewidth": 2.0,
        }
    )


def save(fig: Figure, out_dir: str | Path, name: str) -> list[Path]:
    """Write ``name``.svg and ``name``.png into ``out_dir`` and close the figure."""
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    paths = [out / f"{name}.svg", out / f"{name}.png"]
    for path in paths:
        fig.savefig(path, metadata={"Date": None} if path.suffix == ".svg" else None)
    plt.close(fig)
    return paths


def top_models(summary: pd.DataFrame, n: int = 5) -> list[str]:
    """The ``n`` models with the highest mean AUC, Dummy excluded; ties keep the table order."""
    candidates = summary[summary["model"] != REFERENCE_MODEL]
    ranked = candidates.sort_values("AUC_mean", ascending=False, kind="stable")
    return ranked["model"].head(n).tolist()


def mean_roc(oof: pd.DataFrame, model: str) -> tuple[np.ndarray, np.ndarray]:
    """Vertical average of the per-fold ROC curves of one model on ``FPR_GRID``.

    Each fold's curve comes from its own test rows only, as the fold AUCs do; averaging the
    curves keeps the figure consistent with the reported mean AUC.
    """
    rows = oof[oof["model"] == model]
    if rows.empty:
        raise ValueError(f"No out-of-fold predictions for model {model!r}.")
    curves = []
    for _, fold in rows.groupby("fold", sort=True):
        fpr, tpr, _ = roc_curve(fold["y_true"], fold["y_prob"])
        curve = np.interp(FPR_GRID, fpr, tpr)
        curve[0] = 0.0
        curves.append(curve)
    tpr_mean = np.mean(curves, axis=0)
    tpr_mean[-1] = 1.0
    return FPR_GRID, tpr_mean


def plot_roc(oof: pd.DataFrame, summary: pd.DataFrame, n_features: int, n: int = 5) -> Figure:
    """ROC curves of the top ``n`` models (mean over folds) with the chance line."""
    models = top_models(summary, n)
    auc = summary.set_index("model")
    fig, ax = plt.subplots(figsize=(5.6, 5.0))
    ax.plot([0, 1], [0, 1], color=REFERENCE, linewidth=1.2, linestyle="--", label="Chance (0.500)")
    for color, model in zip(SERIES, models, strict=False):
        fpr, tpr = mean_roc(oof, model)
        mean, std = auc.loc[model, "AUC_mean"], auc.loc[model, "AUC_std"]
        ax.plot(fpr, tpr, color=color, label=f"{model} ({mean:.3f} ± {std:.3f})")
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.set_aspect("equal")
    ax.set_xlabel("False positive rate (1 - specificity)")
    ax.set_ylabel("True positive rate (recall)")
    ax.set_title(f"ROC curves, top {len(models)} models, all {n_features} features")
    ax.legend(
        title="Model (mean AUC ± SD, 5 folds)", loc="lower right", fontsize=9, title_fontsize=9
    )
    return fig


def confusion_totals(fold_metrics: pd.DataFrame, model: str) -> np.ndarray:
    """2 × 2 counts of ``model`` summed over the folds; rows = true class, columns = predicted."""
    rows = fold_metrics[fold_metrics["model"] == model]
    if rows.empty:
        raise ValueError(f"No fold metrics for model {model!r}.")
    tp, fp, tn, fn = (int(rows[name].sum()) for name in ["TP", "FP", "TN", "FN"])
    return np.array([[tn, fp], [fn, tp]])


def plot_confusion(counts: np.ndarray, model: str, n_features: int) -> Figure:
    """Confusion matrix with counts and the share of each true class (row %)."""
    shares = counts / counts.sum(axis=1, keepdims=True)
    cmap = matplotlib.colors.LinearSegmentedColormap.from_list("blue", SEQUENTIAL)
    fig, ax = plt.subplots(figsize=(4.8, 4.2))
    ax.imshow(shares, cmap=cmap, vmin=0, vmax=1)
    ax.grid(False)
    for spine in ax.spines.values():
        spine.set_visible(False)
    for i in range(2):
        for j in range(2):
            ink = "white" if shares[i, j] > 0.6 else TEXT_PRIMARY
            ax.text(
                j,
                i - 0.08,
                f"{counts[i, j]}",
                ha="center",
                va="center",
                color=ink,
                fontsize=14,
                fontweight="bold",
            )
            ax.text(
                j,
                i + 0.18,
                f"{shares[i, j]:.1%} of row",
                ha="center",
                va="center",
                color=ink,
                fontsize=9,
            )
    ax.set_xticks([0, 1], CLASS_LABELS)
    ax.set_yticks([0, 1], CLASS_LABELS, rotation=90, va="center")
    ax.tick_params(length=0)
    ax.set_xlabel("Predicted class (threshold 0.5)")
    ax.set_ylabel("True class")
    ax.set_title(f"{model}, all {n_features} features, 5 test folds (n = {int(counts.sum()):,})")
    return fig


def plot_metric_vs_k(rq1: pd.DataFrame, full: pd.DataFrame, model: str, n_features: int) -> Figure:
    """AUC and F1 of ``model`` against k for each technique, with the full-set value and the
    ADR-003 band (a drop of at most 0.02 still counts as comparable)."""
    rows = rq1[rq1["model"] == model]
    if rows.empty:
        raise ValueError(f"No reduced-set results for model {model!r}.")
    full_row = full.set_index("model").loc[model]
    ks = sorted(rows["k"].unique())
    positions = {k: i for i, k in enumerate(ks)}
    fig, axes = plt.subplots(1, 2, figsize=(9.6, 4.0))
    for ax, metric in zip(axes, ["AUC", "F1"], strict=True):
        reference = full_row[f"{metric}_mean"]
        ax.axhspan(reference - COMPARABLE_MAX_DROP, reference, color=GRID, alpha=0.7, linewidth=0)
        ax.axhline(reference, color=REFERENCE, linestyle="--", linewidth=1.2)
        ax.text(
            len(ks) - 0.55,
            reference,
            f"{n_features} features\n{reference:.3f}",
            color=TEXT_SECONDARY,
            fontsize=8,
            va="center",
            ha="left",
        )
        for color, technique in zip(SERIES, TECHNIQUE_ORDER, strict=False):
            part = rows[rows["technique"] == technique].sort_values("k")
            if part.empty:
                continue
            x = [positions[k] for k in part["k"]]
            ax.plot(
                x,
                part[f"{metric}_mean"],
                color=color,
                marker="o",
                markersize=6,
                label=TECHNIQUE_LABELS.get(technique, technique),
            )
        ax.set_xticks(range(len(ks)), [str(k) for k in ks])
        ax.set_xlim(-0.3, len(ks) - 0.6)
        ax.set_xlabel("Number of selected features (k)")
        ax.set_ylabel(f"Mean {metric} (5 folds)")
        ax.set_title(metric)
    axes[0].legend(loc="lower right", fontsize=9)
    fig.suptitle(
        f"{model}: reduced sets against all {n_features} features "
        f"(grey band = comparable, drop ≤ {COMPARABLE_MAX_DROP})",
        fontsize=10,
        color=TEXT_PRIMARY,
    )
    fig.tight_layout()
    return fig


def classification_figures(cfg: dict) -> list[Path]:
    """Build the three RQ1 classification figures from the official result files."""
    raw_dir = Path(cfg["paths"]["results_raw"])
    tables = Path(cfg["paths"]["results_tables"])
    out = cfg["paths"]["results_figures"]
    full = pd.read_csv(tables / "cls_full.csv")
    rq1 = pd.read_csv(tables / "cls_rq1.csv")
    oof = pd.read_csv(raw_dir / f"{full['exp_id'].iloc[0]}_oof.csv")
    fold_metrics = pd.read_csv(raw_dir / f"{full['exp_id'].iloc[0]}_fold_metrics.csv")
    best = full.loc[full["best"], "model"]
    if len(best) != 1:
        raise ValueError("cls_full.csv must mark exactly one best model.")
    best = best.iloc[0]
    n_features = len(load_feature_types(cfg))
    apply_style()
    written = []
    written += save(plot_roc(oof, full, n_features), out, "cls_roc_top5")
    written += save(
        plot_confusion(confusion_totals(fold_metrics, best), best, n_features),
        out,
        f"cls_confusion_{best}",
    )
    written += save(plot_metric_vs_k(rq1, full, best, n_features), out, "rq1_metric_vs_k")
    written += learning_curve_figures(cfg)
    return written


def plot_learning_curve(table: pd.DataFrame) -> Figure:
    """AUC and F1 against the number of training children (log scale), one line per model.

    Bars show ± one standard deviation over the 5 folds; a ring marks the smallest sample whose
    AUC is within the ADR-003 distance of the full training fold (``smallest_sufficient``).
    """
    models = list(dict.fromkeys(table["model"]))
    fig, axes = plt.subplots(1, 2, figsize=(9.6, 4.0))
    for ax, metric in zip(axes, ["AUC", "F1"], strict=True):
        for color, model in zip(SERIES, models, strict=False):
            part = table[table["model"] == model].sort_values("n_train_mean")
            ax.errorbar(
                part["n_train_mean"],
                part[f"{metric}_mean"],
                yerr=part[f"{metric}_std"],
                color=color,
                marker="o",
                markersize=6,
                capsize=3,
                elinewidth=1,
                label=model,
            )
            if metric == "AUC" and "smallest_sufficient" in part:
                ring = part[part["smallest_sufficient"]]
                ax.scatter(
                    ring["n_train_mean"],
                    ring["AUC_mean"],
                    s=160,
                    facecolors="none",
                    edgecolors=color,
                    linewidths=1.5,
                    zorder=3,
                )
        ax.set_xscale("log")
        ticks = sorted(table["n_train_mean"].round().astype(int).unique())
        ax.set_xticks(ticks, [f"{tick:,}" for tick in ticks])
        ax.minorticks_off()
        ax.set_xlabel("Training children per fold (log scale)")
        ax.set_ylabel(f"Mean {metric} (5 test folds)")
        ax.set_title(metric)
    axes[0].legend(loc="lower right", fontsize=9)
    fig.suptitle(
        "Learning curve: stratified training samples, full test folds "
        "(ring = smallest sample within 0.01 AUC of the full fold)",
        fontsize=10,
        color=TEXT_PRIMARY,
    )
    fig.tight_layout()
    return fig


def learning_curve_figures(cfg: dict) -> list[Path]:
    """cls_learning_curve.svg/.png from results/tables/cls_learning_curve.csv, if it exists."""
    path = Path(cfg["paths"]["results_tables"]) / "cls_learning_curve.csv"
    if not path.exists():
        return []
    apply_style()
    return save(
        plot_learning_curve(pd.read_csv(path)),
        cfg["paths"]["results_figures"],
        "cls_learning_curve",
    )
