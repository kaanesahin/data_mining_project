"""Kümeleme şekillerini sonuç dosyalarından üretir (K4).

- clu_k_selection: her algoritmada k'ya göre Silhouette; seçilen k ve %5 şartını sağlamayan
  çözümler işaretli.
- clu_profiles: öne çıkan algoritmanın kümelerini en çok ayıran değişkenler.
- clu_flourishing: öne çıkan algoritmanın kümelerinde flourishing oranı.
- rq1_clustering_ari: küçük kümelerin tam kümeyle uyumu (ARI) ve ADR-004 eşiği.

Model eğitmez. Yalnızca profil şekli, kayıtlı küme etiketleriyle veriden küme ortalaması alır.
Çalıştırma: python -m scripts.make_figures --only clustering

Sahip: K4 (Kaan) | Tarih: 19 Aralık 2026
"""

import re
import textwrap
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.figure import Figure

from src.clustering.experiments import FIXED, FULL_SET_ID
from src.clustering.profiles import standardized_means
from src.clustering.runner import load_clustering_settings, smallest_allowed_cluster
from src.common.io import load_raw
from src.common.preprocess import prepare_features, preprocessor_for
from src.evaluation.plots import (
    SERIES,
    TECHNIQUE_LABELS,
    TECHNIQUE_ORDER,
    TEXT_PRIMARY,
    TEXT_SECONDARY,
    apply_style,
    save,
)

ALGORITHM_LABELS = {"kmeans": "K-Means", "ward": "Ward", "gmm": "Gaussian mixture"}
# Blue and red arms with a neutral grey middle (reference palette, light surface).
DIVERGING = ["#2370cd", "#9dc8f7", "#efefef", "#f2a9a9", "#dc3c3d"]
PROFILE_ROWS = 12


def plot_k_selection(metrics: pd.DataFrame, summary: pd.DataFrame, min_size: int) -> Figure:
    """Silhouette against k for every algorithm.

    Hollow markers are solutions with a cluster below ``min_size`` children, which cannot be
    chosen (ADR-004); a ring marks the chosen k.
    """
    chosen = summary.set_index("algorithm")["k"]
    fig, ax = plt.subplots(figsize=(6.4, 4.2))
    for color, (name, label) in zip(SERIES, ALGORITHM_LABELS.items(), strict=False):
        part = metrics[metrics["algorithm"] == name].sort_values("k")
        allowed = part["min_cluster_size"] >= min_size
        ax.plot(part["k"], part["silhouette"], color=color, label=label, zorder=2)
        for mask, fill in ((allowed, color), (~allowed, "white")):
            ax.scatter(
                part.loc[mask, "k"],
                part.loc[mask, "silhouette"],
                s=40,
                facecolor=fill,
                edgecolor=color,
                linewidth=1.5,
                zorder=3,
            )
        best = part[part["k"] == chosen[name]]
        ax.scatter(
            best["k"], best["silhouette"], s=170, facecolor="none", edgecolor=TEXT_PRIMARY, zorder=4
        )
    ax.scatter([], [], s=40, facecolor="white", edgecolor=TEXT_SECONDARY, label="Below 5% rule")
    ax.scatter([], [], s=130, facecolor="none", edgecolor=TEXT_PRIMARY, label="Chosen k")
    ax.set_xticks(sorted(metrics["k"].unique()))
    ax.set_xlabel("Number of clusters (k)")
    ax.set_ylabel("Mean Silhouette")
    ax.set_title("Choosing the number of clusters, full feature set")
    ax.legend(loc="upper left", bbox_to_anchor=(1.0, 1.0), fontsize=9)
    return fig


def profile_matrix(means: pd.DataFrame, n_rows: int = PROFILE_ROWS) -> pd.DataFrame:
    """Features in rows, clusters in columns: the ``n_rows`` features that separate them most."""
    table = means.T
    strongest = table.abs().max(axis=1).sort_values(ascending=False, kind="stable")
    return table.loc[strongest.index[:n_rows]]


def short_description(text: str) -> str:
    """Dictionary description without the indicator number and the questionnaire codes."""
    text = re.sub(r"^(Indicator [\d.]+\w*|NOM|NPM):\s*", "", text)
    text = re.sub(r"\s*\((S1|T\d(?: T\d)*)\)\s*$", "", text)
    return textwrap.shorten(text, 62, placeholder="…")


def plot_profiles(
    matrix: pd.DataFrame, sizes: pd.Series, descriptions: pd.Series, algorithm: str
) -> Figure:
    """Heat map of standardized cluster means (distance from the overall mean in SD)."""
    limit = float(np.ceil(matrix.abs().to_numpy().max() * 2) / 2)
    cmap = LinearSegmentedColormap.from_list("blue_red", DIVERGING)
    fig, ax = plt.subplots(figsize=(4.6 + 1.1 * matrix.shape[1], 0.46 * len(matrix) + 1.3))
    image = ax.imshow(matrix.to_numpy(), cmap=cmap, vmin=-limit, vmax=limit, aspect="auto")
    for (row, column), value in np.ndenumerate(matrix.to_numpy()):
        ink = "white" if abs(value) > 0.75 * limit else TEXT_PRIMARY
        ax.text(column, row, f"{value:+.2f}", ha="center", va="center", color=ink, fontsize=9)
    ax.set_xticks(
        range(matrix.shape[1]),
        [f"Cluster {name}\n(n = {sizes[name]:,})" for name in matrix.columns],
        color=TEXT_PRIMARY,
    )
    labels = [
        f"{short_description(str(descriptions.get(name, name)))}  [{name}]" for name in matrix.index
    ]
    ax.set_yticks(range(len(matrix)), labels, fontsize=8, color=TEXT_PRIMARY)
    ax.set_xticks(np.arange(matrix.shape[1] + 1) - 0.5, minor=True)
    ax.set_yticks(np.arange(len(matrix) + 1) - 0.5, minor=True)
    ax.grid(False)
    ax.grid(which="minor", color="white", linewidth=2)
    ax.tick_params(which="both", length=0)
    for spine in ax.spines.values():
        spine.set_visible(False)
    bar = fig.colorbar(image, ax=ax, fraction=0.05, pad=0.03)
    bar.outline.set_visible(False)
    bar.set_label("Distance from the overall mean (SD)", color=TEXT_SECONDARY, fontsize=9)
    ax.set_title(f"Features that separate the {ALGORITHM_LABELS[algorithm]} clusters most")
    return fig


def plot_flourishing(rates: pd.DataFrame, overall: float, algorithm: str) -> Figure:
    """Share of flourishing children in every cluster, with the overall share as reference."""
    fig, ax = plt.subplots(figsize=(1.6 + 1.3 * len(rates), 4.0))
    positions = np.arange(len(rates))
    ax.bar(positions, 100 * rates["positive_rate"], width=0.45, color=SERIES[0], zorder=2)
    for position, rate in zip(positions, rates["positive_rate"], strict=True):
        ax.text(position, 100 * rate + 1.5, f"{100 * rate:.1f}%", ha="center", color=TEXT_PRIMARY)
    ax.axhline(100 * overall, color=TEXT_SECONDARY, linestyle=(0, (6, 4)), linewidth=1.5, zorder=3)
    ax.text(
        len(rates) - 0.45,
        100 * overall,
        f"All children\n{100 * overall:.1f}%",
        va="center",
        color=TEXT_SECONDARY,
        fontsize=9,
    )
    names = [f"Cluster {c}\n(n = {n:,})" for c, n in zip(rates["cluster"], rates["n"], strict=True)]
    ax.set_xticks(positions, names, color=TEXT_PRIMARY)
    ax.set_xlim(-0.6, len(rates) - 0.5)
    ax.set_ylim(0, 100)
    ax.grid(axis="x", visible=False)
    ax.set_ylabel("Flourishing children (%)")
    ax.set_title(f"Flourishing by {ALGORITHM_LABELS[algorithm]} cluster")
    return fig


def plot_rq1_ari(comparison: pd.DataFrame, min_ari: float) -> Figure:
    """Agreement of the reduced sets with the full-set clusters (fixed k), one panel each."""
    fixed = comparison[comparison["variant"] == FIXED]
    sizes = sorted(fixed["n_features"].unique())
    fig, axes = plt.subplots(1, len(ALGORITHM_LABELS), figsize=(10.2, 3.7), sharey=True)
    for ax, (algorithm, label) in zip(axes, ALGORITHM_LABELS.items(), strict=True):
        part = fixed[fixed["algorithm"] == algorithm]
        for color, technique in zip(SERIES, TECHNIQUE_ORDER, strict=False):
            line = part[part["technique"] == technique].set_index("n_features")["ari"]
            ax.plot(
                range(len(sizes)),
                line.reindex(sizes),
                color=color,
                marker="o",
                markersize=6,
                label=TECHNIQUE_LABELS[technique],
            )
        ax.axhline(
            min_ari,
            color=TEXT_SECONDARY,
            linestyle=(0, (6, 4)),
            linewidth=1.5,
            zorder=1,
            label=f"Comparable from ARI {min_ari}",
        )
        k = part["k"].iloc[0] if len(part) else "-"
        ax.set_title(f"{label} (k = {k})")
        ax.set_xticks(range(len(sizes)), [str(size) for size in sizes])
        ax.set_xlabel("Number of selected features")
    axes[0].set_ylabel("ARI with the full-set clusters")
    axes[0].set_ylim(min(-0.05, float(fixed["ari"].min()) - 0.05), 1.02)
    fig.legend(
        *axes[0].get_legend_handles_labels(),
        loc="lower center",
        ncols=len(TECHNIQUE_ORDER) + 1,
        bbox_to_anchor=(0.5, -0.08),
        fontsize=9,
    )
    fig.tight_layout()
    return fig


def clustering_figures(cfg: dict) -> list[Path]:
    """Build the clustering figures from the official result files."""
    raw_dir, tables = Path(cfg["paths"]["results_raw"]), Path(cfg["paths"]["results_tables"])
    out = cfg["paths"]["results_figures"]
    settings = load_clustering_settings(cfg)
    metrics = pd.read_csv(raw_dir / f"{FULL_SET_ID}_metrics.csv")
    summary = pd.read_csv(tables / "clu_full.csv")
    rates = pd.read_csv(tables / "clu_full_flourishing.csv")
    labels = pd.read_csv(raw_dir / f"{FULL_SET_ID}_labels.csv")
    if summary["headline"].sum() != 1:
        raise ValueError("clu_full.csv must mark exactly one headline algorithm.")
    algorithm = summary.loc[summary["headline"], "algorithm"].iloc[0]
    rates = rates[rates["algorithm"] == algorithm]

    raw = load_raw(cfg)
    X, _ = prepare_features(raw, cfg)
    Z = preprocessor_for(list(X.columns), cfg).fit_transform(X)
    part = labels[labels["algorithm"] == algorithm].set_index(cfg["id_column"])["cluster"]
    means = standardized_means(Z, part.loc[raw[cfg["id_column"]]].to_numpy())
    dictionary = pd.read_csv(cfg["paths"]["data_dictionary"], encoding="utf-8-sig")
    descriptions = dictionary.set_index("code")["description"]

    apply_style()
    written = save(
        plot_k_selection(metrics, summary, smallest_allowed_cluster(len(raw), settings)),
        out,
        "clu_k_selection",
    )
    sizes = rates.set_index("cluster")["n"]
    written += save(
        plot_profiles(profile_matrix(means), sizes, descriptions, algorithm), out, "clu_profiles"
    )
    overall = rates["n_positive"].sum() / rates["n"].sum()
    written += save(plot_flourishing(rates, overall, algorithm), out, "clu_flourishing")
    comparison = pd.read_csv(tables / "clu_rq1.csv")
    written += save(
        plot_rq1_ari(comparison, settings["comparable_min_ari"]), out, "rq1_clustering_ari"
    )
    return written
