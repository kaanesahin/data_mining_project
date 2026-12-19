"""Extension 1 şekillerini sonuç dosyalarından üretir (K4).

- e1_within: aynı tekniğin fold'lar arası Jaccard'ı; karışık etiket ve rastgele küme kıyaslarıyla.
- e1_across: teknik çiftlerinin Jaccard'ı ve üç tekniğin ortak çekirdek kümesinin boyutu.

Yalnızca results/ altındaki dosyaları okur.
Çalıştırma: python -m scripts.make_figures --only extension1

Sahip: K4 (Kaan) | Tarih: 19 Aralık 2026
"""

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.figure import Figure

from src.evaluation.plots import (
    SERIES,
    TECHNIQUE_LABELS,
    TECHNIQUE_ORDER,
    TEXT_PRIMARY,
    TEXT_SECONDARY,
    apply_style,
    save,
)
from src.extension1.stability import ACROSS, WITHIN

DASHED = (0, (6, 4))
PAIR_LABELS = {("mi", "l1"): "MI and L1", ("mi", "rf"): "MI and RF", ("l1", "rf"): "L1 and RF"}


def plot_within(summary: pd.DataFrame) -> Figure:
    """Mean Jaccard between the folds of one technique against the two references."""
    within = summary[summary["comparison"] == WITHIN]
    fig, axes = plt.subplots(1, len(TECHNIQUE_ORDER), figsize=(10.2, 3.7), sharey=True)
    for ax, technique in zip(axes, TECHNIQUE_ORDER, strict=True):
        part = within[within["technique_a"] == technique].sort_values("k")
        x = range(len(part))
        ax.plot(x, part["mean"], color=SERIES[0], marker="o", markersize=6, label="Real labels")
        ax.plot(
            x,
            part["shuffled_mean"],
            color=SERIES[1],
            marker="o",
            markersize=6,
            label="Shuffled labels (nothing to learn)",
        )
        ax.plot(
            x,
            part["random_expected"],
            color=TEXT_SECONDARY,
            linestyle=DASHED,
            linewidth=1.5,
            label="Random sets of the same size",
        )
        ax.set_xticks(x, part["k"].astype(str))
        ax.set_xlabel("Number of selected features (k)")
        ax.set_title(TECHNIQUE_LABELS[technique])
    axes[0].set_ylim(0, 1.02)
    axes[0].set_ylabel("Mean Jaccard between folds")
    fig.legend(
        *axes[0].get_legend_handles_labels(),
        loc="lower center",
        ncols=3,
        bbox_to_anchor=(0.5, -0.08),
        fontsize=9,
    )
    fig.tight_layout()
    return fig


def plot_across(summary: pd.DataFrame, sizes: pd.DataFrame) -> Figure:
    """Left: overlap of every pair of techniques. Right: size of the core set."""
    across = summary[summary["comparison"] == ACROSS]
    fig, (left, right) = plt.subplots(1, 2, figsize=(9.6, 3.9))
    for color, ((a, b), label) in zip(SERIES, PAIR_LABELS.items(), strict=False):
        part = across[(across["technique_a"] == a) & (across["technique_b"] == b)].sort_values("k")
        x = range(len(part))
        left.plot(x, part["mean"], color=color, marker="o", markersize=6, label=label)
    reference = across.drop_duplicates("k").sort_values("k")
    left.plot(
        range(len(reference)),
        reference["random_expected"],
        color=TEXT_SECONDARY,
        linestyle=DASHED,
        linewidth=1.5,
        label="Random sets",
    )
    left.set_xticks(range(len(reference)), reference["k"].astype(str))
    left.set_ylim(0, 1.02)
    left.set_ylabel("Mean Jaccard in the same fold")
    left.set_title("Overlap between techniques")
    left.legend(loc="upper left", fontsize=9)

    positions = np.arange(len(sizes))
    width = 0.36
    for offset, column, color, label in (
        (-width / 2 - 0.01, "core_size", SERIES[0], "Real labels"),
        (width / 2 + 0.01, "shuffled_mean", SERIES[1], "Shuffled labels (mean)"),
    ):
        right.bar(positions + offset, sizes[column], width=width, color=color, label=label)
        for position, value in zip(positions, sizes[column], strict=True):
            text = f"{value:.0f}" if column == "core_size" else f"{value:.1f}"
            right.annotate(
                text,
                (position + offset, value),
                xytext=(0, 3),
                textcoords="offset points",
                ha="center",
                fontsize=9,
                color=TEXT_PRIMARY,
            )
    right.set_xticks(positions, sizes["k"].astype(str))
    right.grid(axis="x", visible=False)
    right.set_axisbelow(True)
    right.set_ylabel("Features chosen by all three")
    right.set_title("Size of the core set")
    right.legend(loc="upper left", fontsize=9)
    for ax in (left, right):
        ax.set_xlabel("Number of selected features (k)")
    fig.tight_layout()
    return fig


def extension1_figures(cfg: dict) -> list[Path]:
    """Build the Extension 1 figures from the official result files."""
    tables = Path(cfg["paths"]["results_tables"])
    out = cfg["paths"]["results_figures"]
    summary = pd.read_csv(tables / "e1_jaccard.csv")
    sizes = pd.read_csv(tables / "core_set_sizes.csv")
    apply_style()
    written = save(plot_within(summary), out, "e1_within")
    written += save(plot_across(summary, sizes), out, "e1_across")
    return written
