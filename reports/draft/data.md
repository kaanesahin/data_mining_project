# Data

## 1. Dataset Description

The dataset used in this project is derived from the 2023 National Survey of Children's Health (NSCH). The provided dataset contains 1,978 child records and 811 columns.

The dataset includes demographic characteristics, physical and mental health information, family characteristics, socioeconomic conditions, healthcare access and environmental factors.

The target variable is `flourishing_all4`.

### Target Distribution

The supplied binary target is used as recorded in the raw file; it is not
recomputed from the excluded flourishing items.

| Target value | Records |   Share |
| ------------ | ------: | ------: |
| 0            |    1064 |  53.79% |
| 1            |     914 |  46.21% |
| Total        |    1978 | 100.00% |

### Dataset Version and Fixed Folds

The verified input is `data/raw/nsch_2023_ml_ready_full.csv`. Its source, byte size,
shape, and SHA256 are recorded in `data/metadata/dataset_version.md`.
The CSV contains 1,978 records and 811 columns and is
3,669,985 bytes long. Its SHA256 is:

```text
2d8de6763029f053e8625bbd7770e3d8a5f389bd0a58de0b87e836b1cb838448
```

The exact Census release underlying the course-provided file has not been
established; the version record documents this provenance limitation.

Evaluation uses the existing stratified 5-fold assignment in
`data/metadata/folds.csv`, generated with seed 42. Each child occurs
in exactly one held-out fold. Assignments are joined by `child_id`,
not by row position, and the frozen file is reused across experiments.

| Fold | Records | Target 0 | Target 1 |
| ---- | ------: | -------: | -------: |
| 0    |     396 |      213 |      183 |
| 1    |     396 |      213 |      183 |
| 2    |     396 |      213 |      183 |
| 3    |     395 |      213 |      182 |
| 4    |     395 |      212 |      183 |

The frozen fold file has the following SHA256:

```text
837e9aac67f49ff8186d821abfec37177ed5a745413c40769c4d85854206f5db
```

## 2. Feature Selection

A total of 33 columns were excluded according to the project's exclusion table. These exclusions include identifiers, survey-related variables, constant variables and variables identified as potential sources of target leakage.

After applying the exclusion list, 778 features remained available for modeling.

| Dataset characteristic     | Value |
| -------------------------- | ----: |
| Number of records          |  1978 |
| Original number of columns |   811 |
| Excluded columns           |    33 |
| Available features         |   778 |
| Continuous features        |    48 |
| Categorical features       |   730 |

### Excluded Columns and Leakage Evidence

The complete excluded set below is taken from
`data/metadata/exclusion_table.csv`; detailed reasons and sources remain in
that table and ADR-002. `child_id` is an identifier, and `YEAR` is constant
at 2023 throughout this file.

- **Administrative / survey design (4)**: `FIPSST`, `FWC`, `STRATUM`, `YEAR`.
- **Identifier (1)**: `child_id`.
- **Target (1)**: `flourishing_all4`.
- **Leakage candidate excluded by ADR-002 (1)**: `ASDDrType_23`.
- **Target-derived variables (26)**: `K6Q70_R`, `K6Q71_R`, `K6Q72_R`, `K6Q73_R`, `K7Q82_R`, `K7Q83_R`, `K7Q84_R`, `K7Q85_R`, `SchlEngage_23`, `cares_23`, `curious0to5_23`, `curious6to17_23`, `finishes_23`, `flourish6mto17_23`, `flrish0to5_23`, `flrish6to17_23`, `flrsh0to5ct`, `flrsh6to17ct`, `homework_23`, `nomFlrish6mto5_23`, `nomFlrish6to17CSHCN_23`, `nomFlrish6to17_23`, `resil0to5_23`, `resil6to17_23`, `smile_23`, `tender_23`.

The raw-data scan in `results/tables/leakage_scan.csv` found the following
pure groups for `ASDDrType_23`, using a minimum group size of 30:

| Raw value | Records | Target mean |
| --------- | ------: | ----------: |
| 3         |     530 |         0.0 |
| 4         |     187 |         0.0 |
| 5         |     139 |         0.0 |
| 99        |      30 |         0.0 |

Together, these groups contain 886 children, all with target 0. This observed association was used as evidence for the ADR-002 exclusion;
it is not a causal finding or proof that every possible source of leakage
has been eliminated. The scan uses raw values, so the row for 99 describes
an observed raw response code rather than an imputed value.

## 3. Feature Classification

Features were classified into two groups: continuous and categorical.

Continuous features include numerical measurements, durations, ages and actual counts. Examples include HEIGHT, WEIGHT, BIRTHWT_OZ_S and FPL_I1–FPL_I6.

Categorical features include binary responses, nominal categories, ordinal response scales and grouped numerical responses.

The classification process considered variable definitions and response meanings rather than relying only on numerical data types.

The results are stored in `data/metadata/feature_types.csv`.

## 4. Missing Values and Special Response Codes

The dataset contains missing values and special survey response codes. These codes have different meanings and must be distinguished from valid numerical measurements.

| Code | Meaning                        |
| ---- | ------------------------------ |
| 90   | Not in universe                |
| 95   | Logical skip                   |
| 96   | Suppressed for confidentiality |
| 99   | No valid response              |

According to the current project configuration, codes 90, 95 and 96 are represented by -1, while code 99 is converted to NaN when it represents an invalid response.

FPL_I1–FPL_I6 and BIRTHWT_OZ_S are exempt from the relevant global special-code transformations because these numerical values can represent valid measurements.

Missing-value handling follows ADR-002 and the shared preprocessing configuration.

### Missing Value Analysis

Missing values and not-applicable responses were analyzed separately using `data_profile.csv`.

| Criterion                      | Full dataset | Model features |
| ------------------------------ | -----------: | -------------: |
| Total columns                  |          811 |            778 |
| Missing rate above 50%         |            0 |              0 |
| Not-applicable rate above 50%  |          182 |            172 |
| Combined rate above 50%        |          182 |            172 |
| Combined rate above 90%        |           10 |             10 |
| Maximum missing rate           |       30.33% |         30.33% |
| Columns without missing values |          100 |             94 |
| Completely missing columns     |            0 |              0 |

The variable nomObesity6to17_23 contains 74 blank
text cells. After accounting for these cells,
the number of columns without missing values
is 100 in the full dataset and 94 after
feature exclusion.
Before feature exclusion, 182 columns have a combined missing and not-applicable response rate above 50%. After excluding 33 columns, this number decreases to 172.

Not-applicable responses are distinguished from ordinary missing values because some survey questions are applicable only to specific groups of respondents.

These statistics are based on the current mapped data profile rather than the raw numerical response codes.

### Fold-Specific Missing-Value Handling

`prepare_features` converts numeric text and blank strings, applies the
shared special-code rules, and removes the excluded columns. The resulting
778-feature table contains 13,492 missing cells
before imputation. In particular, the 74 blank text cells are converted to
NaN rather than treated as valid responses.

For classification and feature selection, imputation is fitted separately
on the training rows of each fold: medians are used for continuous variables
and the most frequent valid response is used for categorical variables.
The `-1` values are preserved and excluded from the calculation of these
statistics. If a training column has no valid observed answers, the shared
imputer uses `-1` as its fallback. The fitted training statistics are then
applied to the held-out rows. Scaling is also fitted on training rows only.

The Excel export contains prepared data before imputation or scaling, so
missing cells remain blank. No whole-dataset median or mode is used to
prepare this delivery file.

## 5. Data Dictionary

A data dictionary was prepared to document the 778 available features.

The dictionary contains the following fields:

- code
- description
- domain
- type
- special_codes
- source

The main references are the U.S. Census Bureau 2023 NSCH Topical Variable List, the CAHMI 2023 NSCH SPSS Codebook and the variable documentation provided for the course.

The dictionary is stored in `data/metadata/data_dictionary.csv`.

## 6. Data Validation

The feature metadata and data dictionary were checked for structural consistency.

The verified raw file contains 0 fully duplicate
rows. All 1,978 child identifiers are unique and non-missing. Dictionary
codes and types were also compared with the 778 eligible features;
these structural checks do not establish that every source description is
substantively correct.

| Validation criterion     | Result         |
| ------------------------ | -------------- |
| Feature coverage         | 778/778        |
| Duplicate feature names  | 0              |
| Missing features         | 0              |
| Unexpected features      | 0              |
| Feature type mismatches  | 0              |
| Empty metadata cells     | 0              |
| Feature validation tests | 3/3 passed     |
| Full project tests       | 141/141 passed |
| Ruff checks              | Passed         |

The test counts in the table above describe the earlier metadata-validation
stage. Revision-specific execution results are recorded in the work logs
and GitHub Actions; the table is not a current full-suite test count.

## 7. Additional Training Data

Approximately 32,000 additional child records are planned to be used as training data.

The existing feature metadata can be reused if the additional records have compatible variable definitions, response codes and column structures.

The additional training records must remain separate from the independent test dataset.

This section describes a prospective plan. At the reviewed repository
revision, the verified raw input available for these analyses is the
1,978-record course file; an additional training dataset has not been
verified as part of this data review.

## 8. Limitations

Structural validation and automated project tests were completed successfully. The dictionary's response-code summaries and domain assignments have been completed using observed data and thematic classification. This completion does not imply that every definition has been verified against an official source.

These uncertainties are explicitly indicated in the metadata files.

Successful metadata validation does not guarantee model accuracy or generalization performance.

The sample contains 1,835 children with `SC_CSHCN = 1`
(92.77% of all records), indicating a strong concentration
of children flagged by the special-health-care-needs screener. This count
was checked directly in the course-provided CSV. Consequently, unweighted
sample findings should not be presented as population estimates or assumed
to generalize to all children. The survey weight `FWC` is excluded from the
predictor set under ADR-002; these predictive analyses are not a substitute
for a survey-weighted population analysis.

The completed dictionary still distinguishes observed-code summaries and
thematically assigned domains from source-verified definitions. In
particular, the exact source definition of `hrsareg` remains unconfirmed.
