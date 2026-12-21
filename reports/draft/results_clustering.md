# Analysis: Clustering

<!-- Table C1-C4 and Figure C1-C4 are temporary labels. Replace them with the final Table and Figure numbers when the sections are merged in Word. -->

This section answers the clustering part of RQ1: do children fall into the same groups when only a few selected variables are used instead of all 132? The target was never used to form clusters. Flourishing rates were calculated only after the clusters had been formed.

## Approach

All 32,934 children were clustered with three algorithms that rest on different assumptions: K-Means, agglomerative clustering with Ward linkage, and a Gaussian mixture model (GMM). The variables were imputed and scaled with the same steps as in classification, and principal component analysis then kept the components needed for 80% of the variance (28 components for the full set). Each algorithm was run for k = 2 to 8.

The rules below were fixed in ADR-004 before any clustering result on this data set was seen.

- **Number of clusters.** The k with the highest mean Silhouette is chosen among solutions whose smallest cluster holds at least 5% of the children (1,647).
- **Headline algorithm.** The algorithm with the highest Silhouette on the full set is discussed first.
- **Comparable.** A reduced set gives comparable clusters if, with the same algorithm and the same k, its Adjusted Rand Index (ARI) with the full-set clusters is at least 0.5 and the order of the clusters by flourishing rate is preserved. An ARI of 1 means identical groups and 0 means agreement at chance level.

## Clusters in the full feature set (EXP-BASE-CLU-01)

Table C1 shows the solution selected for each algorithm. All three algorithms selected two clusters.

**Table C1.** Clusters selected on the full feature set, with three internal metrics.

| Algorithm | k | Cluster sizes | Silhouette | Davies–Bouldin | Calinski–Harabasz |
|---|---|---|---|---|---|
| **Ward (headline)** | 2 | 5,612 / 27,322 | **0.387** | 1.595 | 9,396 |
| K-Means | 2 | 7,636 / 25,298 | 0.373 | 1.598 | 11,135 |
| GMM | 2 | 13,851 / 19,083 | 0.219 | 2.048 | 7,072 |

![Mean Silhouette for k = 2 to 8](../../results/figures/clu_k_selection.png)

**Figure C1.** Mean Silhouette for each number of clusters. Hollow points break the 5% rule and could not be chosen.

As Figure C1 shows, the Silhouette falls quickly after k = 2: for Ward it drops from 0.387 to 0.197 at k = 3. Values below 0.4 also show that the two groups are not sharply separated. They are better read as two ends of a range than as two distinct types of children.

### What the clusters describe

Figure C2 shows the variables that separate the Ward clusters most: the number of special health care need criteria met, ongoing emotional, behavioral or developmental issues, the number of current health conditions and the number of medical health risks.

![Features that separate the Ward clusters most](../../results/figures/clu_profiles.png)

**Figure C2.** Twelve features with the largest distance from the overall mean, in standard deviations. For the features with a negative value in cluster 0, a low code means that the condition or need is present.

Table C2 describes the same two clusters in the original units of the survey answers.

**Table C2.** Profile of the Ward clusters (`results/tables/clu_full_description.csv`). Missing answers are left out of each row.

| Measure | Smaller cluster (n = 5,612) | Larger cluster (n = 27,322) |
|---|---|---|
| Special health care needs | 96.2% | 17.6% |
| ADD/ADHD, ever diagnosed | 68.5% | 5.1% |
| Anxiety, ever diagnosed | 57.6% | 10.7% |
| Behavior problems, ever diagnosed | 49.7% | 3.2% |
| Learning disability, ever diagnosed | 41.1% | 3.5% |
| Depression, ever diagnosed | 34.8% | 3.2% |
| Special education or early intervention plan, ever | 58.9% | 11.0% |
| Current health conditions (of 24), mean | 3.98 | 0.65 |
| Functional difficulties (of 12), mean | 1.47 | 0.26 |
| Adverse childhood experiences (of 10), mean | 1.78 | 0.69 |

We call the smaller group "complex health and developmental needs" and the larger group "few reported health needs". These names are short descriptions, not clinical categories.

### Flourishing in the clusters

Table C3 gives the share of flourishing children in the two clusters of each algorithm, and Figure C3 shows it for Ward.

**Table C3.** Share of flourishing children in the two clusters of each algorithm.

| Algorithm | Cluster with more health needs | Cluster with fewer health needs | Difference |
|---|---|---|---|
| Ward | 16.4% of 5,612 | 66.1% of 27,322 | 49.8 points |
| K-Means | 19.9% of 7,636 | 69.1% of 25,298 | 49.2 points |
| GMM | 36.1% of 13,851 | 73.3% of 19,083 | 37.3 points |

![Flourishing by Ward cluster](../../results/figures/clu_flourishing.png)

**Figure C3.** Share of flourishing children in the Ward clusters. The dashed line is the share in the whole data set, 57.7%.

Although the target was not an input, the two groups differ strongly in flourishing. This is an association and does not show that health needs cause lower flourishing. The difference also has limits: about one in six children with complex needs is flourishing, and about one in three children with few needs is not.

### Do the algorithms agree?

Ward and K-Means find similar groups (ARI 0.68). GMM draws the line elsewhere: its ARI is 0.38 with K-Means and 0.24 with Ward. Its larger cluster contains no child who was ever diagnosed with ADD/ADHD, anxiety, behavior problems, a learning disability or depression, so even one such diagnosis places a child in the other cluster. That cluster is therefore more than twice as large as the smaller Ward cluster. All three describe the same direction, more or fewer health needs, but the place of the boundary depends on the algorithm.

## Clusters in the reduced sets (EXP-RQ1-CLU-01)

The three selection techniques (mutual information, L1 logistic regression, random forest) and four sizes (10, 25, 50, 100) give 12 reduced sets. Each set contains the variables selected in at least three of the five folds, adjusted to exactly the required size by mean rank. With three algorithms this makes 36 comparisons. Table C4 and Figure C4 show the ARI of each comparison.

**Table C4.** ARI with the full-set clusters of the same algorithm, by number of selected features. Bold values meet the criterion.

| Algorithm | Technique | 10 | 25 | 50 | 100 | Smallest comparable set |
|---|---|---|---|---|---|---|
| **Ward (headline)** | MI | 0.41 | **0.50** | **0.69** | 0.43 | 25 |
| | L1 | **0.61** | 0.47 | **0.50** | **0.64** | 10 |
| | RF | 0.05 | **0.54** | **0.63** | 0.39 | 25 |
| K-Means | MI | **0.77** | **0.84** | **0.84** | **0.94** | 10 |
| | L1 | **0.68** | **0.67** | **0.82** | **0.92** | 10 |
| | RF | 0.37 | **0.59** | **0.82** | **0.86** | 25 |
| GMM | MI | 0.41 | **0.52** | **0.58** | **0.82** | 25 |
| | L1 | 0.33 | 0.42 | **0.71** | **0.86** | 50 |
| | RF | 0.19 | 0.39 | 0.44 | **0.54** | 100 |

![Agreement with the full-set clusters](../../results/figures/rq1_clustering_ari.png)

**Figure C4.** ARI between reduced-set and full-set clusters. The dashed line is the 0.5 criterion.

The flourishing order was preserved in all 36 comparisons, so the ARI alone decided every verdict. When k was selected again on each reduced set, all 36 runs chose two clusters, the same number as in the full set.

**Ward, the headline algorithm, is comparable from 10 features with L1 and from 25 features with mutual information and random forest, but this result is not stable.** The agreement does not grow steadily with the number of features. With L1 it passes at 10 features (0.61), fails at 25 (0.47) and passes narrowly at 50 (0.502). With mutual information it passes narrowly at 25 (0.501). With mutual information and random forest it fails again at 100 features. A likely reason is that Ward builds its groups by successive merges that are never undone, so a small change in the input can move many children at once.

**K-Means is more consistent.** Once it meets the criterion it stays above it: from 10 features with mutual information and L1, and from 25 with random forest. With 10 features chosen by mutual information, its ARI is already 0.77. GMM needs more features, between 25 and 100.

## Answer to the clustering part of RQ1

Yes, with a caution. For every technique, 10 to 25 of the 132 features were enough for Ward and K-Means to reproduce the full-set groups under our criterion. The evidence is strong for K-Means and weak for Ward, where the result depends on the exact set. The number of features needed also depends on the technique: random forest needed at least 25 in every case.

## Limitations

- The reduced sets were selected with the help of the target. Their clusters therefore carry indirect label information, even though the target is not a clustering input.
- The 0.5 criterion and the 5% rule are team conventions, not statistical tests. Two Ward results (0.501 and 0.502) are so close to the line that a small change could reverse them.
- With only two clusters, preserving the flourishing order is an easy condition. It adds little to the ARI.
- Silhouette values of different feature sets are calculated in different spaces, so we do not compare them with each other.
- Many variables describe the same health conditions in different ways. This gives health needs more weight in the clusters than areas with fewer variables.
- The data set has no age, sex or income column, so we cannot report how the clusters differ in these respects. Survey weights were not used, so the percentages describe the children in the file, not the population of the United States.
