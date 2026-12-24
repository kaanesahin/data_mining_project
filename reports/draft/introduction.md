# Introduction

Child flourishing is an important aspect of children's overall well-being and development. It is associated with children's emotional, social, physical, and family environments. Understanding the characteristics associated with flourishing may help identify relevant patterns in children's health and living conditions and support better planning of educational and family-support programs.

This project investigates child flourishing using a dataset derived from the 2023 National Survey of Children's Health (NSCH). The provided dataset contains 32,934 child records and 155 columns, covering physical and mental health, family characteristics, healthcare access, social conditions, and environmental factors. Direct demographic and income variables, such as age, sex, race, and household income, are not included in the current dataset.

The binary target variable, `flourishing_all4`, indicates whether a child meets four survey-based criteria related to learning interest, task persistence, emotional regulation, and caring about school performance. The original target variable is preserved without modification or recomputation.

A major challenge in this dataset is its high dimensionality. Using a large number of variables may increase computational complexity, introduce redundant information, and make model interpretation more difficult. Therefore, this project investigates whether smaller subsets of relevant features can provide comparable predictive performance and preserve meaningful clustering structures.

## Research Question (RQ1)

**Can a smaller and more interpretable set of predictors achieve classification and clustering results comparable to the full valid feature set?**

After excluding 23 columns according to the project requirements and leakage-prevention decisions, 132 eligible features remain available for analysis.

Three feature selection techniques are considered:

- Mutual Information
- L1-penalized Logistic Regression
- Random Forest feature importance

Reduced feature subsets containing 10, 25, 50, and 100 variables are compared with the full set of 132 eligible features.

The research question is investigated through two complementary analyses:

### Classification Analysis

Classification analysis evaluates whether reduced feature subsets can achieve predictive performance comparable to the full feature set. The evaluation uses fixed stratified five-fold cross-validation and compares multiple classification algorithms using appropriate performance metrics.

Preprocessing and feature selection are fitted within the training portion of each fold to prevent information leakage from held-out records.

### Clustering Analysis

Clustering analysis investigates whether reduced feature subsets preserve meaningful similarities and differences among child records compared with the full feature set.

The analysis considers cluster quality, cluster sizes, and the characteristics of the resulting groups. The flourishing target is excluded from the clustering inputs and is used afterward for interpretation where appropriate.

When clustering uses features selected through supervised methods, the resulting feature representation is indirectly informed by the target. This distinction is considered when interpreting the clustering results.

The identified clusters are interpreted as exploratory patterns rather than established clinical categories.

## Extension E1: Feature Selection Stability

In addition to classification performance and clustering structure, this project investigates the stability of feature selection.

A feature subset that performs well may not necessarily remain consistent across different training samples or selection methods. Therefore, Extension E1 examines whether the feature selection techniques identify similar variables across cross-validation folds and across techniques.

Jaccard similarity is used to measure the overlap between selected feature subsets. The analysis also aims to identify a core set of variables selected by all three feature selection techniques, if such a common set exists.

Random-selection and shuffled-label references provide additional context for interpreting the observed stability.

## Project Contributions

The main contributions of this project include:

- Preparation and documentation of 132 eligible features after excluding 23 columns.
- Creation of a data dictionary describing feature meanings, types, domains, special response codes, and information sources.
- Identification of continuous and categorical features based on their meanings and response definitions.
- Consistent handling of missing values and special survey response codes.
- Comparison of full-feature and reduced-feature classification models.
- Investigation of clustering structures using different feature representations.
- Evaluation of feature selection stability across folds and techniques.
- Identification of common predictors selected by different feature selection methods.
- Evaluation of class balancing and training sample size through sampling experiments and learning curve analysis.
- Establishment of a reproducible experimental framework using fixed stratified five-fold cross-validation for classification.

The overall objective is to investigate whether dimensionality reduction can support more interpretable and computationally efficient data mining while maintaining useful predictive performance and clustering information.

The findings are interpreted within the limitations of the provided dataset. Predictive associations do not establish causal relationships, and results from the course-provided sample should not be directly generalized to the entire child population.