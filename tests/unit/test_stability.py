"""Unit tests for src/extension1/stability.py on hand-made selection logs (TU-09, TU-10, TU-13)."""

from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from sklearn.preprocessing import StandardScaler

from scripts import run_e1
from src.common.io import load_config
from src.common.preprocess import load_feature_types
from src.extension1 import stability
from src.extension1.stability import (
    core_set,
    core_set_sizes,
    expected_random_jaccard,
    jaccard,
    load_e1_settings,
    result_paths,
    shuffled_labels,
    shuffled_selection,
    simulate_random_jaccard,
    stability_tables,
)
from src.rq1.consensus import consensus_sets, read_selection_log
from src.rq1.selection import LOG_COLUMNS

REPO_ROOT = Path(__file__).resolve().parents[2]
RQ1 = {
    "techniques": ["mi", "l1", "rf"],
    "k_values": [2],
    "consensus": {"min_folds": 3, "fill": "mean_rank"},
}
# Five folds per technique; every letter is a feature, in rank order.
LISTS = {
    "mi": ["AB", "AB", "AB", "AB", "AB"],
    "l1": ["AB", "AB", "AB", "CD", "CD"],
    "rf": ["AC", "AC", "AC", "AC", "AC"],
}


def make_log(lists: dict[str, list[str]], names: dict[str, str] | None = None) -> pd.DataFrame:
    """Selection log from the lists above; ``names`` replaces letters by real feature names."""
    names = names or {}
    rows = [
        ("EXP-T-SEL", fold, technique, len(letters), rank, names.get(letter, letter), 1.0)
        for technique, folds in lists.items()
        for fold, letters in enumerate(folds)
        for rank, letter in enumerate(letters, start=1)
    ]
    return pd.DataFrame(rows, columns=LOG_COLUMNS)


# Two "shuffles": the first agrees everywhere, the second nowhere between the techniques.
SHUFFLED = [
    {"mi": ["AB"] * 5, "l1": ["AB"] * 5, "rf": ["AB"] * 5},
    {"mi": ["AB"] * 5, "l1": ["CD"] * 5, "rf": ["EF"] * 5},
]


def make_shuffled() -> pd.DataFrame:
    """Shuffled-label logs in the form of ``shuffled_selection``."""
    logs = [make_log(lists).assign(repeat=repeat) for repeat, lists in enumerate(SHUFFLED)]
    return pd.concat(logs, ignore_index=True).drop(columns="exp_id")


@pytest.fixture(scope="module")
def tables() -> dict[str, pd.DataFrame]:
    e1 = {"random_repeats": 200}
    return stability_tables(make_log(LISTS), make_shuffled(), RQ1, e1, 778, 5, 42)


def test_jaccard_by_hand():
    assert jaccard("ab", "bc") == pytest.approx(1 / 3)
    assert jaccard("ab", "ba") == 1.0
    assert jaccard("ab", "cd") == 0.0


def test_jaccard_of_two_empty_sets_rejected():
    with pytest.raises(ValueError, match="undefined"):
        jaccard([], [])


def test_within_and_across_means_by_hand(tables):
    """l1: 3 AB-AB pairs and 1 CD-CD pair are 1, the other 6 of the 10 pairs are 0."""
    summary = tables["summary"].set_index(["technique_a", "technique_b"])
    assert summary["mean"].to_dict() == pytest.approx(
        {
            ("mi", "mi"): 1.0,
            ("l1", "l1"): 0.4,
            ("rf", "rf"): 1.0,
            ("mi", "l1"): 0.6,
            ("mi", "rf"): 1 / 3,
            ("l1", "rf"): 1 / 3,
        }
    )
    assert summary["n_pairs"].tolist() == [10, 10, 10, 5, 5, 5]


def test_techniques_are_compared_in_the_same_fold(tables):
    across = tables["pairs"].query("comparison == 'across_techniques'")
    assert (across["fold_a"] == across["fold_b"]).all()


def test_core_set_by_hand(tables):
    """The consensus sets are AB, AB and AC, so only A is chosen by all three."""
    core = tables["core"]
    assert core["feature"].tolist() == ["A"]
    row = core.iloc[0]
    assert (row["folds_mi"], row["folds_l1"], row["folds_rf"]) == (5, 3, 5)
    assert row["mean_position"] == 1.0
    assert row["agreed_in_all"]


def test_feature_added_only_by_fill_is_marked():
    """In l1 no feature reaches 3 folds; A is in the l1 set only because places were left."""
    lists = {**LISTS, "l1": ["AB", "AC", "DE", "DF", "GH"]}
    core = core_set(consensus_sets(make_log(lists), RQ1, 5))
    assert core["feature"].tolist() == ["A"]
    assert core["folds_l1"].tolist() == [2]
    assert not core["agreed_in_all"].any()


def test_empty_core_set_is_reported_as_zero():
    lists = {"mi": ["AB"] * 5, "l1": ["CD"] * 5, "rf": ["EF"] * 5}
    sets = consensus_sets(make_log(lists), RQ1, 5)
    sizes = core_set_sizes(core_set(sets), sets, 100)
    assert sizes["core_size"].tolist() == [0]
    assert sizes["random_expected"].tolist() == pytest.approx([100 * 0.02**3])


def test_shuffled_reference_by_hand(tables):
    """Within: 1 in both shuffles. Across: 1 and 0. Core set: 2 features and none."""
    summary = tables["summary"].set_index("comparison")
    assert set(summary.loc["within_technique", "shuffled_mean"]) == {1.0}
    assert set(summary.loc["across_techniques", "shuffled_mean"]) == {0.5}
    assert set(summary.loc["across_techniques", "shuffled_max"]) == {1.0}
    sizes = tables["core_sizes"].iloc[0]
    assert (sizes["core_size"], sizes["shuffled_mean"], sizes["shuffled_max"]) == (1, 1.0, 2)


def test_labels_are_shuffled_inside_folds():
    folds = pd.Series(np.repeat([0, 1], 50))
    y = pd.Series(np.r_[np.ones(10), np.zeros(40), np.ones(30), np.zeros(20)].astype(int))
    fake = shuffled_labels(y, folds, 42, 0)
    assert fake.groupby(folds).sum().tolist() == [10, 30]
    assert not fake.equals(y)
    assert fake.equals(shuffled_labels(y, folds, 42, 0))
    assert not fake.equals(shuffled_labels(y, folds, 42, 1))


def test_shuffling_removes_the_link_to_the_target(monkeypatch):
    """x0 equals the target, so the real selection always finds it; after shuffling it does not."""
    rng = np.random.default_rng(0)
    y = pd.Series(np.tile([0, 1], 100))
    X = pd.DataFrame(rng.normal(size=(200, 30)), columns=[f"x{i}" for i in range(30)])
    X["x0"] = y + rng.normal(scale=0.01, size=200)
    folds = pd.Series(np.repeat(range(5), 40))
    rq1 = {"techniques": ["mi"], "k_values": [1]}
    original = stability.run_selection

    def with_scaler(*args):
        scaler = lambda columns, cfg: StandardScaler().set_output(transform="pandas")
        return original(*args, make_preprocessor=scaler)

    assert set(with_scaler(X, y, folds, {"seed": 42}, "real", rq1)["feature"]) == {"x0"}
    monkeypatch.setattr(stability, "run_selection", with_scaler)
    log = shuffled_selection(X, y, folds, {"seed": 42}, rq1, repeats=3)
    assert log.groupby("repeat").size().tolist() == [5, 5, 5]
    assert (log["feature"] == "x0").mean() < 0.5


def test_exact_random_reference_by_hand():
    """2 of 4 features: 0, 1, 2 shared with probability 1/6, 4/6, 1/6 -> 4/6 * 1/3 + 1/6."""
    assert expected_random_jaccard(4, 2) == pytest.approx(7 / 18)


@pytest.mark.parametrize("k", [10, 100])
def test_simulation_agrees_with_exact_reference(k):
    values = simulate_random_jaccard(778, k, 1000, 42)
    error = values.std(ddof=1) / np.sqrt(len(values))
    assert abs(values.mean() - expected_random_jaccard(778, k)) < 3 * error


def test_simulation_is_deterministic():
    first, second = (simulate_random_jaccard(778, 10, 50, 42) for _ in range(2))
    np.testing.assert_array_equal(first, second)


def test_incomplete_log_rejected():
    log = make_log(LISTS)
    with pytest.raises(ValueError, match="expected 5 folds, found 4"):
        stability_tables(
            log[log["fold"] != 4], make_shuffled(), RQ1, {"random_repeats": 10}, 778, 5, 42
        )


def test_settings_file():
    cfg = load_config(str(REPO_ROOT / "configs" / "shared" / "base.yaml"))
    cfg["paths"]["extension1_config"] = str(REPO_ROOT / cfg["paths"]["extension1_config"])
    assert load_e1_settings(cfg) == {"random_repeats": 1000, "shuffled_repeats": 5}


@pytest.mark.parametrize("value", ["null", "0", "2.5"])
def test_bad_repeats_rejected(tmp_path, value):
    path = tmp_path / "e1.yaml"
    path.write_text(f"random_repeats: 10\nshuffled_repeats: {value}\n", encoding="utf-8")
    with pytest.raises(ValueError, match="shuffled_repeats"):
        load_e1_settings({"paths": {"extension1_config": str(path)}})


@pytest.fixture
def official(tmp_path, monkeypatch) -> tuple[dict, list[str]]:
    """Point the official run at a temporary folder, small k and a fake registry."""
    cfg = load_config(str(REPO_ROOT / "configs" / "shared" / "base.yaml"))
    cfg["paths"] = {key: str(REPO_ROOT / value) for key, value in cfg["paths"].items()}
    cfg["paths"]["results_raw"] = str(tmp_path)
    cfg["paths"]["results_tables"] = str(tmp_path / "tables")
    calls: list[str] = []
    monkeypatch.setattr(stability, "load_config", lambda path: cfg)
    monkeypatch.setattr(stability, "load_rq1_settings", lambda cfg: RQ1)
    settings = {"random_repeats": 20, "shuffled_repeats": 2}
    monkeypatch.setattr(stability, "load_e1_settings", lambda cfg: settings)
    # The real selection on 778 features takes half a minute per shuffle.
    monkeypatch.setattr(stability, "shuffled_selection", lambda *args: make_shuffled())
    monkeypatch.setattr(stability, "start_run", lambda *args, **kw: calls.append(args[1]))
    monkeypatch.setattr(stability, "finish_run", lambda *args, status: calls.append(status))
    return cfg, calls


def write_log(cfg: dict, log: pd.DataFrame) -> None:
    log.to_csv(Path(cfg["paths"]["results_raw"]) / "selection_log.csv", index=False)


def test_official_run_writes_every_file(official):
    cfg, calls = official
    real = load_feature_types(cfg).index
    write_log(cfg, make_log(LISTS, dict(zip("ABCD", real, strict=False))))
    run_e1.main(["--exp", "EXP-E1-01"])
    assert calls == ["selection stability, read from EXP-T-SEL", "done"]
    for path in result_paths(cfg, "EXP-E1-01").values():
        assert set(pd.read_csv(path)["exp_id"]) == {"EXP-E1-01"}
    core = pd.read_csv(result_paths(cfg, "EXP-E1-01")["core"])
    assert core["feature"].tolist() == [real[0]]
    assert core["description"].notna().all()
    assert (Path(cfg["paths"]["results_tables"]) / "consensus_sets.csv").exists()


def test_failed_run_is_recorded(official):
    """The fourth fold of l1 is missing, which is found only after the run has started."""
    cfg, calls = official
    names = dict(zip("ABCD", load_feature_types(cfg).index, strict=False))
    write_log(cfg, make_log({**LISTS, "l1": LISTS["l1"][:4]}, names))
    with pytest.raises(ValueError, match="expected 5 folds"):
        stability.run_stability("EXP-E1-01")
    assert calls[-1] == "failed"


def test_excluded_feature_in_the_log_rejected(official):
    cfg, calls = official
    write_log(cfg, make_log(LISTS, {"A": "ASDDrType_23"}))
    with pytest.raises(ValueError, match="outside the valid set"):
        stability.run_stability("EXP-E1-01")
    assert calls == []


def test_missing_log_rejected(official):
    with pytest.raises(FileNotFoundError, match="feature selection experiment first"):
        read_selection_log(official[0])


def test_log_of_two_experiments_rejected(official):
    log = make_log(LISTS)
    write_log(official[0], pd.concat([log, log.assign(exp_id="EXP-T-SEL-2")]))
    with pytest.raises(ValueError, match="expected one exp_id"):
        read_selection_log(official[0])
