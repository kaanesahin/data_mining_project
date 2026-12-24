# Independent metric verification — EXP-RQ1-CLS-01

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
RQ1 audit covers only GradientBoosting (the model with stored OOF).
This audit checks recorded predictions and metrics; it does not establish that
training was leakage-free or that every planned RQ1 variant was delivered.

## Input fingerprints

OOF: `results\raw\EXP-RQ1-CLS-01_oof.csv`
SHA256: `0b7c83dbe761449f4e21ed3c3d405daf9150d200c6d195b9d23d94104113062b`
Fold metrics: `results\raw\EXP-RQ1-CLS-01_fold_metrics.csv`
SHA256: `169bf64b6c52fed7a1c0e0ac1b152c51582dd272abe8e5f628c25a0379c97f8e`

Detailed comparison: `docs\validation\EXP-RQ1-CLS-01_metric_check.csv`
