# Data

## 1. Dataset Description

The dataset used in this project is derived from the 2023 National Survey of Children's Health (NSCH). The provided dataset contains 1,978 child records and 811 columns.

The dataset includes demographic characteristics, physical and mental health information, family characteristics, socioeconomic conditions, healthcare access and environmental factors.

The target variable is `flourishing_all4`.

## 2. Feature Selection

A total of 33 columns were excluded according to the project's exclusion table. These exclusions include identifiers, survey-related variables, constant variables and variables identified as potential sources of target leakage.

After applying the exclusion list, 778 features remained available for modeling.

| Dataset characteristic | Value |
|---|---:|
| Number of records | 1978 |
| Original number of columns | 811 |
| Excluded columns | 33 |
| Available features | 778 |
| Continuous features | 48 |
| Categorical features | 730 |

## 3. Feature Classification

Features were classified into two groups: continuous and categorical.

Continuous features include numerical measurements, durations, ages and actual counts. Examples include HEIGHT, WEIGHT, BIRTHWT_OZ_S and FPL_I1–FPL_I6.

Categorical features include binary responses, nominal categories, ordinal response scales and grouped numerical responses.

The classification process considered variable definitions and response meanings rather than relying only on numerical data types.

The results are stored in `data/metadata/feature_types.csv`.

## 4. Missing Values and Special Response Codes

The dataset contains missing values and special survey response codes. These codes have different meanings and must be distinguished from valid numerical measurements.

| Code | Meaning |
|---|---|
| 90 | Not in universe |
| 95 | Logical skip |
| 96 | Suppressed for confidentiality |
| 99 | No valid response |

According to the current project configuration, codes 90, 95 and 96 are represented by -1, while code 99 is converted to NaN when it represents an invalid response.

FPL_I1–FPL_I6 and BIRTHWT_OZ_S are exempt from the relevant global special-code transformations because these numerical values can represent valid measurements.

Missing-value handling follows ADR-002 and the shared preprocessing configuration.
### Missing Value Analysis

Missing values and not-applicable responses were analyzed separately using `data_profile.csv`.

| Criterion | Full dataset | Model features |
|---|---:|---:|
| Total columns | 811 | 778 |
| Missing rate above 50% | 0 | 0 |
| Not-applicable rate above 50% | 182 | 172 |
| Combined rate above 50% | 182 | 172 |
| Combined rate above 90% | 10 | 10 |
| Maximum missing rate | 30.33% | 30.33% |
| Columns without missing values | 100 | 94 |
| Completely missing columns | 0 | 0 |

The variable nomObesity6to17_23 contains 74 blank
text cells. After accounting for these cells,
the number of columns without missing values
is 100 in the full dataset and 94 after
feature exclusion.
Before feature exclusion, 182 columns have a combined missing and not-applicable response rate above 50%. After excluding 33 columns, this number decreases to 172.

Not-applicable responses are distinguished from ordinary missing values because some survey questions are applicable only to specific groups of respondents.

These statistics are based on the current mapped data profile rather than the raw numerical response codes.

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

| Validation criterion | Result |
|---|---|
| Feature coverage | 778/778 |
| Duplicate feature names | 0 |
| Missing features | 0 |
| Unexpected features | 0 |
| Feature type mismatches | 0 |
| Empty metadata cells | 0 |
| Feature validation tests | 3/3 passed |
| Full project tests | 141/141 passed |
| Ruff checks | Passed |

## 7. Additional Training Data

Approximately 32,000 additional child records are planned to be used as training data.

The existing feature metadata can be reused if the additional records have compatible variable definitions, response codes and column structures.

The additional training records must remain separate from the independent test dataset.

## 8. Limitations

Although structural validation and automated project tests were completed successfully, some variable definitions, domains and variable-specific response codes still require source verification.

These uncertainties are explicitly indicated in the metadata files.

Successful metadata validation does not guarantee model accuracy or generalization performance.
