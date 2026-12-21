# Extension 1

<!-- Table S1-S4 and Figure S1-S2 are temporary labels. Replace them with the final Table and Figure numbers when the sections are merged in Word. -->

**Are the selected features stable, and which features do all techniques agree on?**

A small feature set is only useful for interpretation if it does not depend on which children happened to be in the training data. Extension 1 (EXP-E1-01) therefore studies the feature lists themselves, not the performance of the models trained on them.

## Approach

In RQ1, three techniques (mutual information, MI; L1 logistic regression; random forest, RF) each selected 10, 25, 50 and 100 of the 132 features in five training folds. We compared these lists with the Jaccard index, which is the number of shared features divided by the number of features in either list. A value of 1 means identical lists.

- **Within a technique:** the mean over the 10 pairs of folds shows whether a technique repeats its own choice.
- **Across techniques:** the mean over the five folds shows whether two techniques choose the same features from the same children.
- **Core set:** the features that are in the consensus set of all three techniques.

A high Jaccard value can be misleading, so we used two references:

1. **Random sets.** Two random lists also overlap, and the overlap grows with their size: 0.04 for 10 features but 0.61 for 100 features out of 132.
2. **Shuffled labels.** The whole selection was repeated five times with the target values shuffled inside each fold. There is then nothing to learn, so any stability that remains comes from the technique and not from flourishing.

Nogueira et al. (2018) recommend a chance-corrected stability measure. We report the simpler Jaccard index next to both references instead.

## Stability within each technique

Table S1 and Figure S1 show how similar the lists of each technique are across folds.

**Table S1.** Mean Jaccard index between folds, by number of selected features. Values with real labels are in bold.

| Technique | Labels | 10 | 25 | 50 | 100 |
|---|---|---|---|---|---|
| MI | Real | **1.00** | **1.00** | **1.00** | **0.97** |
| | Shuffled | 0.40 | 0.39 | 0.53 | 0.75 |
| L1 | Real | **0.85** | **0.76** | **0.66** | **0.72** |
| | Shuffled | 0.25 | 0.34 | 0.44 | 0.69 |
| RF | Real | **0.87** | **0.88** | **0.97** | **1.00** |
| | Shuffled | 1.00 | 0.98 | 0.97 | 0.98 |
| Random sets | – | 0.04 | 0.11 | 0.24 | 0.61 |

![Stability of each technique between folds](../../results/figures/e1_within.png)

**Figure S1.** Mean Jaccard index between folds for real labels, shuffled labels and random sets.

**MI and L1 are stable because of the target.** MI chose the same 10, 25 and 50 features in every fold, against 0.39 to 0.53 with shuffled labels. L1 is less stable but clearly above its reference up to 50 features. At 100 features the gap almost disappears (0.72 against 0.69).

**The stability of RF is not evidence of a link with flourishing.** RF looks very stable (0.87 at 10 features), but with shuffled labels it is about as stable or more so (1.00 at 10 features). With shuffled labels, RF chose exactly the same 10 features in all 25 runs. The likely reason is that impurity-based importance favors features with many different values: these 10 features have 5.1 different answers on average, against 3.6 for all 132. This does not mean that the RF lists are meaningless. Only 3 of its 10 consensus features are also among these 10. It means that the stability score alone cannot show their value. Without the shuffled reference we would have drawn the wrong conclusion.

The high stability is also partly a result of the data size. Each training set has more than 26,000 children, and any two of them share three quarters of their children.

## Agreement across techniques

Table S2 and the left panel of Figure S2 compare the features that two techniques chose in the same fold.

**Table S2.** Mean Jaccard index between two techniques in the same fold. Values with real labels are in bold.

| Pair | Labels | 10 | 25 | 50 | 100 |
|---|---|---|---|---|---|
| MI and L1 | Real | **0.25** | **0.24** | **0.30** | **0.59** |
| | Shuffled | 0.12 | 0.18 | 0.29 | 0.62 |
| MI and RF | Real | **0.33** | **0.36** | **0.40** | **0.63** |
| | Shuffled | 0.10 | 0.22 | 0.39 | 0.68 |
| L1 and RF | Real | **0.49** | **0.41** | **0.36** | **0.62** |
| | Shuffled | 0.08 | 0.14 | 0.26 | 0.60 |
| Random sets | – | 0.04 | 0.11 | 0.24 | 0.61 |

At 10 and 25 features the agreement is above both references for every pair, although the margin is small for MI and L1 at 25 features (0.24 against 0.18). It is still far from complete: two techniques share between about a quarter and a half of their combined choices. At 50 features only L1 and RF remain clearly above the shuffled reference, and at 100 features no pair beats random sets by more than 0.02. One reason is redundancy. MI scores each feature alone, so it keeps several versions of the same question. Its first four features are two parent-report items and their recoded versions (`K8Q31` and `DiffCare_23`, `K8Q32` and `bother_23`). L1 tends to keep one version and uses the remaining places for other topics, such as school grades.

## Core set

Table S3 and the right panel of Figure S2 compare the size of the core set with both references.

**Table S3.** Number of features in the core set, compared with random sets and shuffled labels. Bold sizes are larger than the largest core set found with shuffled labels.

| k | Features in the core set | Random sets (expected) | Shuffled labels (mean) | Shuffled labels (largest) |
|---|---|---|---|---|
| 10 | **3** | 0.06 | 1.0 | 2 |
| 25 | **8** | 0.90 | 3.0 | 4 |
| 50 | 15 | 7.17 | 13.6 | 17 |
| 100 | 58 | 57.39 | 60.2 | 64 |

![Agreement across techniques and size of the core set](../../results/figures/e1_across.png)

**Figure S2.** Overlap between techniques (left) and size of the core set (right).

The core sets for 50 and 100 features are no larger than those found with shuffled labels, so we interpret only the sets for 10 and 25 features. Table S4 lists the eight features of the core set at 25 features; the first three also form the core set at 10 features.

**Table S4.** Core features. All three techniques selected each of these eight features in all five folds.

| Feature | Meaning | In the core set at |
|---|---|---|
| `DiffCare_23` | Parent felt the child is much harder to care for than most children, past month | 10 and 25 |
| `bother_23` | Parent felt the child does things that really bother them, past month | 10 and 25 |
| `MEDB10ScrQ5_23` | Child has a mental, emotional, developmental or behavioral problem (survey indicator 2.10) | 10 and 25 |
| `GRADES` | Grades received in school | 25 |
| `MakeFriend_23` | Difficulty making or keeping friends | 25 |
| `ShareIdeas_23` | How well the child shares ideas or talks about things that matter with the parent | 25 |
| `MedRiskct_23` | Number of medical health risks (of 4) | 25 |
| `SC_K2Q22` | Child needs treatment for an emotional, developmental or behavioral problem | 25 |

The eight features cover four topics: the strain the parent feels in caring for the child, emotional and behavioral health, relationships, and school results. The direction is as expected. For example, 72.6% of children are flourishing when the parent never felt that the child was hard to care for, but only 8.1% when the parent usually or always felt this.

## Conclusion of Extension 1

A small core can be identified with confidence: three features at k = 10 and eight at k = 25. Longer lists should not be interpreted feature by feature, because the core sets at 50 and 100 features are no larger than without any signal. The result also shows that stability must be compared with a shuffled-label reference: a technique can be perfectly stable and still have learned nothing.

## Limitations

- The three strongest core features come from the parent, who also answered the four flourishing items. A parent who finds the child difficult may answer both in the same direction, so part of the association may come from the informant.
- The shuffled reference uses five repeats. This is enough to show the large differences above, but not for a precise significance level.
- The columns of the provided file had already been reduced before we received it, and their order follows their association with the target. Stability might be lower on the original survey.
- Features outside the core set are not necessarily unimportant. A technique may have chosen a different version of the same question.
