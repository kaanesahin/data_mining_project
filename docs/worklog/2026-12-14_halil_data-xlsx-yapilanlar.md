December 14, 2026 — Data Workbook Export
Implementation
scripts/build_data_xlsx.py was implemented using the shared configuration
and the existing data-loading, feature-preparation, fold-loading, and
exclusion-table functions. The export adds no derived variables or new
metadata. Missing values remain blank; imputation and scaling are not run.

The default output is data/processed/Data.xlsx. A different destination
can be supplied with --output path/to/Data.xlsx.
Sheet Rows, excluding the header Columns
clean_data 1978 780
folds 1978 2
data_dictionary 778 6
exclusions 33 4

The clean-data sheet contains the child identifier, 778 eligible features,
and the target. Fold IDs, dictionary coverage, duplicate feature codes,
and dictionary/feature-type consistency are checked before export.
Headers are frozen and filters are enabled. A completed temporary workbook
replaces the destination, avoiding a partially written delivery file.
Verification
Verification was performed in the separate working copy based on 4ce9ed4:

- All four sheets were read back and compared with the export tables.
- Numeric values matched within a tolerance of 1e-12; text values matched.
- All 13,492 missing cells in the eligible features remained empty in Excel.
- Fold assignments, dictionary entries, and exclusions matched their CSVs.
- The raw CSV's recorded SHA256 remained unchanged.
- Ruff passed, and all 198 existing project tests passed.
  The separate verification environment used Python 3.12, pandas 2.2.3,
  scikit-learn 1.8.0, and openpyxl 3.1.5.

The script was subsequently added to Halil's local project and run in its
.venv environment. The workbook was created at data/processed/Data.xlsx
with the sheet dimensions listed above. Local Ruff checks passed, and all
198 project tests passed in 70.10 seconds. The initial missing-pandas error
was resolved by activating the existing project environment.
Metadata and Delivery Status
The workbook uses the current dictionary, including its existing
unverified-source notes. The final delivery workbook should be regenerated
after Sude completes the dictionary. This export does not validate the
dictionary's substantive source claims.

The script was transferred to Halil's local project, and local execution
and checks were completed. This work log was updated for transfer after
those checks. Commit and push are not confirmed by this document.
