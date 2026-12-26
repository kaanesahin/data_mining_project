# Method

<!-- Figure 1 is final. Table M1 is a temporary label: replace it with the final Table number when the sections are merged in Word. -->

Figure 1 shows the workflow of the project. The data are prepared once and split into five folds. Feature selection is then run inside the training rows of every fold. Its output feeds three analyses: classification and clustering for RQ1, and the stability study of Extension 1. Every rule that decides a result was written down in a decision record (ADR-002 to ADR-004) and committed to the repository before the experiment it governs was run. The settings are kept in configuration files, not in the code.

![Workflow of the project](../../results/figures/workflow.png)

**Figure 1.** Workflow of the project. Feature selection uses only the training rows of each fold. The clustering algorithms never take the target as input; the reduced sets were chosen with it, and flourishing rates are computed after the clusters have been formed.

## Data preparation

The course data set has 32,934 children and 155 columns. The target, `flourishing_all4`, is 1 for a flourishing child (18,990 children, 57.7%) and 0 otherwise (13,944 children). Twenty-three columns are excluded before modelling: the target, the child identifier, three survey design columns (`FWC`, `STRATUM`, `FIPSST`) and 18 columns that are exact copies of an earlier column. This leaves 132 features, 11 continuous and 121 categorical. The Data section describes the variables and the exclusion table.

The survey uses special codes instead of answers. Code 95 and code 96 mean that a question did not apply to the child; for example, the type of doctor who first diagnosed autism (`ASDDrType_23`) is coded 96 for every child who never had autism. They are recoded to −1 and kept as a category of their own, because "not applicable" carries information. Code 99 means that an answer is missing; it becomes an empty value and is imputed. Imputation uses the median for continuous features and the most frequent real answer for categorical features. Both are computed only from real answers, never from −1.

All features are then standardised. A categorical feature keeps its survey code as one numeric column instead of being split into one column per category. This keeps k selected features as exactly k model inputs, which RQ1 needs. Most categorical answers are ordered (for example "never", "sometimes", "usually", "always"), but some are not, and distance-based methods such as k-nearest neighbours and K-Means treat the codes as distances. We return to this in the limitations.

The children are split once into five stratified folds with seed 42 (four folds of 6,587 children and one of 6,586, each with the same share of flourishing children). The same folds are used in every classification experiment. In each fold, the imputer, the scaler, the feature selection and the model are fitted on the four training folds only and applied to the held-out fold. No information from the test fold reaches the training process.

## Classification

Eleven classifiers with fixed settings are compared (Table M1). The project description asks for at least ten. A support vector machine was planned but removed before any result on this data set was produced, because its training time grows roughly with the square of the number of children. A majority-class Dummy classifier is added as a reference; it is never a candidate for the best model. No hyperparameters were tuned.

**Table M1.** The eleven classifiers and their settings (scikit-learn 1.9.1; unlisted settings are the library defaults).

| Model | Settings |
|---|---|
| Logistic regression | C = 0.1, at most 2,000 iterations |
| Linear discriminant analysis (LDA) | lsqr solver, automatic shrinkage |
| Gaussian naive Bayes | defaults |
| k-nearest neighbours (kNN) | 15 neighbours |
| Decision tree | maximum depth 6 |
| Random forest | 300 trees |
| Extra trees | 300 trees |
| AdaBoost | defaults |
| Gradient boosting | defaults |
| Histogram gradient boosting | defaults |
| Multilayer perceptron (MLP) | one hidden layer of 64 units, early stopping |
| Dummy (reference) | always predicts the most frequent class of the training rows |

Every model outputs a probability of flourishing for each child in the test fold. A child is predicted as flourishing when this probability is at least 0.5. Flourishing (1) is the positive class. From the confusion matrix of each test fold we compute classification accuracy (CA), Precision, Recall (sensitivity), Specificity, negative predictive value (NPV), F1 and the area under the ROC curve (AUC). We also report the General Performance Score (GPS) of De Diego et al. (2022), in the form that combines four rates by their harmonic mean:

GPS = 4 / (1/Precision + 1/Recall + 1/Specificity + 1/NPV)

GPS is high only when all four rates are high. A model that predicts mainly one class gets a low GPS even if its accuracy is high. It equals the harmonic mean of the F1 score of the flourishing class and the F1 score of the non-flourishing class. When a rate is undefined (for example, Precision for a model that never predicts 1), it is set to 0, and GPS is then 0. Every metric is reported as the mean and standard deviation over the five test folds.

The best model is the one with the highest mean AUC on all 132 features. Ties are broken by F1 and then by the order of Table M1.

## Feature selection for RQ1

Three techniques rank the features. Each one is fitted on the training rows of a fold, after imputation and scaling, and keeps the top k features for k = 10, 25, 50 and 100.

- **Mutual information (MI)** measures any statistical dependence between a feature and the target, not only a linear one. All features are scored as discrete variables. The 121 categorical features are survey codes, and the 11 continuous ones are small counts with 4 to 16 distinct values, for which the k-nearest-neighbour estimator of continuous mutual information (Ross, 2014) is not reliable.
- **L1 logistic regression** (Tibshirani, 1996) sets the coefficients of weak features to exactly zero. The penalty is relaxed step by step, starting at C = 0.001 and doubling C, until at least k coefficients are non-zero. The features are then ranked by the size of their coefficients.
- **Random forest importance** (Breiman, 2001) ranks the features by their mean decrease in impurity in a forest of 500 trees.

Because the selection is repeated in every fold, each fold has its own list of k features. The classifiers are trained and tested on that fold's list. This gives 12 reduced sets (3 techniques × 4 values of k) for each fold. For clustering and Extension 1, which need one list per technique and k, a consensus set is formed: the features selected in at least three of the five folds, filled up or cut to exactly k by their mean rank.

**Classification criterion (ADR-003).** A reduced set is *comparable* to the full set when, for the best full-set model, its mean AUC is at most 0.02 lower and its mean F1 is at most 0.02 lower than with all 132 features. A higher value counts as no drop. Our hypothesis H1 is that at least one technique gives a comparable set with 50 or fewer features. These rules were fixed before any classification result was seen. No significance test is used. The 0.02 tolerance is a working convention; it is about four times the fold-to-fold standard deviation of the best model's AUC (0.005, Analysis: Classification).

## Clustering for RQ1

The clustering algorithms never take the target as input. The features are imputed and scaled on all children, and principal component analysis keeps the components that explain 80% of the variance. K-Means (MacQueen, 1967; 10 initialisations with k-means++), agglomerative clustering with Ward linkage and a Gaussian mixture model with full covariance matrices (Fraley & Raftery, 2002) are run for k = 2 to 8. For each algorithm, the number of clusters with the highest mean Silhouette (Rousseeuw, 1987) is chosen among the solutions whose smallest cluster holds at least 5% of the children. The Davies–Bouldin and Calinski–Harabasz indices are reported next to it. Flourishing rates are computed only after the clusters have been formed.

A consensus set gives *comparable* clusters (ADR-004) when, with the same algorithm and the same k, its Adjusted Rand Index (ARI) with the full-set clusters is at least 0.5 and the order of the clusters by flourishing rate is preserved. The consensus sets come from the feature selection above, which used the target in the training folds. The target therefore enters the reduced-set clustering indirectly, through the choice of features, but never as an input of the algorithms. The Analysis: Clustering section gives the details.

## Extension 1: stability of the selection

Extension 1 compares the selected lists themselves with the Jaccard index (shared features divided by the features in either list). It is computed between the five folds of one technique and between two techniques in the same fold. The core set holds the features that are in the consensus sets of all three techniques. Two references show how much overlap is expected without a real signal. The first is the overlap expected between random sets of the same size; its mean is computed exactly, and 1,000 random pairs give its 95th percentile. The second repeats the whole selection five times with the target shuffled inside each fold. Nogueira et al. (2018) describe stability measures with a correction for chance; we report the simpler Jaccard index next to both references instead.

## Additional analysis: sampling

Two further classification experiments study sampling. Neither changes the best model or the RQ1 verdict. In both, sampling is applied only to the training rows of a fold; the test fold is always complete and keeps the real share of flourishing children. The preprocessing and the model are fitted on the sample.

- **Class balance (EXP-BASE-CLS-02).** In every training fold, randomly chosen flourishing children are removed until both classes have the same size (random undersampling). All eleven models and the Dummy are trained on all 132 features, and every metric is compared with the full-set result.
- **Training-set size (EXP-BASE-CLS-03).** Stratified samples of 1,000, 2,500, 5,000 and 10,000 children are drawn from every training fold; a smaller sample is always part of the larger one. Logistic regression, random forest and gradient boosting are trained on each sample and on the whole training fold. Before the experiment we fixed the reading rule: the smallest sample whose mean AUC is at most 0.01 below that of the whole training fold is "enough".

## Reproducibility

All experiments use seed 42 and the same folds. Each run of an official experiment is recorded in `experiments/registry.csv` with the commit of the code, the SHA256 checksums of the data, the folds and the configuration files, and the software versions (Python 3.11.9, scikit-learn 1.9.1, pandas 3.1.2). A run is refused if the code has uncommitted changes. Unit and validation tests run automatically on every push. The classification metrics are also recomputed from the saved out-of-fold predictions with independent code (`scripts/verify_metrics.py`; reports in `docs/validation/`). The commands that reproduce every result are listed in the repository README.
