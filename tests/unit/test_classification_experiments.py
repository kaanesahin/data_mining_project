"""Unit tests for src/evaluation/experiments.py on synthetic data; nothing real is run."""

import copy
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from sklearn.dummy import DummyClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler

from scripts.run_baseline import EXPERIMENTS as BASELINE
from scripts.run_rq1 import EXPERIMENTS as RQ1
from src.common.io import load_config
from src.evaluation import experiments
from src.evaluation.experiments import mark_best, sanity_checks, selection_summary
from src.rq1.selection import LOG_COLUMNS, load_rq1_settings

REPO_ROOT = Path(__file__).resolve().parents[2]
N_ROWS = 200

# The Dummy model never predicts 1, so precision, F1 and GPS are 0 by design (metrics.py warns).
# Synthetic data is easy, so the leakage alert (AUC > 0.90) fires on purpose here.
pytestmark = [
    pytest.mark.filterwarnings("ignore::RuntimeWarning"),
    pytest.mark.filterwarnings("ignore::UserWarning"),
]


def scaler(columns, cfg):
    """Stand-in for ``preprocessor_for``, which needs the real feature list."""
    return StandardScaler().set_output(transform="pandas")


@pytest.fixture(scope="module")
def cfg() -> dict:
    config = load_config(str(REPO_ROOT / "configs" / "shared" / "base.yaml"))
    config["paths"] = {key: str(REPO_ROOT / value) for key, value in config["paths"].items()}
    config["paths"]["rq1_config"] = str(REPO_ROOT / "configs" / "rq1" / "rq1.yaml")
    return config


@pytest.fixture(scope="module")
def data():
    """Two signals and eight noise columns; ids start at 1000 like a real id column."""
    rng = np.random.default_rng(0)
    X = pd.DataFrame(rng.normal(size=(N_ROWS, 10)), columns=[f"x{i}" for i in range(10)])
    y = pd.Series((X["x0"] + X["x1"] > 0).astype(int), name="flourishing_all4")
    ids = pd.Series(np.arange(1000, 1000 + N_ROWS), name="child_id")
    folds = pd.Series(np.arange(N_ROWS) % 5, name="fold")
    return X, y, ids, folds


@pytest.fixture
def official(cfg, data, tmp_path, monkeypatch):
    """Point the official runs at synthetic data, a temporary folder and a fake registry."""
    X, y, ids, folds = data
    local = copy.deepcopy(cfg)
    local["paths"]["results_raw"] = str(tmp_path / "raw")
    local["paths"]["results_tables"] = str(tmp_path / "tables")
    local["paths"]["processed_dir"] = str(tmp_path / "processed")
    local["paths"]["results_figures"] = str(tmp_path / "figures")
    settings = copy.deepcopy(load_rq1_settings(cfg))
    settings["k_values"] = [2, 4]
    settings["rf"]["n_estimators"] = 20
    models = {
        "LogisticRegression": LogisticRegression(max_iter=500),
        "Dummy": DummyClassifier(strategy="most_frequent"),
    }
    calls: list[str] = []
    monkeypatch.setattr(experiments, "load_config", lambda path: local)
    monkeypatch.setattr(experiments, "_data", lambda cfg: (ids.to_frame(), X, y, folds))
    monkeypatch.setattr(experiments, "load_rq1_settings", lambda cfg: settings)
    sampling = {
        "balanced": {"method": "undersample"},
        "learning_curve": {
            "sizes": [40, 80],
            "models": ["LogisticRegression"],
            "sufficient_auc_gap": 0.01,
        },
    }
    monkeypatch.setattr(experiments, "load_sampling_settings", lambda cfg: sampling)
    monkeypatch.setattr(experiments, "build_models", lambda cfg: models)
    monkeypatch.setattr("src.rq1.selection.preprocessor_for", scaler)
    monkeypatch.setattr("src.evaluation.cv_runner.preprocessor_for", scaler)
    monkeypatch.setattr(experiments, "start_run", lambda *args, **kw: calls.append("started"))
    monkeypatch.setattr(experiments, "finish_run", lambda *args, status: calls.append(status))
    return local, calls


def test_experiments_are_registered():
    assert {"EXP-BASE-CLS-01", "EXP-BASE-CLS-02", "EXP-BASE-CLS-03"} <= set(BASELINE)
    assert set(RQ1) >= {"EXP-RQ1-SEL-01", "EXP-RQ1-CLS-01"}


def test_selection_run_writes_log_and_consensus(official):
    local, calls = official
    tables = RQ1["EXP-RQ1-SEL-01"]("EXP-RQ1-SEL-01")
    assert calls == ["started", "done"]
    log = pd.read_csv(Path(local["paths"]["results_raw"]) / "selection_log.csv")
    assert list(log.columns) == LOG_COLUMNS
    assert len(log) == 5 * 3 * (2 + 4)
    sets = pd.read_csv(Path(local["paths"]["results_tables"]) / "consensus_sets.csv")
    assert len(sets) == 3 * (2 + 4)
    summary = tables["summary"]
    assert summary["n_rows"].tolist() == [10, 20] * 3
    assert {"x0", "x1"} == set(sets[(sets["k"] == 2)]["feature"])


def test_full_set_run_marks_one_best_model(official):
    local, calls = official
    tables = BASELINE["EXP-BASE-CLS-01"]("EXP-BASE-CLS-01")
    assert calls == ["started", "done"]
    summary = pd.read_csv(Path(local["paths"]["results_tables"]) / "cls_full.csv")
    assert summary["best"].sum() == 1
    assert summary.loc[summary["best"], "model"].item() == "LogisticRegression"
    assert set(summary["exp_id"]) == {"EXP-BASE-CLS-01"}
    raw = Path(local["paths"]["results_raw"])
    assert (raw / "EXP-BASE-CLS-01_fold_metrics.csv").exists()
    assert len(pd.read_csv(raw / "EXP-BASE-CLS-01_oof.csv")) == 2 * N_ROWS
    assert len(tables["metrics"]) == 2 * 5


def test_rq1_run_gives_verdict_and_answer(official):
    local, calls = official
    RQ1["EXP-RQ1-SEL-01"]("EXP-RQ1-SEL-01")
    BASELINE["EXP-BASE-CLS-01"]("EXP-BASE-CLS-01")
    RQ1["EXP-RQ1-CLS-01"]("EXP-RQ1-CLS-01")
    assert calls == ["started", "done"] * 3
    folder = Path(local["paths"]["results_tables"])
    verdict = pd.read_csv(folder / "rq1_verdict.csv")
    assert len(verdict) == 3 * 2
    assert set(verdict["model"]) == {"LogisticRegression"}
    # k = 2 holds both signals, so the subset is as good as the full set (easy synthetic data).
    assert verdict.loc[verdict["k"] == 2, "comparable"].all()
    answer = pd.read_csv(folder / "rq1_answer.csv")
    assert answer["smallest_comparable_k"].astype(str).tolist() == ["2", "2", "2"]
    assert answer["h1_supported"].all()
    assert len(pd.read_csv(folder / "cls_rq1.csv")) == 3 * 2 * 2
    # The tracked OOF file keeps only the best full-set model; all models go to processed_dir.
    kept = pd.read_csv(Path(local["paths"]["results_raw"]) / "EXP-RQ1-CLS-01_oof.csv")
    assert set(kept["model"]) == {"LogisticRegression"}
    assert len(kept) == 3 * 2 * N_ROWS
    every = pd.read_csv(Path(local["paths"]["processed_dir"]) / "EXP-RQ1-CLS-01_oof_all.csv")
    assert set(every["model"]) == {"LogisticRegression", "Dummy"}
    assert len(every) == 3 * 2 * 2 * N_ROWS


def test_failed_run_is_recorded(official, monkeypatch):
    def broken(*args, **kwargs):
        raise RuntimeError("stop")

    monkeypatch.setattr(experiments, "run_cv", broken)
    with pytest.raises(RuntimeError, match="stop"):
        BASELINE["EXP-BASE-CLS-01"]("EXP-BASE-CLS-01")
    assert official[1] == ["started", "failed"]


def test_sanity_checks():
    ok = pd.DataFrame({"model": ["LR", "Dummy"], "CA_mean": [0.6, 0.577], "AUC_mean": [0.85, 0.5]})
    assert sanity_checks(ok) == []  # 0.85 is below the data version 2 alert of 0.90
    bad = ok.assign(AUC_mean=[0.95, 0.5], CA_mean=[0.6, 0.538])
    messages = sanity_checks(bad)
    assert len(messages) == 2 and "STOP" in messages[1]


def test_mark_best_never_dummy():
    summary = pd.DataFrame(
        {"model": ["A", "B", "Dummy"], "AUC_mean": [0.6, 0.7, 0.9], "F1_mean": [0.5, 0.5, 0.9]}
    )
    assert mark_best(summary)["best"].tolist() == [False, True, False]


def test_selection_summary_counts():
    log = pd.DataFrame(
        {"technique": "mi", "k": 2, "fold": [0, 0, 1, 1], "feature": ["a", "b", "a", "c"]}
    )
    sets = pd.DataFrame({"technique": "mi", "k": 2, "source": ["min_folds", "mean_rank"]})
    row = selection_summary(log, sets).iloc[0]
    assert (row["n_rows"], row["n_distinct_features"], row["n_consensus_min_folds"]) == (4, 3, 1)


def test_balanced_run_writes_tables_and_differences(official):
    local, calls = official
    BASELINE["EXP-BASE-CLS-01"]("EXP-BASE-CLS-01")
    tables = BASELINE["EXP-BASE-CLS-02"]("EXP-BASE-CLS-02")
    assert calls == ["started", "done", "started", "done"]
    folder = Path(local["paths"]["results_tables"])
    balanced = pd.read_csv(folder / "cls_balanced.csv")
    assert balanced["model"].tolist() == ["LogisticRegression", "Dummy"]
    # Undersampled training folds hold the minority class twice; the test folds stay complete.
    metrics = tables["metrics"]
    assert (metrics["n_train"] < 160).all() and (metrics["n_test"] == 40).all()
    assert (metrics["n_train"] % 2 == 0).all()
    diff = pd.read_csv(folder / "cls_balanced_vs_full.csv")
    full = pd.read_csv(folder / "cls_full.csv").set_index("model")
    for metric in experiments.SAMPLING_METRICS:
        expected = balanced.set_index("model")[f"{metric}_mean"] - full[f"{metric}_mean"]
        np.testing.assert_allclose(
            diff.set_index("model")[f"{metric}_diff"], expected.loc[diff["model"]]
        )
    raw = Path(local["paths"]["results_raw"])
    assert len(pd.read_csv(raw / "EXP-BASE-CLS-02_oof.csv")) == 2 * N_ROWS


def test_learning_curve_run_writes_table_and_figure(official):
    local, calls = official
    BASELINE["EXP-BASE-CLS-03"]("EXP-BASE-CLS-03")
    assert calls == ["started", "done"]
    table = pd.read_csv(Path(local["paths"]["results_tables"]) / "cls_learning_curve.csv")
    assert table["sample"].astype(str).tolist() == ["40", "80", "full"]
    assert table["n_train_mean"].tolist() == [40, 80, 160]
    assert table.loc[table["sample"].astype(str) == "full", "auc_gap_to_full"].item() == 0
    assert table["smallest_sufficient"].sum() == 1
    smallest = table[table["sufficient"]]["n_train_mean"].min()
    assert table.loc[table["smallest_sufficient"], "n_train_mean"].item() == smallest
    figures = Path(local["paths"]["results_figures"])
    assert (figures / "cls_learning_curve.png").exists()
    assert (Path(local["paths"]["processed_dir"]) / "EXP-BASE-CLS-03_oof.csv").exists()


def test_learning_curve_table_reading_rule():
    rows = []
    for sample, n, auc in [
        ("10", 10, 0.70),
        ("20", 20, 0.791),
        ("40", 40, 0.795),
        ("full", 80, 0.80),
    ]:
        rows.append({"model": "M", "sample": sample, "fold": 0, "n_train": n, "AUC": auc})
    metrics = pd.DataFrame(rows)
    for name in experiments.METRIC_NAMES:
        if name not in metrics:
            metrics[name] = 0.5
    table = experiments.learning_curve_table(metrics, gap=0.01)
    assert table["sufficient"].tolist() == [False, True, True, True]
    assert table.loc[table["smallest_sufficient"], "sample"].item() == "20"


def test_auc_alerts_ignore_dummy_accuracy():
    summary = pd.DataFrame(
        {"model": ["LR", "Dummy"], "CA_mean": [0.7, 0.42], "AUC_mean": [0.95, 0.5]}
    )
    messages = experiments.auc_alerts(summary)
    assert len(messages) == 1 and "LR" in messages[0]
