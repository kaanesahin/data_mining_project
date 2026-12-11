"""Sınıflandırma metriklerini hesaplar.

CA, F1, Precision, Recall, ROC AUC ve GPS-UPM (ADR-005); sıfıra bölmede
0 döner ve uyarı verir (TU-05).

GPS-UPM = 4 / (1/Precision + 1/Recall + 1/Specificity + 1/NPV)
    Specificity = TN / (TN + FP),  NPV = TN / (TN + FN)

Sahip: K2 (Osman) | Issue: #10 | Tarih: 11 Aralık 2026
"""

import warnings

import numpy as np
from sklearn.metrics import confusion_matrix, roc_auc_score

# Order of the keys returned by compute_all; tables in the report use the same order.
METRIC_NAMES = ["CA", "Precision", "Recall", "F1", "Specificity", "NPV", "GPS", "AUC"]


def safe_div(numerator: float, denominator: float, name: str = "metric") -> float:
    """Divide two numbers, returning 0 with a warning when the denominator is 0.

    Parameters
    ----------
    numerator, denominator : float
        Values to divide.
    name : str, default "metric"
        Metric name shown in the warning message.

    Returns
    -------
    float
        ``numerator / denominator``, or 0.0 if ``denominator`` is 0.
    """
    if denominator == 0:
        warnings.warn(f"{name}: division by zero, returned 0", RuntimeWarning, stacklevel=2)
        return 0.0
    return numerator / denominator


def confusion_counts(y_true, y_pred) -> tuple[int, int, int, int]:
    """Count true/false positives and negatives; the positive class is 1.

    Parameters
    ----------
    y_true, y_pred : array-like of 0/1
        True labels and predicted labels.

    Returns
    -------
    tuple of int
        ``(TP, FP, TN, FN)``.
    """
    tn, fp, fn, tp = confusion_matrix(y_true, y_pred, labels=[0, 1]).ravel()
    return int(tp), int(fp), int(tn), int(fn)


def metrics_from_counts(tp: int, fp: int, tn: int, fn: int) -> dict[str, float]:
    """Compute the threshold metrics from confusion-matrix counts.

    Parameters
    ----------
    tp, fp, tn, fn : int
        Confusion-matrix counts.

    Returns
    -------
    dict
        ``CA``, ``Precision``, ``Recall``, ``F1``, ``Specificity``, ``NPV`` and ``GPS``.
        A ratio with a zero denominator is 0 (with a warning); GPS is 0 if any of its four
        parts is 0.
    """
    precision = safe_div(tp, tp + fp, "precision")
    recall = safe_div(tp, tp + fn, "recall")
    specificity = safe_div(tn, tn + fp, "specificity")
    npv = safe_div(tn, tn + fn, "npv")
    f1 = safe_div(2 * precision * recall, precision + recall, "f1")
    ca = safe_div(tp + tn, tp + fp + tn + fn, "ca")

    parts = [precision, recall, specificity, npv]
    if any(part == 0 for part in parts):
        warnings.warn("gps: a component is 0, returned 0", RuntimeWarning, stacklevel=2)
        gps = 0.0
    else:
        gps = 4.0 / sum(1.0 / part for part in parts)

    return {
        "CA": ca,
        "Precision": precision,
        "Recall": recall,
        "F1": f1,
        "Specificity": specificity,
        "NPV": npv,
        "GPS": gps,
    }


def compute_all(y_true, y_prob, threshold: float = 0.5) -> dict[str, float]:
    """Compute every classification metric in one call.

    Parameters
    ----------
    y_true : array-like of 0/1
        True labels.
    y_prob : array-like of float
        Predicted probability of the positive class (1).
    threshold : float, default 0.5
        Probabilities greater than or equal to this value are predicted as 1.

    Returns
    -------
    dict
        The keys in ``METRIC_NAMES`` plus the counts ``TP``, ``FP``, ``TN`` and ``FN``.
        ``AUC`` is NaN (with a warning) when ``y_true`` contains a single class.
    """
    y_true = np.asarray(y_true).astype(int)
    y_prob = np.asarray(y_prob, dtype=float)
    y_pred = (y_prob >= threshold).astype(int)

    tp, fp, tn, fn = confusion_counts(y_true, y_pred)
    out = metrics_from_counts(tp, fp, tn, fn)

    if len(np.unique(y_true)) < 2:
        warnings.warn("auc: only one class in y_true, returned NaN", RuntimeWarning, stacklevel=2)
        out["AUC"] = float("nan")
    else:
        out["AUC"] = float(roc_auc_score(y_true, y_prob))

    out.update({"TP": tp, "FP": fp, "TN": tn, "FN": fn})
    return out
