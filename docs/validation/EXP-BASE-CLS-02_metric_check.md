# Independent metric verification — EXP-BASE-CLS-02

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
Balanced training size is twice the minority count in each training fold.
This audit checks recorded predictions and metrics; it does not establish that
training was leakage-free or that every planned RQ1 variant was delivered.

## Input fingerprints

OOF: `results\raw\EXP-BASE-CLS-02_oof.csv`
SHA256: `26ff5d96142f04bb0f9f318e0f55971351db4e3fa4a5963f5bd66353b8e12146`
Fold metrics: `results\raw\EXP-BASE-CLS-02_fold_metrics.csv`
SHA256: `f74cadd2ea0556480ee70ee3f12a9e683fdebfe127fd067a5e3be0fc4da1aa87`

Detailed comparison: `docs\validation\EXP-BASE-CLS-02_metric_check.csv`
