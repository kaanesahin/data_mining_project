# Analysis: Classification

<!-- Table P1-P4 and Figure P1-P4 are temporary labels (P = prediction). Replace them with the final Table and Figure numbers when the sections are merged in Word. -->

This section answers the classification part of RQ1: can a model trained on a few selected features predict flourishing as well as a model trained on all 132? We first compare the eleven classifiers on all features (EXP-BASE-CLS-01). We then train the best of them on the reduced sets (EXP-RQ1-CLS-01). Finally, two additional experiments look at sampling (EXP-BASE-CLS-02 and EXP-BASE-CLS-03). The Method section describes the models, the metrics and the criterion. Every number below comes from the result files named in the captions.

## All 132 features (EXP-BASE-CLS-01)

Table P1 lists the eleven classifiers and the Dummy reference, ordered by classification accuracy.

**Table P1.** Classification results on all 132 features: mean over the five test folds, ordered by CA. The best model by the ADR-003 rule (highest mean AUC) is in bold. Source: `results/tables/cls_full.csv`.

| Model | CA | Precision | Recall | Specificity | NPV | F1 | GPS | AUC |
|---|---|---|---|---|---|---|---|---|
| **Gradient boosting** | **0.779** | **0.780** | **0.859** | **0.670** | **0.778** | **0.818** | **0.766** | **0.854** |
| Histogram gradient boosting | 0.779 | 0.782 | 0.854 | 0.676 | 0.773 | 0.816 | 0.766 | 0.852 |
| Logistic regression | 0.774 | 0.773 | 0.861 | 0.656 | 0.776 | 0.815 | 0.759 | 0.848 |
| MLP | 0.772 | 0.777 | 0.847 | 0.669 | 0.763 | 0.811 | 0.758 | 0.845 |
| AdaBoost | 0.771 | 0.775 | 0.850 | 0.664 | 0.765 | 0.811 | 0.758 | 0.846 |
| LDA | 0.771 | 0.763 | 0.875 | 0.630 | 0.787 | 0.815 | 0.753 | 0.847 |
| Random forest | 0.771 | 0.775 | 0.849 | 0.665 | 0.764 | 0.811 | 0.758 | 0.845 |
| Extra trees | 0.768 | 0.773 | 0.847 | 0.661 | 0.761 | 0.808 | 0.754 | 0.841 |
| Decision tree | 0.751 | 0.752 | 0.848 | 0.619 | 0.749 | 0.797 | 0.732 | 0.819 |
| kNN | 0.741 | 0.716 | 0.911 | 0.509 | 0.808 | 0.802 | 0.702 | 0.809 |
| Gaussian naive Bayes | 0.734 | 0.728 | 0.859 | 0.564 | 0.746 | 0.788 | 0.708 | 0.756 |
| Dummy (reference) | 0.577 | 0.577 | 1.000 | 0.000 | 0.000 | 0.731 | 0.000 | 0.500 |

Gradient boosting is the best model, with an AUC of 0.854, an F1 of 0.818 and a CA of 0.779. Its lead is small. The first eight models lie within 0.013 AUC of each other (0.841 to 0.854), and histogram gradient boosting differs from gradient boosting by only 0.002 AUC and has the same CA. The fold-to-fold standard deviation of the AUC is between 0.001 and 0.006, and that of CA is between 0.004 and 0.008. The order among the leading models is therefore not certain; only the gap to the decision tree, kNN and Gaussian naive Bayes is clearly larger than this variation. A linear model, logistic regression, comes third with an AUC of 0.848. Most of the predictive information is therefore available to a simple model as well.

The Dummy row shows why accuracy and F1 alone are not enough. By predicting that every child is flourishing, it reaches a CA of 0.577 and an F1 of 0.731, because 57.7% of the children are flourishing. Its Specificity, NPV and GPS are 0, and its AUC is 0.5. GPS combines the four rates and only rewards a model that recognises both classes.

Figure P1 shows the ROC curves of the five models with the highest AUC.

![ROC curves of the top five models](../../results/figures/cls_roc_top5.png)

**Figure P1.** ROC curves of the five models with the highest mean AUC on all 132 features. Each curve is the average of the five test-fold curves; the legend gives the mean AUC ± standard deviation. Source: `results/raw/EXP-BASE-CLS-01_oof.csv`.

The five curves almost lie on top of each other, which confirms that the choice among them matters little. All of them are far above the diagonal of a random classifier.

Figure P2 shows the confusion matrix of gradient boosting, summed over the five test folds.

![Confusion matrix of gradient boosting](../../results/figures/cls_confusion_GradientBoosting.png)

**Figure P2.** Confusion matrix of gradient boosting on all 132 features, summed over the five test folds (32,934 children, threshold 0.5). Source: `results/raw/EXP-BASE-CLS-01_fold_metrics.csv`.

Of the 18,990 flourishing children, 16,318 (85.9%) are recognised and 2,672 are missed. Of the 13,944 children who are not flourishing, 9,343 (67.0%) are recognised, and 4,601 are wrongly predicted as flourishing. The model therefore leans towards the larger class: it misses about one in three children who are not flourishing, which is the group a practical screening would most want to find. Specificity is the weakest of the four rates for almost every model in Table P1. The class-balance experiment below examines this.

## Reduced feature sets (EXP-RQ1-CLS-01)

Gradient boosting was trained again on the 12 reduced sets (three techniques × k = 10, 25, 50, 100), each fold using the features selected in its own training rows. Table P2 compares each set with the full set by the ADR-003 criterion.

**Table P2.** Gradient boosting on the reduced sets: mean over the five test folds, and the drop from the full set (AUC 0.854, F1 0.818). A set is comparable when both drops are at most 0.02; a negative drop means a higher value than with all features. Sources: `results/tables/cls_rq1.csv`, `results/tables/rq1_verdict.csv`.

| Technique | k | CA | GPS | AUC | F1 | AUC drop | F1 drop | Comparable |
|---|---|---|---|---|---|---|---|---|
| MI | 10 | 0.742 | 0.721 | 0.799 | 0.792 | 0.055 | 0.025 | No |
| MI | 25 | 0.767 | 0.750 | 0.836 | 0.809 | 0.018 | 0.008 | **Yes** |
| MI | 50 | 0.773 | 0.758 | 0.845 | 0.814 | 0.009 | 0.003 | Yes |
| MI | 100 | 0.777 | 0.763 | 0.851 | 0.816 | 0.003 | 0.001 | Yes |
| L1 | 10 | 0.771 | 0.756 | 0.842 | 0.812 | 0.012 | 0.006 | **Yes** |
| L1 | 25 | 0.777 | 0.763 | 0.852 | 0.817 | 0.002 | 0.001 | Yes |
| L1 | 50 | 0.779 | 0.765 | 0.854 | 0.818 | 0.000 | 0.000 | Yes |
| L1 | 100 | 0.780 | 0.767 | 0.854 | 0.819 | −0.000 | −0.001 | Yes |
| RF | 10 | 0.767 | 0.752 | 0.839 | 0.809 | 0.015 | 0.009 | **Yes** |
| RF | 25 | 0.775 | 0.761 | 0.849 | 0.814 | 0.006 | 0.004 | Yes |
| RF | 50 | 0.779 | 0.765 | 0.852 | 0.817 | 0.003 | 0.000 | Yes |
| RF | 100 | 0.779 | 0.766 | 0.854 | 0.818 | −0.000 | −0.000 | Yes |

Bold marks the smallest comparable set of each technique. Figure P3 shows the same results as curves.

![AUC and F1 against the number of selected features](../../results/figures/rq1_metric_vs_k.png)

**Figure P3.** Mean AUC (left) and F1 (right) of gradient boosting against the number of selected features. The dashed line is the full-set value and the grey band the comparable range (a drop of at most 0.02). Source: `results/tables/cls_rq1.csv`.

Eleven of the twelve sets are comparable. With L1 logistic regression and with random forest importance, **10 of the 132 features are enough**: the AUC drops by 0.012 and 0.015 and the F1 by 0.006 and 0.009. Mutual information needs **25 features**; with 10 its AUC drops by 0.055, well outside the band. A likely reason is that mutual information scores every feature on its own: its 10-feature set contains pairs that carry nearly the same information, such as `K8Q31` and its two-level version `DiffCare_23` (Appendix, Table A3). From 50 features on, every technique is within 0.01 AUC of the full set, and L1 and random forest reach it at 100 features.

The drops at k = 10 are small but real. They are two to three times the fold-to-fold standard deviation of the AUC (0.005), and the AUC is lower than with all features in every one of the five folds. "Comparable" means "within our 0.02 tolerance", not "equal".

Hypothesis H1 (at least one technique gives a comparable set with 50 or fewer features) is **supported** for all three techniques.

The selected features are easy to read. Seven features are in the 10-feature consensus sets of both L1 and random forest: how often the parent felt that the child does things that bother them (`bother_23`) and that the child is hard to care for (`DiffCare_23`), whether the child has a mental, emotional, developmental or behavioral problem (`MEDB10ScrQ5_23`), how well the child shares ideas with the parent (`ShareIdeas_23`), difficulty making or keeping friends (`MakeFriend_23`), grades in school (`GRADES`) and whether the child argues too much (`K7Q70_R`). Extension 1 studies how stable these lists are. The associations are predictive, not causal, and several of these questions describe the parent's view of the child, which is close to the parent-reported flourishing items themselves.

## Additional analysis: sampling

### Class balance (EXP-BASE-CLS-02)

Figure P2 showed that the models lean towards the larger, flourishing class. In this experiment, every training fold was undersampled at random until both classes had the same size (about 22,310 children instead of 26,347). The test folds were not changed. Table P3 compares gradient boosting with and without balancing.

**Table P3.** Gradient boosting with and without undersampling of the training folds: mean over the five complete test folds. The last column gives the range of the change over the eleven models. Sources: `results/tables/cls_balanced.csv`, `results/tables/cls_balanced_vs_full.csv`.

| Metric | Without balancing | With balancing | Change | Change over the 11 models |
|---|---|---|---|---|
| CA | 0.779 | 0.775 | −0.004 | −0.007 to +0.008 |
| Precision | 0.780 | 0.807 | +0.027 | +0.000 to +0.031 |
| Recall | 0.859 | 0.803 | −0.056 | −0.069 to −0.001 |
| Specificity | 0.670 | 0.738 | +0.068 | +0.001 to +0.081 |
| NPV | 0.778 | 0.734 | −0.044 | −0.050 to −0.001 |
| F1 | 0.818 | 0.805 | −0.013 | −0.018 to −0.000 |
| GPS | 0.766 | 0.769 | +0.003 | −0.000 to +0.023 |
| AUC | 0.854 | 0.854 | 0.000 | −0.001 to +0.002 |

Balancing moves the trade-off between the two classes but does not make the models better at separating them. For ten of the eleven models, Specificity rises by 6 to 8 percentage points and Recall falls by 4 to 7 points. The AUC changes by at most 0.002. CA and GPS hardly change, and F1, which counts only the flourishing class, falls slightly. NPV falls as well: the model predicts "not flourishing" more often, so a larger share of these predictions are wrong. Gaussian naive Bayes is almost unaffected because its probabilities are mostly very close to 0 or 1. Balancing is therefore a choice about which error matters more, not a gain in performance. A similar shift could be reached without discarding children by moving the 0.5 threshold. The Dummy reference, trained on two equal classes, predicts 0 for every child (CA 0.423).

### Size of the training set (EXP-BASE-CLS-03)

Each training fold has about 26,347 children. Table P4 and Figure P4 show how three models perform when they are trained on smaller stratified samples and tested on the same complete test folds.

**Table P4.** Mean AUC over the five complete test folds by number of training children. Bold marks the smallest sample whose AUC is at most 0.01 below that of the whole training fold (the rule fixed before the experiment). Source: `results/tables/cls_learning_curve.csv`.

| Model | 1,000 | 2,500 | 5,000 | 10,000 | Whole fold (26,347) |
|---|---|---|---|---|---|
| Logistic regression | 0.827 | 0.837 | **0.842** | 0.845 | 0.848 |
| Random forest | 0.831 | **0.837** | 0.840 | 0.842 | 0.845 |
| Gradient boosting | 0.834 | 0.844 | **0.849** | 0.852 | 0.854 |

![Learning curve](../../results/figures/cls_learning_curve.png)

**Figure P4.** Mean AUC (left) and F1 (right) against the number of training children (log scale); bars show ± one standard deviation over the five folds, and rings mark the smallest sample that meets the rule. Source: `results/tables/cls_learning_curve.csv`.

All three models gain little beyond a few thousand children. By our rule, 2,500 training children are enough for random forest and 5,000 for logistic regression and gradient boosting, which is one fifth of a training fold. For gradient boosting, 2,500 children missed the rule by 0.0001 (a gap of 0.0101). Even 1,000 children reach an AUC of 0.827 to 0.834, only 0.014 to 0.021 below the whole fold. The models trained on the whole fold give exactly the full-set results of Table P1 (0.854 for gradient boosting, 0.848 for logistic regression), so the sampling code does not change the main experiment. The flat curve also explains why the eleven models in Table P1 are so close: with this many children, the limit is the information in the features, not the amount of data.

## Answer to the classification part of RQ1

Yes. Gradient boosting on all 132 features reaches an AUC of 0.854 and an F1 of 0.818. With 10 features selected by L1 logistic regression or random forest importance, or 25 selected by mutual information, both values stay within 0.02 of the full set, so H1 is supported. The two sampling experiments add that balancing the classes shifts errors from one class to the other without raising the AUC, and that a few thousand training children already give nearly the full performance.

## Limitations

- The comparison uses one model, gradient boosting, chosen by the ADR-003 rule. The other models were also trained on the reduced sets (`results/tables/cls_rq1.csv`) but do not enter the verdict.
- The 0.02 tolerance and the 0.01 rule of the learning curve are team conventions, not statistical tests. The leading models differ by less than their fold-to-fold variation.
- The threshold is fixed at 0.5. Results that depend on it (CA, Precision, Recall, Specificity, NPV, F1, GPS) would change with another threshold; AUC would not.
- Categorical survey codes are used as numbers, not as separate categories. This may disadvantage distance-based models such as kNN.
- No hyperparameters were tuned, so every model may perform somewhat better with tuning. The comparison is fair because all models and all sets were treated the same way.
- The selected features are associations found in this file. Several are parent-reported and close in meaning to the flourishing items. Survey weights were not used, so the results describe the children in the file, not the population of the United States.
