# Data

## 1. Dataset Description

The dataset used in this project is derived from the 2023 National Survey of Children's Health (NSCH). The provided dataset contains 32,934 child records and 155 columns.

The dataset includes physical and mental health information, family characteristics, healthcare access, and social and environmental risk factors.

The current dataset was provided by the course instructor on December 16, 2026. Unnecessary variables had already been removed by the instructor before the dataset was provided for feature selection.

The target variable is `flourishing_all4`.

### Target Distribution

The supplied binary target is used as recorded in the raw file; it is not recomputed from the original flourishing items.

Table D1 presents target class distribution.

**Table D1.** Target class distribution

| Target value | Records |   Share |
| ------------ | ------: | ------: |
| 0            |   13944 |  42.34% |
| 1            |   18990 |  57.66% |
| Total        |   32934 | 100.00% |

### Dataset Version and Fixed Folds

The verified input is `data/raw/nsch_2023_ml_ready_strict.csv`. Its source, byte size, shape, and SHA256 are recorded in `data/metadata/dataset_version.md`.

The CSV contains 32,934 records and 155 columns and is 10,833,168 bytes long. Its SHA256 is:

```text
36bf8bfc0fc020435106f2d718cb7e5262c26fba12827854fd6228042adc4eab
```

This dataset represents version 2 of the project data. The earlier dataset containing 1,978 records and 811 columns, together with its experimental results, has been archived in `archive/v1_1978x811`.

The exact Census release underlying the course-provided file has not been established; the version record documents this provenance limitation.

Evaluation uses the existing stratified 5-fold assignment in `data/metadata/folds.csv`, generated with seed 42. Each child occurs in exactly one held-out fold. Assignments are joined by `child_id`, not by row position, and the frozen file is reused across experiments.

Table D2 presents fixed stratified fold distribution.

**Table D2.** Fixed stratified fold distribution

| Fold | Records | Target 0 | Target 1 |
| ---- | ------: | -------: | -------: |
| 0    |    6587 |     2789 |     3798 |
| 1    |    6587 |     2789 |     3798 |
| 2    |    6587 |     2789 |     3798 |
| 3    |    6587 |     2789 |     3798 |
| 4    |    6586 |     2788 |     3798 |

The frozen fold file has the following SHA256:

```text
6d646d3f51edeb8632c3d3eb2082adf22b6adeb28f4ed3ce7d9da4e846bb316d
```

## 2. Feature Selection

A total of 23 columns were excluded according to the project's exclusion table. These exclusions include identifiers, survey-related variables, the target variable and duplicate or redundant variables.

After applying the exclusion list, 132 features remained available for modeling.

Table D3 presents dataset characteristics and feature counts.

**Table D3.** Dataset characteristics and feature counts

| Dataset characteristic     | Value |
| -------------------------- | ----: |
| Number of records          | 32934 |
| Original number of columns |   155 |
| Excluded columns           |    23 |
| Available features         |   132 |
| Continuous features        |    11 |
| Categorical features       |   121 |

### Excluded Columns

The complete excluded set below follows `data/metadata/exclusion_table.csv`. Detailed reasons and sources are documented in that table and ADR-002.

- **Administrative / survey design (3)**: `FIPSST`, `FWC`, `STRATUM`.
- **Identifier (1)**: `child_id`.
- **Target (1)**: `flourishing_all4`.
- **Duplicate or redundant variables (18)**: `MAKEFRIEND`, `DiffMem_23`, `ADHDSevInd_23`, `ADHD_23`, `SC_CSHCN`, `argue_23`, `MentHCare_23`, `BULLIED_R`, `bully_23`, `PickyEat_23`, `AutismSev_23`, `SCREENTIME`, `LowInterest_23`, `autism_23`, `npmCareCoorR_23`, `CareCoorR_23`, `K7Q02R_R`, `ACEincome_23`.

Exclusions and feature selection decisions are based on the current dataset version.

The original flourishing items `K6Q71_R` and `K7Q82_R` through `K7Q85_R` are not present in the current dataset.

The exclusion process reduces redundancy in the feature set and prevents the target variable and administrative identifiers from being used as predictors. However, eliminating these columns does not establish that every possible source of data leakage has been removed.

### Leakage Screening

A leakage scan was performed to identify feature values observed in at least 30 children for which the target mean was exactly 0 or 1. No groups or columns were flagged. The results are recorded in `results/tables/leakage_scan.csv`. This finding does not rule out every possible form of data leakage.

## 3. Feature Classification

Features were classified into two groups: continuous and categorical.

Continuous features include numerical counts and quantitative indicators. Examples include `MedRiskct_23`, `CondCnt_23`, `WCRIdomains_23`, `TOTCSHCN` and `ACEct_23`.

The complete set of 11 continuous features is:

- `MedRiskct_23`
- `CondCnt_23`
- `WCRIdomains_23`
- `cntdiff`
- `TOTCSHCN`
- `RelHlthRiskct_23`
- `TOTNONSHCN`
- `ACEct_23`
- `CtFamRes_23`
- `SocRiskct_23`
- `ACE6ctHH_23`

Categorical features include binary responses, nominal categories, ordinal response scales and grouped numerical responses.

The classification process considered variable definitions and response meanings rather than relying only on numerical data types.

The results are stored in `data/metadata/feature_types.csv`.

## 4. Missing Values and Special Response Codes

The dataset contains missing values and special survey response codes. These codes have different meanings and must be distinguished from valid numerical measurements.

Table D4 presents special response codes and their frequencies.

**Table D4.** Special response codes and their frequencies

| Code | Meaning                        | Full dataset count | Model features count |
| ---- | ------------------------------ | -----------------: | -------------------: |
| 90   | Not in universe                |                  0 |                    0 |
| 95   | Logical skip                   |              40760 |                40760 |
| 96   | Not applicable (only in ASDDrType_23: the child never had autism) |              31242 |                31242 |
| 99   | No valid response              |              44231 |                40905 |

According to the current project configuration, codes 90, 95 and 96 are represented by -1, while code 99 is converted to NaN.

The measurements requiring special-code exemptions in version 1 are not present in version 2. Therefore, no column-specific exemptions are required for the current dataset.

Missing-value handling follows ADR-002 and the shared preprocessing configuration.

### Missing Value Analysis

Missing values and not-applicable responses were analyzed separately using `data/metadata/data_profile.csv`.

Table D5 presents missing-value and not-applicable response counts.

**Table D5.** Missing-value and not-applicable response counts

| Criterion                           | Full dataset | Model features |
| ----------------------------------- | -----------: | -------------: |
| Total columns                       |          155 |            132 |
| True missing cells                  |        44231 |          40905 |
| Cells mapped to -1                  |        72002 |          72002 |
| Missing rate above 50%              |            0 |              0 |
| Blank or whitespace-only text cells |            0 |              0 |

After excluding 23 columns, the number of true missing cells decreases from 44,231 to 40,905.

Not-applicable responses are distinguished from ordinary missing values because some survey questions are applicable only to specific groups of respondents. Code 96 indicates a not-applicable response in ASDDrType_23 and is mapped to -1 according to the project configuration.

These statistics are based on the current mapped data profile rather than treating the original numerical response codes as ordinary measurements.

### Fold-Specific Missing-Value Handling

`prepare_features` converts numeric text and blank strings, applies the shared special-code rules, and removes the excluded columns. The resulting 132-feature table contains 40,905 missing cells before imputation.

For classification and feature selection, imputation is fitted separately on the training rows of each fold: medians are used for continuous variables and the most frequent valid response is used for categorical variables.

The `-1` values are preserved and excluded from the calculation of these statistics. If a training column has no valid observed answers, the shared imputer uses `-1` as its fallback. The fitted training statistics are then applied to the held-out rows. Scaling is also fitted on training rows only.

The Excel export is designed to contain prepared data before imputation or scaling, so missing cells remain blank. No whole-dataset median or mode is used to prepare this delivery file.

## 5. Data Dictionary

A data dictionary was prepared to document the 132 available features.

The dictionary contains the following fields:

- code
- description
- domain
- type
- special_codes
- source

The main references are the U.S. Census Bureau 2023 NSCH Topical Variable List, the CAHMI 2023 NSCH SPSS Codebook and the variable documentation provided for the course.

The dictionary is stored in `data/metadata/data_dictionary.csv`.

Table D6 presents selected examples from the data dictionary.

**Table D6.** Selected data fields in the dataset

| Attribute Name | Description | Data Type |
| --- | --- | --- |
| K8Q31 | How Often Have You Felt - Child Hard to Care For (T1 T2 T3) | Categorical |
| DiffCare_23 | Parent felt child is much harder to care for than most children during the past month | Categorical |
| bother_23 | Parent felt that their child does things that bother them during the past month | Categorical |
| MedRiskct_23 | Count of medical health risks - 4 components, age 0-17 years | Continuous |
| MEDB10ScrQ5_23 | Indicator 2.10: Children with mental, emotional, developmental or behavioral problems, age 3-17 years | Categorical |
| CondCnt_23 | Number of current health conditions reported from a list of 24 | Continuous |
| RelHlthRiskct_23 | Number of relational health risks- among children who have at least 2 valid responses from 4 items | Continuous |
| ACE6ctHH_23 | Number of household-based adverse childhood experiences based on 6 household items | Continuous |

The complete dictionary documents all 132 available features.

## 6. Data Validation

The dataset was loaded and checked using the shared data layer. The generated data profile and fixed fold assignments were examined to verify the current dataset structure.

Table D7 presents dataset validation results.

**Table D7.** Dataset validation results

| Validation criterion                      | Result      |
| ----------------------------------------- | ----------- |
| Raw dataset shape                         | 32934 x 155 |
| Fully duplicate rows                      | 0           |
| Available features                        | 132         |
| Continuous features                       | 11          |
| Categorical features                      | 121         |
| Records represented in fixed folds        | 32934       |
| Number of fixed folds                     | 5           |
| Columns with over 50% true missing values | 0           |

Structural checks do not establish that every source description is substantively correct.

Revision-specific automated test results are recorded in the project work logs and GitHub Actions.

## 7. Limitations

The dictionary's response-code summaries and domain assignments have been completed using observed data and thematic classification. This completion does not imply that every definition has been verified against an official source.

These uncertainties are explicitly indicated in the metadata files.

Successful metadata validation does not guarantee model accuracy or generalization performance.

The sample contains 10,205 children with `SC_CSHCN = 1` (30.99% of all records), indicating that a substantial proportion of the sample consists of children flagged by the special-health-care-needs screener. This count was checked directly in the course-provided CSV.

Consequently, unweighted sample findings should not be presented as population estimates or assumed to generalize to all children. The survey weight `FWC` is excluded from the predictor set under ADR-002; these predictive analyses are not a substitute for a survey-weighted population analysis.

The current dataset does not contain direct age, gender, race or income variables. The dataset version record reports that all 1,263 children matched exactly with version 1 belonged to the questionnaire forms for ages 6-17. This suggests that the dataset may represent this age range, but the age range cannot be confirmed directly from the current file.

The instructor removed unnecessary variables before providing the current dataset. As documented in the dataset version record, the ordering of variables shows a strong correspondence with their association with the target (Cramer's V rank agreement of 0.996). This suggests that the initial feature filtering may have been informed by the target. The original filtering procedure is unknown, so the possible influence of this earlier selection on evaluation results must be acknowledged.

The U.S. Census Bureau re-released the 2023 NSCH topical files in December 2025 following a correction involving the `K4Q01` variable. The underlying Census release used to create the course-provided dataset is unknown.
