# Literature

The literature relevant to this project connects child flourishing, survey measurement, feature selection, and exploratory clustering. These areas provide the background for asking whether a small subset of variables can preserve predictive performance and the structure obtained using all eligible features. They do not establish in advance which subset or model will work best on the supplied data.

## Child flourishing and the NSCH

The National Survey of Children's Health (NSCH) collects information on children's health, families, and living conditions. The U.S. Census Bureau's methodology report (2025) documents the 2023 survey's sampling, age-specific questionnaires, missing-data processing, and survey weights. This background matters because response patterns may reflect questionnaire eligibility as well as differences between children. National estimates from the survey should also be distinguished from findings in the course-provided analytic sample.

Bethell et al. (2019) examined flourishing among children aged 6–17 using the 2016 and 2017 NSCH. Their three-item index covered curiosity, task completion, and emotional regulation. They reported associations between flourishing and family resilience and connection, including among children experiencing adversity. This supports examining family and socioeconomic characteristics alongside health variables. However, their index differs from this project's supplied flourishing_all4 target, so their prevalence estimates and associations are not direct benchmarks for our models.

## Feature selection

The project compares three ways of ranking predictors. Mutual information measures statistical dependence rather than requiring a linear relationship. Ross (2014) developed an estimator for a discrete variable paired with a continuous variable, providing methodological background for continuous-predictor relevance to a binary target. The paper also emphasizes that estimation depends on whether variables are discrete or continuous. In this project, all features are treated as discrete for mutual information scoring, including the 11 count variables classified as continuous for preprocessing. Consequently, using an MI routine alone does not establish that every survey variable has been represented appropriately.

Tibshirani (1996) introduced the lasso, which constrains the sum of absolute coefficient values and can set coefficients to zero. This provides the basis for sparse coefficient-based selection. The original formulation concerns linear regression; our implementation uses L1-penalized logistic regression for the binary outcome. The shared principle is sparsity, while the fitted model and loss differ.

Breiman (2001) introduced random forests as ensembles of randomized trees and discussed variable importance. Trees provide a different way of assessing predictors from either a univariate dependence score or a sparse linear predictor. In this project, the selection forest ranks variables using impurity-based importance. The resulting ranks describe the fitted predictive procedure and should not be interpreted as causal effects on flourishing.

These complementary methods motivate comparing subsets of 10, 25, 50, and 100 variables with the full eligible set. Under ADR-003, preprocessing and feature selection are fitted within each training fold. The project's AUC and F1 comparison thresholds are predefined team criteria, rather than conclusions taken from these papers.

## Stability of selected variables

Nogueira et al. (2018) distinguish selection stability from predictive performance and examine how selected variables change with sampling and algorithmic randomness. Their work motivates checking whether a compact subset is reproducible. Extension 1 uses Jaccard overlap, the intersection divided by the union of two selected sets, across folds and techniques. This descriptive overlap is not the chance-corrected estimator developed by Nogueira et al.; the project's random-selection comparison must be reported separately.

## Clustering and interpretation

MacQueen (1967) described k-means in terms of partitions with low within-group variation. Fraley and Raftery (2002) reviewed model-based clustering using finite mixtures, including Gaussian models, and related this framework to approaches such as k-means and Ward clustering. These perspectives support comparing centroid-based, hierarchical, and probabilistic methods instead of treating one partition as a unique description of the children.

Rousseeuw (1987) introduced silhouettes to assess how an observation fits its own cluster relative to neighboring clusters. Average silhouette width provides an internal criterion for comparing candidate partitions. Here, ADR-004 combines this criterion with a minimum cluster-size rule. Neither a favorable silhouette nor a difference in cluster flourishing rates establishes a clinical category. Furthermore, clustering on variables selected using the target is indirectly informed by labels, even though the target itself is excluded from clustering inputs.
