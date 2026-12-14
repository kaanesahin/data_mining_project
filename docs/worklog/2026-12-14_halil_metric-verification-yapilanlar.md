December 14, 2026 — Independent Metric Verification
Implementation
scripts/verify_metrics.py was prepared to independently audit recorded
classification predictions and per-fold metrics. It does not train models,
start official experiments, or update the experiment registry.

The audit uses the threshold y_prob >= 0.5 and recomputes CA, Precision,
Recall, F1, GPS, and AUC. Specificity, NPV, confusion counts, and train/test
sizes are also checked when present in the reported metrics.

- Confusion counts and rates are computed directly from labels and scores.
- AUC is calculated from positive-class rank sums, with average ranks for ties.
- GPS is calculated as the harmonic mean of positive and negative F1 scores.
  This equivalent expression was checked against Equation 17 of
  De Diego et al. (2022).
- Neither the project's metric functions nor scikit-learn metric functions
  are called by the verification script.
  Reported rates must differ by no more than 0.000001, with no relative
  tolerance. Counts must match exactly. Zero-denominator rates return zero.
  AUC is undefined for a single true class; two NaN AUC values are treated as
  matching. Other non-finite comparisons fail.
  Input and Coverage Checks
  Before comparison, child IDs, true labels, and fold assignments are checked
  against the verified raw data and the frozen fold file. Each model must
  cover every child once per variant. Duplicate records, missing configured
  models, and unmatched model/fold groups are rejected. Optional technique
  and k columns are used as additional grouping keys when present in both
  input files.

This checks the recorded inputs and metrics. It does not prove the absence
of training leakage or establish that every planned RQ1 variant was delivered.
The final RQ1 file layout must be checked when Osman's outputs are available.
Usage
Run from the repository root after the result CSV files are available:
python -m scripts.verify_metrics --exp-id EXP-BASE-CLS-01
python -m scripts.verify_metrics --exp-id EXP-RQ1-CLS-01
Default inputs are <exp_id>\_oof.csv and <exp_id>\_fold_metrics.csv
inside the configured results_raw directory. Custom input paths can be
provided with --oof and --metrics.

The script writes a detailed comparison CSV and an English validation note
to docs/validation/. Both include the experiment ID in their filenames.
The note records the SHA256 fingerprints of the exact result bytes read.

Exit codes are 0 for matching metrics, 1 for metric differences, and 2
for missing or invalid inputs. Missing result files do not produce a PASS note.
The original result files are not modified.
Verification Completed in the Separate Working Copy
Twenty-five tests were added in tests/unit/test_verify_metrics.py.
Coverage includes manually calculated reference metrics, threshold equality,
zero denominators, undefined AUC, tied scores, malformed probabilities,
duplicate IDs, incorrect labels/folds, incomplete groups, absolute tolerance, RQ1 variant
grouping, and end-to-end PASS/FAIL reports. AUC was independently checked
against explicit positive/negative pair comparisons on tied synthetic scores.
Production and scikit-learn metric functions were patched to raise errors
during the end-to-end independence test.

Ruff passed, and all 223 project tests passed in the separate working copy
based on 4ce9ed4. The verification environment used Python 3.12,
pandas 2.2.3, and scikit-learn 1.8.0.
Local Verification and Delivery Status
The script and tests were added to Halil's local project. Ruff passed, and
all 223 tests passed in 84.00 seconds in the local .venv environment.
The reported Git status listed the script and test file as new files.

No official classification results have been certified by this work log.
The real OOF and fold-metric CSV files were absent from the separate working
copy. Verification of the actual experiment outputs remains pending.
This work log was updated for local transfer after the checks. Commit and
push are not confirmed by this document.

## Actual Experiment Verification — December 14, 2026

The earlier pending-status notes describe the preparation stage.
Both actual classification experiments were subsequently verified locally:

- EXP-BASE-CLS-01: 910 values checked, zero mismatches.
- EXP-RQ1-CLS-01: 10,920 values checked, zero mismatches.
- Maximum absolute difference: 2.22044604925e-16.

The OOF reader was updated to use Python float conversion to preserve
closely spaced probabilities. A regression test was added for this case.

Local Ruff checks passed, and all 259 tests passed in 82.03 seconds.
Comparison CSVs and validation notes were generated in docs/validation.
