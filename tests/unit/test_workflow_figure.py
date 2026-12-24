"""Tests for scripts/make_workflow_figure.py (Figure 1, K1/K4)."""

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import pandas as pd
import pytest

from scripts import make_workflow_figure as wf
from src.common.io import load_config
from src.evaluation.plots import apply_style
from src.rq1.selection import DEFAULT_RQ1_CONFIG

BASE_CONFIG = "configs/shared/base.yaml"


@pytest.fixture(autouse=True)
def close_figures():
    yield
    plt.close("all")


@pytest.fixture(scope="module")
def cfg():
    return load_config(BASE_CONFIG)


@pytest.fixture(scope="module")
def facts(cfg):
    return wf.workflow_facts(cfg)


def _texts(fig) -> str:
    return "\n".join(text.get_text() for text in fig.axes[0].texts).replace(wf.NBSP, " ")


def test_facts_come_from_the_configuration(cfg, facts):
    rq1 = load_config(cfg["paths"].get("rq1_config", DEFAULT_RQ1_CONFIG))
    clustering = load_config(cfg["paths"]["clustering_config"])
    e1 = load_config(cfg["paths"]["extension1_config"])
    types = pd.read_csv(cfg["paths"]["feature_types"])
    assert (facts["rows"], facts["cols"]) == (cfg["raw_shape"]["rows"], cfg["raw_shape"]["cols"])
    assert facts["n_features"] == len(types)
    assert facts["n_excluded"] + facts["n_features"] == facts["cols"]
    assert sum(facts["excluded"].values()) == facts["n_excluded"]
    assert facts["n_continuous"] + facts["n_categorical"] == facts["n_features"]
    assert facts["k_values"] == rq1["k_values"]
    assert facts["n_sets"] == len(rq1["techniques"]) * len(rq1["k_values"])
    assert facts["min_folds"] == rq1["consensus"]["min_folds"]
    assert (facts["k_min"], facts["k_max"]) == (clustering["k_min"], clustering["k_max"])
    assert facts["min_ari"] == clustering["comparable_min_ari"]
    assert facts["random_repeats"] == e1["random_repeats"]
    assert facts["n_folds"] == cfg["n_folds"]


def test_unknown_exclusion_category_is_refused(cfg, tmp_path):
    table = pd.read_csv(cfg["paths"]["exclusion_table"])
    table.loc[0, "category"] = "something new"
    path = tmp_path / "exclusion_table.csv"
    table.to_csv(path, index=False)
    changed = {**cfg, "paths": {**cfg["paths"], "exclusion_table": str(path)}}
    with pytest.raises(ValueError, match="without a label"):
        wf.workflow_facts(changed)


def test_counts_that_do_not_add_up_are_refused(cfg):
    changed = {**cfg, "raw_shape": {**cfg["raw_shape"], "cols": cfg["raw_shape"]["cols"] + 1}}
    with pytest.raises(ValueError, match="do not make"):
        wf.workflow_facts(changed)


def test_figure_shows_the_configured_numbers(facts):
    text = _texts(wf.plot_workflow(facts))
    expected = [
        f"{facts['rows']:,} children, {facts['cols']} columns",
        f"{facts['n_excluded']} columns out",
        f"{facts['n_features']} features: {facts['n_continuous']} continuous",
        f"k = {', '.join(str(k) for k in facts['k_values'])}",
        f"at least {facts['min_folds']} of the {facts['n_folds']} folds",
        f"{facts['n_models']} classifiers + {facts['reference']}",
        f"at most {facts['max_drop']:g} below the full set",
        f"k = {facts['k_min']}–{facts['k_max']}",
        f"ARI at least {facts['min_ari']:g}",
        f"{facts['random_repeats']:,} random sets",
    ]
    flat = " ".join(text.split())
    for part in expected:
        assert part in flat, part


def test_every_text_stays_inside_its_box(facts):
    apply_style()
    fig = wf.plot_workflow(facts)
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    ax = fig.axes[0]
    boxes = [patch.get_window_extent(renderer) for patch in ax.patches if patch.get_gid() == "step"]
    inside = 0
    for text in ax.texts:
        extent = text.get_window_extent(renderer)
        centre = ((extent.x0 + extent.x1) / 2, (extent.y0 + extent.y1) / 2)
        owners = [box for box in boxes if box.contains(*centre)]
        if not owners:
            continue  # frame label, column headers and arrow labels lie outside the boxes
        box = owners[0]
        assert box.x0 < extent.x0 and extent.x1 < box.x1, text.get_text()
        assert box.y0 < extent.y0 and extent.y1 < box.y1, text.get_text()
        inside += 1
    assert inside == 2 * len(boxes)  # a title and a detail text in every box


def test_figure_font_does_not_depend_on_the_settings(facts):
    # Another computer may have another default font; the figure always uses its own.
    with plt.rc_context({"font.family": "serif"}):
        fig = wf.plot_workflow(facts)
    assert {text.get_fontname() for text in fig.axes[0].texts} == {wf.FONT}


def test_every_detail_line_is_measured_to_fit_its_box(facts):
    layout = wf.workflow_layout(facts)
    boxes = [*layout.prep, layout.selection, *(b for col in layout.columns.values() for b in col)]
    for box in boxes:
        for line in box.lines:
            assert wf._text_width(line, wf.DETAIL_SIZE) <= box.w - 2 * wf.PAD, line


def test_no_break_space_keeps_a_count_with_its_name():
    lines = wf._wrap([f"one two three four 132{wf.NBSP}features"], 12)
    assert any(f"132{wf.NBSP}features" in line for line in lines)


def test_text_wider_than_its_box_is_refused():
    with pytest.raises(ValueError, match="wider than its box"):
        wf._wrap(["x" * 80], 10)
    with pytest.raises(ValueError, match="wider than its box"):
        wf._check_title("A very long title that cannot fit", 10)


def test_box_height_follows_the_text(facts):
    short = wf.workflow_layout(facts).selection.h
    longer = {**facts, "techniques": facts["techniques"] * 6}
    assert wf.workflow_layout(longer).selection.h > short


def test_analysis_rows_are_aligned(facts):
    columns = wf.workflow_layout(facts).columns.values()
    rows = list(zip(*columns, strict=True))
    for row in rows:
        assert len({(box.y, box.h) for box in row}) == 1


def test_only_the_additional_analysis_is_outside_the_flow(facts):
    kinds = [box.kind for column in wf.workflow_layout(facts).columns.values() for box in column]
    assert kinds.count("extra") == 1
    assert kinds.count("verdict") == 2


def test_workflow_figure_writes_svg_and_png(cfg, tmp_path):
    paths = wf.workflow_figure(cfg, tmp_path)
    assert [path.name for path in paths] == ["workflow.svg", "workflow.png"]
    assert all(path.stat().st_size > 0 for path in paths)
