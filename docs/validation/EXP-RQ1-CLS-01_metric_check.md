# Independent metric verification — EXP-RQ1-CLS-01

Status: PASS
Model/fold groups: 780
Values checked: 10920; mismatches: 0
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

OOF: `results\raw\EXP-RQ1-CLS-01_oof.csv`
SHA256: `a14180f24cc6892012ae8003a4810add3107622cc0a49e455b7916b9e4b467bb`
Fold metrics: `results\raw\EXP-RQ1-CLS-01_fold_metrics.csv`
SHA256: `a6826e6722d4fd6e6ac57f8ad6de70ece2e1557db2fcfa35370f625e118fc47f`

Detailed comparison: `docs\validation\EXP-RQ1-CLS-01_metric_check.csv`
