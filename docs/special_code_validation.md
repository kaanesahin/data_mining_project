# Special Code Validation

## Sources

- U.S. Census Bureau – 2023 NSCH Topical Variable List
- CAHMI – 2023 NSCH SPSS Codebook, Version 1, May 2025
- ADR-002
- Shared project configuration
- `data/metadata/exempt_columns_check.csv`

## Special Response Codes

| Code | Meaning | Project treatment |
|---|---|---|
| 90 | Not in universe | -1 |
| 95 | Logical skip | -1 |
| 96 | Suppressed for confidentiality | -1 |
| 99 | No valid response | NaN |

Code 96 is retained as -1 according to the current team decision documented in ADR-002.

## Exempt Numerical Measurements

| Variables | Values | Decision |
|---|---|---|
| FPL_I1–FPL_I6 | 90, 95, 96, 99 | Preserve as valid poverty ratio measurements |
| BIRTHWT_OZ_S | 90, 95, 96, 99 | Preserve as valid birth weight measurements |

According to the team's exemption validation, 148 measurement cells are protected by these exceptions.

## Feature Types

- FPL_I1–FPL_I6: continuous
- BIRTHWT_OZ_S: continuous
- BREASTFEDEND_MO_S: continuous
- nomObesity6to17_23: categorical

## Preprocessing Rule

Special response codes must be processed according to the shared configuration and ADR-002. Valid numerical measurements in exempt columns must not be incorrectly converted into missing values or special response indicators.

## Validation Results

- Dataset columns: 811
- Excluded columns: 33
- Valid model features: 778
- Continuous features: 48
- Categorical features: 730
- Feature type validation tests: 3 passed
- Full project tests: 141 passed
- Ruff: All checks passed

## Generalization

The metadata can be reused for additional training records if the variable definitions, response coding and dataset schema remain compatible.

## Limitations

Structural validation and successful preprocessing tests do not guarantee complete semantic verification of all variable definitions.

Unverified variable-specific response codes remain explicitly marked in the data dictionary. ADR-002 and the shared project configuration remain the authoritative references for preprocessing decisions.