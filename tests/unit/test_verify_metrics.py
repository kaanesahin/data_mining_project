"""Bağımsız metrik denetçisi için elle hesaplanmış ve bozulmuş örnekler."""

import numpy as np
import pandas as pd
import pytest
import yaml

from scripts.verify_metrics import (
    compare_metrics,
    independent_metrics,
    validate_inputs,
    verify_experiment,
)


@pytest.fixture
def audit_data(tmp_path):
    """İki model ve iki fold için elle hesaplanmış küçük bir sonuç paketi."""
    raw = pd.DataFrame({"child_id": [10, 20, 30, 40], "target": [0, 1, 0, 1]})
    folds = pd.DataFrame({"child_id": [10, 20, 30, 40], "fold": [0, 0, 1, 1]})
    oof = pd.DataFrame(
        {
            "exp_id": ["EXP-T"] * 8,
            "model": ["A"] * 4 + ["B"] * 4,
            "fold": [0, 0, 1, 1] * 2,
            "id": [10, 20, 30, 40] * 2,
            "y_true": [0, 1, 0, 1] * 2,
            "y_prob": [0.1, 0.9, 0.5, 0.5, 0.7, 0.3, 0.7, 0.3],
        }
    )
    values = [
        ["A", 0, 1, 1, 1, 1, 1, 1, 1, 1, 1, 0, 1, 0],
        ["A", 1, 0.5, 0.5, 1, 2 / 3, 0, 0.5, 0, 0, 1, 1, 0, 0],
        ["B", 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1, 0, 1],
        ["B", 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1, 0, 1],
    ]
    reported = pd.DataFrame(
        values,
        columns=[
            "model",
            "fold",
            "CA",
            "Precision",
            "Recall",
            "F1",
            "GPS",
            "AUC",
            "Specificity",
            "NPV",
            "TP",
            "FP",
            "TN",
            "FN",
        ],
    )
    reported.insert(0, "exp_id", "EXP-T")
    rates = ["CA", "Precision", "Recall", "F1", "GPS", "AUC", "Specificity", "NPV"]
    reported[rates] = reported[rates].astype(float)
    reported["n_test"] = 2
    reported["n_train"] = 2
    raw.to_csv(tmp_path / "raw.csv", index=False)
    folds.to_csv(tmp_path / "folds.csv", index=False)
    settings = {"models": [{"name": "A"}], "reference": {"name": "B"}}
    (tmp_path / "models.yaml").write_text(yaml.safe_dump(settings), encoding="utf-8")
    cfg = {
        "target": "target",
        "id_column": "child_id",
        "n_folds": 2,
        "raw_shape": {"rows": 4, "cols": 2},
        "paths": {
            "raw_csv": str(tmp_path / "raw.csv"),
            "folds": str(tmp_path / "folds.csv"),
            "models_config": str(tmp_path / "models.yaml"),
            "results_raw": str(tmp_path),
        },
    }
    return oof, reported, raw, folds, cfg


def test_hand_calculated_reference():
    labels = [1] * 55 + [0] * 45
    probabilities = [0.9] * 40 + [0.1] * 15 + [0.8] * 10 + [0.2] * 35
    result = independent_metrics(labels, probabilities)
    expected = {
        "CA": 3 / 4,
        "Precision": 4 / 5,
        "Recall": 8 / 11,
        "F1": 16 / 21,
        "Specificity": 7 / 9,
        "NPV": 7 / 10,
        "GPS": 224 / 299,
    }
    for metric, value in expected.items():
        assert result[metric] == pytest.approx(value)
    assert [result[m] for m in ("TP", "FP", "TN", "FN")] == [40, 10, 35, 15]


def test_threshold_includes_half_and_zero_denominators():
    result = independent_metrics([0, 1], [0.5, 0.5])
    assert result["TP"] == result["FP"] == 1
    assert result["AUC"] == 0.5
    assert result["GPS"] == result["NPV"] == 0
    dummy = independent_metrics([0, 1], [0.2, 0.2])
    assert dummy["Precision"] == dummy["F1"] == dummy["GPS"] == 0


def test_rank_auc_matches_explicit_pairs_with_ties():
    rng = np.random.default_rng(42)
    for _ in range(40):
        labels = np.array([0] * 9 + [1] * 7)
        probabilities = rng.integers(0, 5, len(labels)) / 4
        positive = probabilities[labels == 1]
        negative = probabilities[labels == 0]
        expected = sum(float(p > n) + 0.5 * (p == n) for p in positive for n in negative) / 63
        assert independent_metrics(labels, probabilities)["AUC"] == pytest.approx(expected)


def test_single_class_auc_is_undefined():
    assert np.isnan(independent_metrics([1, 1], [0.2, 0.8])["AUC"])


@pytest.mark.parametrize(
    "labels,probabilities",
    [
        ([], []),
        ([0, 1], [0.2]),
        ([0, 2], [0.2, 0.8]),
        ([0, 1], [-0.1, 0.8]),
        ([0, 1], [0.2, np.nan]),
        ([0, 1], [0.2, np.inf]),
    ],
)
def test_invalid_prediction_vectors_rejected(labels, probabilities):
    with pytest.raises(ValueError):
        independent_metrics(labels, probabilities)


def test_valid_groups_and_absolute_tolerance(audit_data):
    oof, reported, raw, folds, cfg = audit_data
    keys = validate_inputs(oof, reported, raw, folds, cfg, ["A", "B"])
    assert compare_metrics(oof, reported, keys, len(raw))["passed"].all()
    reported.loc[0, "CA"] += 5e-7
    assert compare_metrics(oof, reported, keys, len(raw))["passed"].all()
    reported.loc[0, "CA"] += 1e-6
    assert not compare_metrics(oof, reported, keys, len(raw))["passed"].all()


@pytest.mark.parametrize("corruption", ["target", "fold", "duplicate", "omission", "model"])
def test_corrupted_oof_is_rejected(audit_data, corruption):
    oof, reported, raw, folds, cfg = audit_data
    if corruption == "target":
        oof.loc[0, "y_true"] = 1
    elif corruption == "fold":
        oof.loc[0, "fold"] = 1
    elif corruption == "duplicate":
        oof = pd.concat([oof, oof.iloc[[0]]], ignore_index=True)
    elif corruption == "omission":
        oof = oof.iloc[1:]
    else:
        oof = oof[oof["model"] == "A"]
        reported = reported[reported["model"] == "A"]
    with pytest.raises(ValueError):
        validate_inputs(oof, reported, raw, folds, cfg, ["A", "B"])


@pytest.mark.parametrize("corruption", ["missing_group", "duplicate_group", "variant_column"])
def test_corrupted_metric_structure_is_rejected(audit_data, corruption):
    oof, reported, raw, folds, cfg = audit_data
    if corruption == "missing_group":
        reported = reported.iloc[1:]
    elif corruption == "duplicate_group":
        reported = pd.concat([reported, reported.iloc[[0]]], ignore_index=True)
    else:
        oof["technique"] = "mi"
    with pytest.raises(ValueError):
        validate_inputs(oof, reported, raw, folds, cfg, ["A", "B"])


def test_rq1_variant_groups_remain_separate(audit_data):
    oof, reported, raw, folds, cfg = audit_data
    oof = pd.concat([oof.assign(technique="mi", k=10), oof.assign(technique="rf", k=25)])
    reported = pd.concat(
        [
            reported.assign(technique="mi", k=10),
            reported.assign(technique="rf", k=25),
        ]
    )
    keys = validate_inputs(oof, reported, raw, folds, cfg, ["A", "B"])
    comparison = compare_metrics(oof, reported, keys, len(raw))
    assert comparison["passed"].all()
    assert len(comparison[keys].drop_duplicates()) == 8


@pytest.mark.parametrize("bad_value", [float("nan"), float("inf"), 0.25])
def test_reported_invalid_or_incorrect_values_fail(audit_data, bad_value):
    oof, reported, raw, folds, cfg = audit_data
    keys = validate_inputs(oof, reported, raw, folds, cfg, ["A", "B"])
    reported.loc[0, "GPS"] = bad_value
    assert not compare_metrics(oof, reported, keys, len(raw))["passed"].all()


def test_end_to_end_reports_and_no_production_metrics(audit_data, tmp_path, monkeypatch):
    import sklearn.metrics

    import src.evaluation.metrics

    def forbidden(*args, **kwargs):
        raise AssertionError("Production or sklearn metrics must not be called.")

    monkeypatch.setattr(src.evaluation.metrics, "compute_all", forbidden)
    monkeypatch.setattr(sklearn.metrics, "roc_auc_score", forbidden)
    monkeypatch.setattr(sklearn.metrics, "confusion_matrix", forbidden)
    oof, reported, _, _, cfg = audit_data
    oof_path, metrics_path = tmp_path / "EXP-T_oof.csv", tmp_path / "EXP-T_fold_metrics.csv"
    oof.to_csv(oof_path, index=False)
    reported.to_csv(metrics_path, index=False)
    before = (oof_path.read_bytes(), metrics_path.read_bytes())
    destination = tmp_path / "audit"
    assert verify_experiment("EXP-T", cfg, output_dir=destination)
    assert "Status: PASS" in (destination / "EXP-T_metric_check.md").read_text()
    assert pd.read_csv(destination / "EXP-T_metric_check.csv")["passed"].all()
    assert before == (oof_path.read_bytes(), metrics_path.read_bytes())
    reported.loc[0, "AUC"] = 0.25
    reported.to_csv(metrics_path, index=False)
    assert not verify_experiment("EXP-T", cfg, output_dir=destination)
    assert "Status: FAIL" in (destination / "EXP-T_metric_check.md").read_text()


def test_missing_result_files_do_not_produce_pass_note(audit_data, tmp_path):
    *_, cfg = audit_data
    destination = tmp_path / "audit"
    with pytest.raises(FileNotFoundError, match="not available yet"):
        verify_experiment("EXP-T", cfg, output_dir=destination)
    assert not destination.exists()


def test_csv_preserves_distinct_adjacent_probabilities(audit_data, tmp_path):
    """CSV okuması yakın olasılıkları eşitleyerek AUC'yi değiştirmemelidir."""
    oof, reported, _, _, cfg = audit_data
    group = (oof["model"] == "A") & (oof["fold"] == 0)
    oof.loc[group, "y_prob"] = [0.3, np.nextafter(0.3, 1.0)]
    row = (reported["model"] == "A") & (reported["fold"] == 0)
    expected = {
        "CA": 0.5,
        "Precision": 0.0,
        "Recall": 0.0,
        "F1": 0.0,
        "GPS": 0.0,
        "AUC": 1.0,
        "Specificity": 1.0,
        "NPV": 0.5,
        "TP": 0,
        "FP": 0,
        "TN": 1,
        "FN": 1,
    }
    for metric, value in expected.items():
        reported.loc[row, metric] = value
    oof.to_csv(tmp_path / "EXP-T_oof.csv", index=False)
    reported.to_csv(tmp_path / "EXP-T_fold_metrics.csv", index=False)
    assert verify_experiment("EXP-T", cfg, output_dir=tmp_path / "audit")


def test_rq1_only_stored_model_is_audited(audit_data, tmp_path):
    oof, reported, _, _, cfg = audit_data
    exp_id = "EXP-RQ1-CLS-01"
    oof = oof.loc[oof["model"] == "A"].assign(
        exp_id=exp_id, model="GradientBoosting", technique="mi", k=10
    )
    reported = reported.assign(
        exp_id=exp_id,
        model=reported["model"].replace("A", "GradientBoosting"),
        technique="mi",
        k=10,
    )
    oof.to_csv(tmp_path / f"{exp_id}_oof.csv", index=False)
    reported.to_csv(tmp_path / f"{exp_id}_fold_metrics.csv", index=False)
    destination = tmp_path / "audit"
    assert verify_experiment(exp_id, cfg, output_dir=destination)
    result = pd.read_csv(destination / f"{exp_id}_metric_check.csv")
    assert set(result["model"]) == {"GradientBoosting"}
    assert len(result) == 28


def test_balanced_training_counts(audit_data, tmp_path):
    *_, cfg = audit_data
    exp_id = "EXP-BASE-CLS-02"
    ids, labels, fold_ids = list(range(10, 18)), [0, 0, 0, 1] * 2, [0] * 4 + [1] * 4
    pd.DataFrame({"child_id": ids, "target": labels}).to_csv(tmp_path / "raw.csv", index=False)
    pd.DataFrame({"child_id": ids, "fold": fold_ids}).to_csv(tmp_path / "folds.csv", index=False)
    cfg["raw_shape"]["rows"] = 8
    oof = pd.concat(
        [
            pd.DataFrame(
                {
                    "exp_id": exp_id,
                    "model": model,
                    "fold": fold_ids,
                    "id": ids,
                    "y_true": labels,
                    "y_prob": labels,
                }
            )
            for model in ["A", "B"]
        ],
        ignore_index=True,
    )
    reported = pd.DataFrame(
        [
            {
                "exp_id": exp_id,
                "model": model,
                "fold": fold,
                "n_train": 2,
                "n_test": 4,
                "TP": 1,
                "FP": 0,
                "TN": 3,
                "FN": 0,
                **dict.fromkeys(
                    ["CA", "Precision", "Recall", "F1", "GPS", "AUC", "Specificity", "NPV"], 1.0
                ),
            }
            for model in ["A", "B"]
            for fold in [0, 1]
        ]
    )
    oof.to_csv(tmp_path / f"{exp_id}_oof.csv", index=False)
    metrics_path = tmp_path / f"{exp_id}_fold_metrics.csv"
    reported.to_csv(metrics_path, index=False)
    assert verify_experiment(exp_id, cfg, output_dir=tmp_path / "audit")
    reported["n_train"] = 4
    reported.to_csv(metrics_path, index=False)
    assert not verify_experiment(exp_id, cfg, output_dir=tmp_path / "audit")
