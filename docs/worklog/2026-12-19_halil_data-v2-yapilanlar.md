# Work Log - Data Version 2

Date: 19 December 2026
Owner: Halil (K3)

## Completed Tasks

- Updated the Data report according to the new dataset version.
- Regenerated the data profile for 32,934 records and 155 columns.
- Verified 23 excluded columns and 132 eligible features.
- Checked the target distribution and fixed fold assignments.
- Updated missing-value and special-code statistics.
- Regenerated the leakage scan.
- Generated the updated Data.xlsx workbook with four worksheets.

## Validation Results

- Continuous features: 11
- Categorical features: 121
- True missing cells in model features: 40,905
- Cells mapped to -1: 72,002
- Duplicate rows: 0
- Flagged leakage groups: 0
- Flagged leakage columns: 0
- Ruff: All checks passed.
- Pytest: 290 tests passed.

## Outputs

- reports/draft/data.md
- data/metadata/data_profile.csv
- results/tables/leakage_scan.csv
- data/processed/Data.xlsx (generated locally)

The existing scripts and shared configuration were used.
No changes were made to the raw dataset.

## Additional Tasks

- Updated the dataset figures in ADR-001.
- Completed the experiment design document based on ADR-003 and ADR-004.
- Corrected the formatting of the assigned AI usage log entries.
- Prepared a 23-slide presentation skeleton with reserved areas for experimental results.
