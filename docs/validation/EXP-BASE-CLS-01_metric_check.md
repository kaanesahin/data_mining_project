# Independent metric verification — EXP-BASE-CLS-01

Status: PASS
Model/fold groups: 60
Values checked: 840; mismatches: 0
Maximum absolute difference: 2.22044604925e-16

## Method

Predictions use y_prob >= 0.5. Rates are compared with absolute tolerance 0.000001
and zero relative tolerance; integer counts must match exactly. Two undefined AUC
values (NaN) match; any other non-finite comparison fails. Zero denominators in
threshold metrics return zero, consistent with the project convention.
Confusion counts are computed directly. AUC uses average ranks for tied scores.
GPS uses the harmonic mean of positive and negative F1 (De Diego et al., 2022,
Equation 17, https://doi.org/10.1007/s10489-021-03041-7).
Neither src/evaluation/metrics.py nor sklearn metric functions are called.
Child IDs, targets, fixed folds, model coverage, and group uniqueness are checked.
This audit checks recorded predictions and metrics; it does not establish that
training was leakage-free or that every planned RQ1 variant was delivered.

## Input fingerprints

OOF: `results\raw\EXP-BASE-CLS-01_oof.csv`
SHA256: `3595a3d82ba4d72f00d06fba0227e0a052f84cca5733e65a53cce36eeba21d1f`
Fold metrics: `results\raw\EXP-BASE-CLS-01_fold_metrics.csv`
SHA256: `45d1340cbfe269a55244717e9ec306280c783ca0bffe229800d8d1b675940d1c`

Detailed comparison: `docs\validation\EXP-BASE-CLS-01_metric_check.csv`
