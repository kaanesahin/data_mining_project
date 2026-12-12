# Special Code Validation

## Source

U.S. Census Bureau — 2023 NSCH Topical Variable List.

## Valid Numerical Values

| Variables | Values | Decision | Source page |
|---|---|---|---|
| FPL_I1–FPL_I6 | 90, 95, 96, 99 | Preserve as valid poverty ratio values | 23 |
| BIRTHWT_OZ_S | 90, 95, 96, 99 | Preserve as valid birth weight values | 10 |

## Additional Feature Types

- FPL_I1–FPL_I6: continuous
- BIRTHWT_OZ_S: continuous
- BREASTFEDEND_MO_S: continuous
- nomObesity6to17_23: categorical

## Preprocessing Rule

Missing-value codes must be handled according to variable-specific definitions. The values 90, 95, 96, and 99 must not be globally converted to missing values.

## Generalization

Feature definitions are independent of the number of child records. The same metadata can be used for additional training records when variable definitions remain unchanged.

## Limitation

The course dataset's transformation history and final exclusion list require separate verification.