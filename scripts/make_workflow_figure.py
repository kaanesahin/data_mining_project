"""Raporun Figure 1'ini, yani projenin iş akışı şemasını çizer.

Şema üç katmandır: veri hazırlığı, RQ1 değişken seçimi ve buradan beslenen üç analiz
(sınıflandırma, kümeleme, Extension 1). Kutulardaki bütün sayılar ayar dosyalarından ve
data/metadata'dan okunur: satır ve sütun sayısı, çıkarılan sütunlar, değişken türleri, fold sayısı,
seçim teknikleri ve k değerleri, model sayısı, kümeleme ayarları, ADR-003 ve ADR-004 eşikleri,
Extension 1 referansları. Elle yazılmış sayı yoktur; bir ayar değişirse şema da değişir.
Model eğitmez, sonuç dosyası okumaz, deney kaydına yazmaz.

Çıktı: results/figures/workflow.svg ve workflow.png (öteki şekillerle aynı stil).
Çalıştırma: python -m scripts.make_workflow_figure

Yazılar matplotlib'in kendi yazı tipiyle (DejaVu Sans) yazılır ve satırlar bu yazı tipiyle
ölçülerek bölünür; böylece her satır, hangi bilgisayarda çizilirse çizilsin kutusuna sığar.

Sahip: K1, K4 (Kaan) | Tarih: 21 Aralık 2026, yazı ölçümü 24 Aralık 2026
"""

from dataclasses import dataclass
from itertools import pairwise
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.axes import Axes
from matplotlib.colors import to_rgba
from matplotlib.figure import Figure
from matplotlib.font_manager import FontProperties
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch
from matplotlib.textpath import TextToPath

from src.clustering.plots import ALGORITHM_LABELS
from src.clustering.runner import load_clustering_settings
from src.common.io import load_config
from src.common.preprocess import CATEGORICAL, CONTINUOUS, load_feature_types
from src.evaluation.cv_runner import COMPARABLE_MAX_DROP
from src.evaluation.models import load_model_settings
from src.evaluation.plots import (
    REFERENCE,
    SERIES,
    TECHNIQUE_LABELS,
    TEXT_PRIMARY,
    TEXT_SECONDARY,
    apply_style,
    save,
)
from src.extension1.stability import load_e1_settings
from src.rq1.selection import load_rq1_settings

BASE_CONFIG = "configs/shared/base.yaml"
FIGURE_NAME = "workflow"

# Exclusion categories of exclusion_table.csv and how the figure names them, in this order.
EXCLUSION_LABELS = {
    "identifier": "identifier",
    "target": "target",
    "administrative": "survey design",
    "duplicate": "duplicates",
}
# A no-break space keeps a count and its name on one line when the text is wrapped.
NBSP = "\u00a0"
# The three analyses take categorical slots 1-3 in fixed order; shared steps stay neutral grey.
SHARED, CLASSIFICATION, CLUSTERING, EXTENSION = REFERENCE, SERIES[0], SERIES[1], SERIES[2]
ANALYSES = {
    "classification": ("Classification (RQ1)", CLASSIFICATION),
    "clustering": ("Clustering (RQ1)", CLUSTERING),
    "extension1": ("Extension 1 (stability)", EXTENSION),
}

# Geometry in figure units: 1 unit = 0.1 inch = 7.2 points.
UNIT_PT = 7.2
WIDTH = 90.0
MARGIN, GAP, ROW_GAP = 2.0, 3.0, 2.2
PAD = 0.9
HEADER_SIZE, TITLE_SIZE, DETAIL_SIZE = 10.0, 9.0, 8.0
DETAIL_SPACING = 1.25
# Matplotlib's own font, so the figure and its line breaks are the same on every computer.
FONT = "DejaVu Sans"
_TEXT_TO_PATH = TextToPath()


@dataclass(frozen=True)
class Box:
    """One step of the workflow: lower-left corner, size, text and look."""

    x: float
    y: float
    w: float
    h: float
    title: str
    lines: tuple[str, ...]
    color: str
    kind: str = "step"  # step, verdict (tinted) or extra (dashed, outside the main flow)

    @property
    def top(self) -> tuple[float, float]:
        return self.x + self.w / 2, self.y + self.h

    @property
    def bottom(self) -> tuple[float, float]:
        return self.x + self.w / 2, self.y


@dataclass(frozen=True)
class Layout:
    """Every box plus the positions of the frame, the arrow labels and the column headers."""

    height: float
    prep: list[Box]
    selection: Box
    columns: dict[str, list[Box]]
    frame: tuple[float, float]  # bottom and top of the data-preparation frame
    label_y: float  # arrow labels between the selection and the analyses
    header_y: float
    rule_y: float  # coloured line under every column header


def _join(items: list[str]) -> str:
    """``a, b and c`` for a list of names."""
    return items[0] if len(items) == 1 else f"{', '.join(items[:-1])} and {items[-1]}"


def _number(value: float) -> str:
    """Whole numbers with a thousands separator, other values as they are."""
    return f"{int(value):,}" if float(value).is_integer() else f"{value:g}"


def _percent(share: float) -> str:
    return f"{share:.0%}"


def workflow_facts(cfg: dict) -> dict:
    """Collect every number and name shown in the figure from the configuration files.

    Parameters
    ----------
    cfg : dict
        Shared configuration (configs/shared/base.yaml).

    Returns
    -------
    dict
        Values used in the box texts, e.g. ``rows``, ``n_features``, ``k_values``, ``n_models``.

    Raises
    ------
    ValueError
        If the excluded columns and the valid features do not add up to the raw column count, or
        the exclusion table has a category the figure does not name.
    """
    excluded = pd.read_csv(cfg["paths"]["exclusion_table"], encoding="utf-8-sig")
    by_category = excluded["category"].value_counts()
    unknown = sorted(set(by_category.index) - set(EXCLUSION_LABELS))
    if unknown:
        raise ValueError(f"Exclusion category(ies) without a label in the figure: {unknown}.")
    types = load_feature_types(cfg)
    rows, cols = cfg["raw_shape"]["rows"], cfg["raw_shape"]["cols"]
    if len(excluded) + len(types) != cols:
        raise ValueError(
            f"{len(excluded)} excluded columns and {len(types)} features do not make the "
            f"{cols} raw columns."
        )
    rq1 = load_rq1_settings(cfg)
    models = load_model_settings(cfg)
    clustering = load_clustering_settings(cfg)
    e1 = load_e1_settings(cfg)
    return {
        "rows": rows,
        "cols": cols,
        "n_excluded": len(excluded),
        "excluded": {name: int(by_category.get(name, 0)) for name in EXCLUSION_LABELS},
        "n_features": len(types),
        "n_continuous": int((types == CONTINUOUS).sum()),
        "n_categorical": int((types == CATEGORICAL).sum()),
        "n_folds": cfg["n_folds"],
        "seed": cfg["seed"],
        "techniques": [TECHNIQUE_LABELS[name] for name in rq1["techniques"]],
        "k_values": list(rq1["k_values"]),
        "min_folds": rq1["consensus"]["min_folds"],
        "n_sets": len(rq1["techniques"]) * len(rq1["k_values"]),
        "n_models": len(models["models"]),
        "reference": models["reference"]["name"],
        "max_drop": COMPARABLE_MAX_DROP,
        "algorithms": [ALGORITHM_LABELS[name] for name in clustering["algorithms"]],
        "k_min": clustering["k_min"],
        "k_max": clustering["k_max"],
        "pca_variance": clustering["pca_variance"],
        "min_cluster_share": clustering["min_cluster_share"],
        "min_ari": clustering["comparable_min_ari"],
        "random_repeats": e1["random_repeats"],
        "shuffled_repeats": e1["shuffled_repeats"],
    }


def workflow_steps(facts: dict) -> dict[str, list[tuple[str, list[str], str]]]:
    """Text of every step as (title, detail paragraphs, kind), built from ``facts`` only."""
    f = facts
    excluded = ", ".join(
        f"{f['excluded'][key]}{NBSP}{label.replace(' ', NBSP)}"
        for key, label in EXCLUSION_LABELS.items()
    )
    ks = ", ".join(str(k) for k in f["k_values"])
    n_techniques = len(f["techniques"])
    return {
        "prep": [
            (
                "NSCH 2023 survey file",
                [f"{_number(f['rows'])} children, {f['cols']} columns"],
                "step",
            ),
            (
                "Column exclusion",
                [
                    f"{f['n_excluded']} columns out: {excluded}",
                    (
                        f"{f['n_features']} features: {f['n_continuous']} continuous, "
                        f"{f['n_categorical']} categorical"
                    ),
                ],
                "step",
            ),
            (
                "Special survey codes",
                ["'Not applicable' is its own category; 'missing' is imputed"],
                "step",
            ),
            (
                f"{f['n_folds']} stratified folds",
                [
                    (
                        f"seed {f['seed']}; in selection and classification, imputing and "
                        "scaling are fitted on the training rows only"
                    )
                ],
                "step",
            ),
        ],
        "selection": [
            (
                "RQ1 feature selection in the training rows of every fold",
                [
                    f"{', '.join(f['techniques'])}; k = {ks}",
                    (
                        f"Consensus set: features chosen in at least {f['min_folds']} of the "
                        f"{f['n_folds']} folds"
                    ),
                ],
                "step",
            )
        ],
        "classification": [
            (
                "Input",
                [
                    (
                        f"all {f['n_features']} features and the {f['n_sets']} reduced sets; "
                        f"same {f['n_folds']} folds"
                    )
                ],
                "step",
            ),
            (
                f"{f['n_models']} classifiers + {f['reference']}",
                ["CA, Precision, Recall, F1, AUC and GPS on the test folds"],
                "step",
            ),
            (
                "Verdict (ADR-003)",
                [f"AUC and F1 at most {f['max_drop']:g} below the full set"],
                "verdict",
            ),
            (
                "Additional analysis",
                ["undersampling and a learning curve, in the training rows only"],
                "extra",
            ),
        ],
        "clustering": [
            (
                "Input",
                [
                    (
                        f"all {f['n_features']} features and the {f['n_sets']} consensus "
                        "sets, imputed and scaled on all children; "
                        f"PCA to {_percent(f['pca_variance'])} of the variance"
                    )
                ],
                "step",
            ),
            (
                f"{len(f['algorithms'])} algorithms, k = {f['k_min']}–{f['k_max']}",
                [
                    (
                        f"{_join(f['algorithms'])}; highest Silhouette with every cluster "
                        f"at least {_percent(f['min_cluster_share'])} of the children"
                    )
                ],
                "step",
            ),
            (
                "Profiles and flourishing rates",
                ["the target is used only after clustering"],
                "step",
            ),
            (
                "Verdict (ADR-004)",
                [f"ARI at least {f['min_ari']:g}, flourishing order kept"],
                "verdict",
            ),
        ],
        "extension1": [
            (
                "Input",
                [
                    "the features selected in every fold:",
                    (
                        f"{f['n_folds']} folds × {n_techniques} techniques × "
                        f"{len(f['k_values'])} k values"
                    ),
                ],
                "step",
            ),
            ("Jaccard index", ["between folds and between techniques"], "step"),
            ("Core set", [f"in the consensus sets of all {n_techniques} techniques"], "step"),
            (
                "References",
                [
                    (
                        f"{_number(f['random_repeats'])} random sets, "
                        f"{f['shuffled_repeats']} shuffled-label runs"
                    )
                ],
                "step",
            ),
        ],
    }


def _text_width(text: str, size: float, weight: str = "normal") -> float:
    """Width of one line of text in figure units, measured with the figure font."""
    prop = FontProperties(family=FONT, size=size, weight=weight)
    width, _, _ = _TEXT_TO_PATH.get_text_width_height_descent(text, prop, ismath=False)
    return width / UNIT_PT


def _wrap(paragraphs: list[str], width: float) -> tuple[str, ...]:
    """Wrap the detail paragraphs to the inner width of a box, measuring every line.

    Words are split at ordinary spaces only, so a no-break space keeps a count and its name on
    one line.

    Raises
    ------
    ValueError
        If a single word is wider than the box.
    """
    inner = width - 2 * PAD
    lines: list[str] = []
    for text in paragraphs:
        line = ""
        for word in (w for w in text.split(" ") if w):
            candidate = f"{line} {word}" if line else word
            if line and _text_width(candidate, DETAIL_SIZE) > inner:
                lines.append(line)
                line = word
            else:
                line = candidate
        if line:
            lines.append(line)
    too_wide = [line for line in lines if _text_width(line, DETAIL_SIZE) > inner]
    if too_wide:
        raise ValueError(f"Text is wider than its box: {too_wide[0]!r}")
    return tuple(lines)


def _check_title(title: str, width: float) -> None:
    """Refuse a box title that does not fit on one line of the box."""
    if _text_width(title, TITLE_SIZE, "bold") > width - 2 * PAD:
        raise ValueError(f"Title is wider than its box: {title!r}")


def _box_height(n_lines: int) -> float:
    """Height that holds a title line and ``n_lines`` detail lines."""
    return 2 * PAD + _content_height(n_lines)


def _content_height(n_lines: int) -> float:
    """Height of a title line, the gap below it and ``n_lines`` detail lines."""
    title = 1.3 * TITLE_SIZE / UNIT_PT
    return title + 0.4 + n_lines * DETAIL_SPACING * DETAIL_SIZE / UNIT_PT


def workflow_layout(facts: dict) -> Layout:
    """Place every step from the top down; box heights follow the length of their text.

    The analysis columns are aligned row by row: the boxes of one row share the height of the
    tallest of them.
    """
    steps = workflow_steps(facts)
    inner = WIDTH - 2 * MARGIN
    prep_w = (inner - 3 * GAP) / 4
    col_w = (inner - 2 * GAP) / 3
    prep_lines = [_wrap(detail, prep_w) for _, detail, _ in steps["prep"]]
    sel_title, sel_detail, _ = steps["selection"][0]
    sel_lines = _wrap(sel_detail, inner)
    col_lines = {name: [_wrap(d, col_w) for _, d, _ in steps[name]] for name in ANALYSES}
    for title, _, _ in steps["prep"]:
        _check_title(title, prep_w)
    _check_title(sel_title, inner)
    for name in ANALYSES:
        for title, _, _ in steps[name]:
            _check_title(title, col_w)
    n_rows = len(steps["classification"])
    if any(len(steps[name]) != n_rows for name in ANALYSES):
        raise ValueError("Every analysis column must have the same number of steps.")

    # Heights from the top down, then y positions measured from the bottom.
    prep_h = max(_box_height(len(lines)) for lines in prep_lines)
    sel_h = _box_height(len(sel_lines))
    row_h = [max(_box_height(len(col_lines[n][i])) for n in ANALYSES) for i in range(n_rows)]
    frame_label, frame_pad, to_selection, to_columns, header = 2.4, 1.0, 3.5, 4.2, 3.2
    height = (
        0.4
        + frame_label
        + prep_h
        + frame_pad
        + to_selection
        + sel_h
        + to_columns
        + header
        + sum(row_h)
        + ROW_GAP * (n_rows - 1)
        + 0.4
    )
    frame_top = height - 0.4
    prep_y = frame_top - frame_label - prep_h
    frame_bottom = prep_y - frame_pad
    sel_y = frame_bottom - to_selection - sel_h
    header_y = sel_y - to_columns - 1.0
    rule_y = header_y - 1.3
    prep = [
        Box(MARGIN + i * (prep_w + GAP), prep_y, prep_w, prep_h, title, lines, SHARED)
        for i, ((title, _, _), lines) in enumerate(zip(steps["prep"], prep_lines, strict=True))
    ]
    selection = Box(MARGIN, sel_y, inner, sel_h, sel_title, sel_lines, SHARED)
    columns = {}
    for j, (name, (_, color)) in enumerate(ANALYSES.items()):
        x, top, boxes = MARGIN + j * (col_w + GAP), sel_y - to_columns - header, []
        for i, (title, _, kind) in enumerate(steps[name]):
            top -= row_h[i] if i == 0 else row_h[i] + ROW_GAP
            boxes.append(Box(x, top, col_w, row_h[i], title, col_lines[name][i], color, kind))
        columns[name] = boxes
    return Layout(
        height=height,
        prep=prep,
        selection=selection,
        columns=columns,
        frame=(frame_bottom, frame_top),
        label_y=sel_y - to_columns / 2 + 0.3,
        header_y=header_y,
        rule_y=rule_y,
    )


def _draw_box(ax: Axes, box: Box) -> None:
    verdict, extra = box.kind == "verdict", box.kind == "extra"
    ax.add_patch(
        FancyBboxPatch(
            (box.x, box.y),
            box.w,
            box.h,
            boxstyle="round,pad=0,rounding_size=0.8",
            facecolor=to_rgba(box.color, 0.12) if verdict else "white",
            edgecolor=box.color,
            linewidth=1.8 if verdict else 1.2,
            linestyle=(0, (4, 3)) if extra else "solid",
            gid="step",
        )
    )
    # The text block is centred vertically, so boxes taller than their text stay balanced.
    cx = box.x + box.w / 2
    top = box.y + (box.h + _content_height(len(box.lines))) / 2
    title_h = 1.3 * TITLE_SIZE / UNIT_PT
    ax.text(
        cx,
        top - title_h / 2,
        box.title,
        ha="center",
        va="center",
        fontsize=TITLE_SIZE,
        fontfamily=FONT,
        fontweight="bold",
        color=TEXT_PRIMARY,
    )
    ax.text(
        cx,
        top - title_h - 0.4,
        "\n".join(box.lines),
        ha="center",
        va="top",
        fontsize=DETAIL_SIZE,
        fontfamily=FONT,
        color=TEXT_SECONDARY,
        linespacing=DETAIL_SPACING,
    )


def _arrow(ax: Axes, start: tuple[float, float], end: tuple[float, float]) -> None:
    ax.add_patch(
        FancyArrowPatch(
            start,
            end,
            arrowstyle="-|>",
            mutation_scale=10,
            color=TEXT_SECONDARY,
            linewidth=1.2,
            shrinkA=0,
            shrinkB=0,
        )
    )


def plot_workflow(facts: dict) -> Figure:
    """Draw the workflow from data preparation to the three analyses.

    Parameters
    ----------
    facts : dict
        Output of :func:`workflow_facts`.

    Returns
    -------
    matplotlib.figure.Figure
        The figure; the caption belongs to the report, not to the image.
    """
    layout = workflow_layout(facts)
    fig, ax = plt.subplots(figsize=(WIDTH / 10, layout.height / 10))
    fig.subplots_adjust(left=0, right=1, bottom=0, top=1)
    ax.set_xlim(0, WIDTH)
    ax.set_ylim(0, layout.height)
    ax.axis("off")

    # Data preparation: a frame around the shared steps, joined from left to right.
    bottom, top = layout.frame
    ax.add_patch(
        FancyBboxPatch(
            (MARGIN - 1, bottom),
            WIDTH - 2 * MARGIN + 2,
            top - bottom,
            boxstyle="round,pad=0,rounding_size=1",
            facecolor="none",
            edgecolor=SHARED,
            linewidth=0.8,
        )
    )
    ax.text(
        MARGIN,
        top - 1.2,
        "Data preparation",
        va="center",
        fontsize=HEADER_SIZE,
        fontfamily=FONT,
        fontweight="bold",
        color=TEXT_PRIMARY,
    )
    for box in layout.prep:
        _draw_box(ax, box)
    for left, right in pairwise(layout.prep):
        middle = left.y + left.h / 2
        _arrow(ax, (left.x + left.w, middle), (right.x, middle))
    _draw_box(ax, layout.selection)
    _arrow(ax, (WIDTH / 2, bottom), layout.selection.top)

    # The three analyses: what each one takes from the selection, a header and its steps.
    carried = {
        "classification": f"{facts['n_sets']} reduced sets per fold",
        "clustering": f"{facts['n_sets']} consensus sets",
        "extension1": "selection log",
    }
    for name, (header, color) in ANALYSES.items():
        column = layout.columns[name]
        left, width = column[0].x, column[0].w
        cx = left + width / 2
        _arrow(ax, (cx, layout.selection.y), (cx, layout.header_y + 1.1))
        ax.text(
            cx + 0.8,
            layout.label_y,
            carried[name],
            va="center",
            fontsize=DETAIL_SIZE,
            fontfamily=FONT,
            style="italic",
            color=TEXT_SECONDARY,
        )
        ax.text(
            cx,
            layout.header_y,
            header,
            ha="center",
            va="center",
            fontsize=HEADER_SIZE,
            fontfamily=FONT,
            fontweight="bold",
            color=TEXT_PRIMARY,
        )
        ax.plot(
            [left, left + width],
            [layout.rule_y] * 2,
            color=color,
            linewidth=2.5,
            solid_capstyle="round",
        )
        for box in column:
            _draw_box(ax, box)
        for upper, lower in pairwise(column):
            if lower.kind != "extra":
                _arrow(ax, upper.bottom, lower.top)
    return fig


def workflow_figure(cfg: dict, out_dir: str | Path | None = None) -> list[Path]:
    """Build Figure 1 from the configuration and write it as SVG and PNG.

    Parameters
    ----------
    cfg : dict
        Shared configuration (configs/shared/base.yaml).
    out_dir : str or Path, optional
        Output folder; ``paths.results_figures`` if not given.

    Returns
    -------
    list of Path
        The written files (``workflow.svg``, ``workflow.png``).
    """
    apply_style()
    fig = plot_workflow(workflow_facts(cfg))
    return save(fig, out_dir or cfg["paths"]["results_figures"], FIGURE_NAME)


def main() -> None:
    for path in workflow_figure(load_config(BASE_CONFIG)):
        print(path.as_posix())


if __name__ == "__main__":
    main()
