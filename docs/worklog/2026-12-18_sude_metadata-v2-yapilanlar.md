# Metadata Update – Dataset Version 2

**Date:** 18.12.2026
**Prepared by:** Sude (K3)

## 1. Objective

The metadata and related documentation were updated to ensure compatibility with the new version of the 2023 NSCH dataset.

## 2. Dataset Changes

| Property | Previous version | Current version |
|---|---:|---:|
| Child records | 1,978 | 32,934 |
| Dataset columns | 811 | 155 |
| Excluded columns | 33 | 23 |
| Eligible features | 778 | 132 |
| Continuous features | 48 | 11 |
| Categorical features | 730 | 121 |

## 3. Data Dictionary Update

- Updated `data/metadata/data_dictionary.csv` to contain the 132 eligible features.
- Removed variables that are no longer included in the valid feature set, including 18 duplicate columns.
- Added ASDDrType_23 as a categorical feature.
- Updated special response codes according to the current dataset.
- Preserved existing descriptions, domains and source information for retained variables.
- Ensured consistency with the updated `feature_types.csv`.
- Removed the temporary Python update script after completing the metadata changes.

The domain assignment for ASDDrType_23 was made consistently with related autism variables. Independent verification of its official domain classification remains incomplete.

## 4. Special Code Validation

Special response code counts were independently calculated from the current raw dataset using the 132 eligible features.

| Code | Affected features | Cell count |
|---|---:|---:|
| 90 | 0 | 0 |
| 95 | 8 | 40,760 |
| 96 | 1 | 31,242 |
| 99 | 112 | 40,905 |

All calculated counts matched the statistics documented in ADR-002.

No numerical measurement exemptions are required in the current dataset. Previous exemption validation records remain available in the version 1 archive.

## 5. Documentation Updates

The following files were updated:

- `data/metadata/data_dictionary.csv`
- `docs/decisions/ADR-006.md`
- `docs/special_code_validation.md`
- `reports/draft/introduction.md`

Previous validation records were preserved as historical information where appropriate.

## 6. Validation and Test Results

- Dataset dimensions: 32,934 × 155
- Eligible feature dimensions: 32,934 × 132
- Continuous features: 11
- Categorical features: 121
- Ruff: All checks passed.
- Pytest: 264 passed, 2 failed.

Both failed tests are located in `tests/unit/test_selection.py`:

- `test_categorical_features_follow_the_switch`
- `test_run_selection_reads_categorical_features_by_default`

Both tests expect 730 categorical features from the previous dataset instead of the current 121 categorical features.

These tests were not modified because they are outside the scope of the assigned metadata tasks.

## 7. Scope and Limitations

The raw dataset, feature_types.csv, preprocessing configuration, model implementation and test files were not modified.

Structural metadata validation and raw data comparisons were completed. Complete independent semantic verification against official source documents remains a limitation.

## 8. Conclusion

The assigned metadata and documentation updates for dataset version 2 were completed. The updated dataset dimensions, feature types and special response code counts were verified against the current raw data.