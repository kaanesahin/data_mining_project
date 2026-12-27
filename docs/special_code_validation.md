# Special Code Validation

## Sources

- U.S. Census Bureau – 2023 NSCH Topical Variable List
- CAHMI – 2023 NSCH SPSS Codebook, Version 1, May 2025
- ADR-002 (Dataset Version 2, December 17, 2026)
- Shared project configuration (`configs/shared/base.yaml`)
- `data/raw/nsch_2023_ml_ready_strict.csv`
- `data/metadata/feature_types.csv`

## Special Response Codes

| Code | Meaning | Project treatment | Affected columns | Cell count |
|---|---|---|---|---|
| 90 | Not in universe | -1 | 0 | 0 |
| 95 | Logical skip | -1 | 8 | 40,760 |
| 96 | Not applicable (only in ASDDrType_23: the child never had autism) | -1 | 1 | 31,242 |
| 99 | No valid response | NaN | 112 | 40,905 |

Code 96 is retained as -1 according to the current team decision documented in ADR-002.

Code 95 is observed in the following eight variables:

- MotherMH_23
- MotherHSt_23
- FatherMH_23
- FatherHSt_23
- A2_MENTHEALTH
- RaiseConc_23
- BestChoice_23
- DiscussOpt_23

Code 96 is observed only in ASDDrType_23 for children who have never had autism (`autism_23 = 1`).

Code 99 is observed in 112 eligible features.

Codes 90, 995, 996, 999, 9990 and 9999 are not present in the current dataset.

## Exempt Numerical Measurements

No numerical measurement exemptions are required for dataset version 2.

The previously exempt variables FPL_I1–FPL_I6 and BIRTHWT_OZ_S are not present in the current dataset. The maximum valid response value is 23, so valid numerical responses do not overlap with special response codes.

The `exempt_columns` list is empty in the current project configuration. The exemption mechanism remains available in the preprocessing implementation.

The previous validation of 148 protected measurement cells applies only to dataset version 1. The corresponding validation file is preserved at:

`archive/v1_1978x811/metadata/exempt_columns_check.csv`

## Feature Types

The current dataset contains 11 continuous and 121 categorical eligible features.

The continuous features are:

- MedRiskct_23
- CondCnt_23
- WCRIdomains_23
- cntdiff
- TOTCSHCN
- RelHlthRiskct_23
- TOTNONSHCN
- ACEct_23
- CtFamRes_23
- SocRiskct_23
- ACE6ctHH_23

ASDDrType_23 is included as a categorical feature.

Feature classifications are maintained consistently with `data/metadata/feature_types.csv`.

## Preprocessing Rule

Special response codes must be processed according to the shared configuration and ADR-002.

Codes 95 and 96 are mapped to -1, representing not applicable or intentionally unavailable responses. Code 99 is mapped to NaN.

Missing values are imputed using only the training portion of each cross-validation fold. Median imputation is used for continuous features, and the most frequent valid response is used for categorical features.

Imputation statistics are calculated from valid responses without including -1 values. This prevents information leakage and preserves the distinction between missing and not applicable responses.

## Validation Results

Dataset version 2:

- Dataset records: 32,934
- Dataset columns: 155
- Excluded columns: 23
- Valid model features: 132
- Continuous features: 11
- Categorical features: 121
- Excluded duplicate columns: 18
- Exempt numerical columns: 0
- Protected measurement cells: 0
- Code 95: 40,760 cells across 8 features
- Code 96: 31,242 cells in 1 feature
- Code 99: 40,905 cells across 112 features

The dataset statistics are consistent with the current team decision documented in ADR-002.

- Previous validation (December 18, 2026): 264 tests passed and 2 failed.
- The previous failures were caused by outdated assertions in `tests/unit/test_selection.py`, which expected 730 categorical features instead of the current 121. These assertions have since been corrected.
- Current validation (December 25, 2026):
  - Ruff: All checks passed.
  - Full project tests: 326 passed, 0 failed.

## Generalization

The metadata can be reused for additional training records if the variable definitions, response coding and dataset schema remain compatible.

## Limitations

Structural validation and successful preprocessing tests do not guarantee complete semantic verification of all variable definitions.

Unverified variable-specific response codes remain explicitly marked in the data dictionary. ADR-002 and the shared project configuration remain the authoritative references for preprocessing decisions.

Last updated: December 25, 2026.