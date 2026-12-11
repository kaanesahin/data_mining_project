"""Unit tests for src/evaluation/metrics.py (TU-05); synthetic numbers only."""

import math

import numpy as np
import pytest

from src.evaluation.metrics import METRIC_NAMES, compute_all, metrics_from_counts, safe_div

# Reference case from the task list: TP 40, FP 10, TN 35, FN 15.
TP, FP, TN, FN = 40, 10, 35, 15


def _labels_and_probs():
    """Labels and probabilities that give exactly the reference counts at threshold 0.5."""
    y_true = np.array([1] * (TP + FN) + [0] * (FP + TN))
    y_prob = np.array([0.9] * TP + [0.1] * FN + [0.8] * FP + [0.2] * TN)
    return y_true, y_prob


def test_gps_upm_reference_value():
    m = metrics_from_counts(TP, FP, TN, FN)
    assert m["GPS"] == pytest.approx(0.7492, abs=1e-4)


def test_basic_ratios_reference_values():
    m = metrics_from_counts(TP, FP, TN, FN)
    assert m["CA"] == pytest.approx(0.75)
    assert m["Precision"] == pytest.approx(0.8)
    assert m["Recall"] == pytest.approx(40 / 55)
    assert m["Specificity"] == pytest.approx(35 / 45)
    assert m["NPV"] == pytest.approx(0.7)
    assert m["F1"] == pytest.approx(2 * 0.8 * (40 / 55) / (0.8 + 40 / 55))


def test_safe_div_zero_denominator_warns_and_returns_zero():
    with pytest.warns(RuntimeWarning):
        assert safe_div(5, 0, "x") == 0.0


def test_no_positive_predictions_gives_zero_precision_and_gps():
    with pytest.warns(RuntimeWarning):
        m = metrics_from_counts(tp=0, fp=0, tn=10, fn=5)
    assert m["Precision"] == 0.0
    assert m["GPS"] == 0.0


def test_compute_all_counts_and_keys():
    y_true, y_prob = _labels_and_probs()
    m = compute_all(y_true, y_prob)
    assert (m["TP"], m["FP"], m["TN"], m["FN"]) == (TP, FP, TN, FN)
    assert m["GPS"] == pytest.approx(0.7492, abs=1e-4)
    assert set(METRIC_NAMES) <= set(m)
    assert 0.0 <= m["AUC"] <= 1.0


def test_compute_all_threshold_changes_predictions():
    y_true, y_prob = _labels_and_probs()
    # At 0.85 only the 0.9 probabilities are positive: the 10 false positives (0.8) disappear.
    m = compute_all(y_true, y_prob, threshold=0.85)
    assert (m["TP"], m["FP"]) == (TP, 0)


def test_auc_single_class_is_nan_with_warning():
    with pytest.warns(RuntimeWarning):
        m = compute_all([1, 1, 1], [0.2, 0.7, 0.9])
    assert math.isnan(m["AUC"])
