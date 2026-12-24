# Work Log – December 24, 2026

**Contributor:** Halil (K3)

**Starting revision:** 0773699

## Completed Work

- Corrected two feature names in the Data report.
- Added table captions, a representative data fields table, and leakage screening documentation.
- Added two missing bibliographic sources and prepared the References section containing 12 entries.
- Updated the experiment design with sampling procedures, Specificity and NPV.
- Corrected the number of classification algorithms in ADR-001.
- Clarified the discrete mutual information scoring approach in the Literature section.
- Updated the independent metric verifier for dataset version 2.
- Added two unit tests covering RQ1 model coverage and balanced training sample counts.
- Corrected the AI usage records while preserving the existing table structure.

## Independent Metric Verification

| Experiment | Values checked | Mismatches |
| --- | ---: | ---: |
| EXP-BASE-CLS-01 | 840 | 0 |
| EXP-RQ1-CLS-01 | 840 | 0 |
| EXP-BASE-CLS-02 | 840 | 0 |
| Total | 2520 | 0 |

The maximum absolute difference was 2.22044604925e-16.

The RQ1 audit covers GradientBoosting only, as its out-of-fold predictions are the ones stored in the repository. The original experimental results were not modified.

Detailed validation files are available in docs/validation.

## Testing

- Ruff: all checks passed.
- Pytest: 322 tests passed in 89.68 seconds.

AI assistance is documented in docs/ai_usage_log.md.
