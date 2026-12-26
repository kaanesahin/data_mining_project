# Appendix

<!-- Table A1-A4 are the appendix labels. If the report numbers appendix tables together with the others, replace them when the sections are merged in Word. -->

## A. Variation between folds

Table A1 gives the standard deviation over the five test folds for every classifier on all 132 features (EXP-BASE-CLS-01). The means are in Table P1 of the Analysis: Classification section.

**Table A1.** Standard deviation over the five test folds, all 132 features. Source: `results/tables/cls_full.csv`.

| Model | CA | Precision | Recall | Specificity | NPV | F1 | GPS | AUC |
|---|---|---|---|---|---|---|---|---|
| Logistic regression | 0.006 | 0.004 | 0.008 | 0.006 | 0.010 | 0.005 | 0.006 | 0.004 |
| LDA | 0.006 | 0.005 | 0.007 | 0.008 | 0.010 | 0.005 | 0.007 | 0.004 |
| Gaussian naive Bayes | 0.005 | 0.004 | 0.006 | 0.008 | 0.009 | 0.004 | 0.006 | 0.006 |
| kNN | 0.004 | 0.004 | 0.005 | 0.011 | 0.008 | 0.003 | 0.006 | 0.001 |
| Decision tree | 0.004 | 0.003 | 0.011 | 0.010 | 0.011 | 0.004 | 0.004 | 0.006 |
| Random forest | 0.007 | 0.005 | 0.008 | 0.008 | 0.011 | 0.006 | 0.007 | 0.003 |
| Extra trees | 0.006 | 0.003 | 0.010 | 0.007 | 0.011 | 0.005 | 0.005 | 0.002 |
| AdaBoost | 0.007 | 0.004 | 0.011 | 0.008 | 0.013 | 0.007 | 0.007 | 0.006 |
| Gradient boosting | 0.008 | 0.006 | 0.010 | 0.011 | 0.013 | 0.007 | 0.008 | 0.005 |
| Histogram gradient boosting | 0.007 | 0.006 | 0.008 | 0.010 | 0.010 | 0.006 | 0.007 | 0.005 |
| MLP | 0.004 | 0.008 | 0.012 | 0.019 | 0.010 | 0.003 | 0.005 | 0.003 |

The variation is small for every model: at most 0.008 for CA and F1 and at most 0.006 for AUC. Specificity and NPV vary most, because they are computed from the smaller, non-flourishing class.

## B. All classifiers on the reduced sets

The RQ1 verdict uses only the best full-set model, gradient boosting. The other ten classifiers were trained on the same reduced sets in the same run (EXP-RQ1-CLS-01). Table A2 shows their mean AUC.

**Table A2.** Mean AUC over the five test folds on the reduced sets, for every classifier. The last column is the AUC on all 132 features (Table P1). Source: `results/tables/cls_rq1.csv`.

| Model | MI 10 | MI 25 | MI 50 | MI 100 | L1 10 | L1 25 | L1 50 | L1 100 | RF 10 | RF 25 | RF 50 | RF 100 | All 132 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Logistic regression | 0.797 | 0.829 | 0.838 | 0.845 | 0.834 | 0.847 | 0.848 | 0.848 | 0.831 | 0.842 | 0.845 | 0.848 | 0.848 |
| LDA | 0.797 | 0.828 | 0.837 | 0.844 | 0.834 | 0.846 | 0.847 | 0.847 | 0.831 | 0.841 | 0.844 | 0.847 | 0.847 |
| Gaussian naive Bayes | 0.791 | 0.800 | 0.797 | 0.763 | 0.825 | 0.832 | 0.823 | 0.774 | 0.819 | 0.828 | 0.819 | 0.796 | 0.756 |
| kNN | 0.782 | 0.812 | 0.812 | 0.811 | 0.821 | 0.825 | 0.818 | 0.812 | 0.817 | 0.817 | 0.816 | 0.813 | 0.809 |
| Decision tree | 0.795 | 0.821 | 0.820 | 0.819 | 0.820 | 0.820 | 0.820 | 0.819 | 0.820 | 0.819 | 0.819 | 0.819 | 0.819 |
| Random forest | 0.779 | 0.802 | 0.813 | 0.839 | 0.809 | 0.834 | 0.844 | 0.845 | 0.807 | 0.833 | 0.840 | 0.845 | 0.845 |
| Extra trees | 0.771 | 0.779 | 0.794 | 0.831 | 0.782 | 0.824 | 0.839 | 0.842 | 0.791 | 0.825 | 0.836 | 0.841 | 0.841 |
| AdaBoost | 0.796 | 0.833 | 0.840 | 0.845 | 0.839 | 0.846 | 0.847 | 0.846 | 0.836 | 0.844 | 0.845 | 0.846 | 0.846 |
| **Gradient boosting** | 0.799 | 0.836 | 0.845 | 0.851 | 0.842 | 0.852 | 0.854 | 0.854 | 0.839 | 0.849 | 0.852 | 0.854 | 0.854 |
| Histogram gradient boosting | 0.798 | 0.835 | 0.843 | 0.850 | 0.841 | 0.850 | 0.852 | 0.852 | 0.837 | 0.847 | 0.850 | 0.852 | 0.852 |
| MLP | 0.798 | 0.833 | 0.841 | 0.843 | 0.838 | 0.850 | 0.850 | 0.847 | 0.837 | 0.846 | 0.847 | 0.847 | 0.845 |

The pattern of the verdict holds for most classifiers. With 10 features from L1 or random forest, nine of the eleven classifiers stay within 0.02 AUC of their own full-set value; the exceptions are random forest and extra trees, which need 25. With 10 features from mutual information, only Gaussian naive Bayes stays within 0.02, and only because its full-set AUC is low. This is a description, not part of the verdict, and it uses AUC only.

Some simpler models gain from fewer features. Gaussian naive Bayes rises from 0.756 on all features to 0.832 with 25 L1 features, and kNN from 0.809 to 0.825. Naive Bayes assumes that the features are independent, and kNN weights all features equally in its distances; many correlated features hurt both.

## C. Selected features

Table A3 lists the consensus sets of 10 features of each technique: the features chosen in at least three of the five training folds, ordered by mean rank. The classifiers themselves used the list of each fold, which differs little from these sets (Extension 1). The 25-feature sets are in `results/tables/consensus_sets.csv`.

**Table A3.** Consensus sets of 10 features, ordered by mean rank. Source: `results/tables/consensus_sets.csv`; descriptions from `data/metadata/data_dictionary.csv`.

| # | Mutual information | L1 logistic regression | Random forest |
|---|---|---|---|
| 1 | `K8Q31` | `bother_23` | `GRADES` |
| 2 | `DiffCare_23` | `ShareIdeas_23` | `K8Q31` |
| 3 | `K8Q32` | `MEDB10ScrQ5_23` | `DiffCare_23` |
| 4 | `bother_23` | `DiffCare_23` | `MEDB10ScrQ5_23` |
| 5 | `MedRiskct_23` | `MakeFriend_23` | `K8Q32` |
| 6 | `MEDB10ScrQ5_23` | `GRADES` | `bother_23` |
| 7 | `CondCnt_23` | `K7Q70_R` | `ScreenTime_23` |
| 8 | `MedRisk2more_23` | `MedRiskct_23` | `MakeFriend_23` |
| 9 | `mhneeds_23` | `K7Q04R_R` | `K7Q70_R` |
| 10 | `RiskCombo_23` | `MEMORYCOND` | `ShareIdeas_23` |

Meaning of the features in Table A3:

| Feature | Description |
|---|---|
| `K8Q31` | How often the parent felt the child is hard to care for, past month (four answers) |
| `DiffCare_23` | Parent felt the child is much harder to care for than most children, past month (two answers, derived from `K8Q31`) |
| `K8Q32` | How often the parent felt the child really bothers them, past month (four answers) |
| `bother_23` | Parent felt the child does things that bother them, past month (derived from `K8Q32`) |
| `MEDB10ScrQ5_23` | Child has a mental, emotional, developmental or behavioral problem (indicator 2.10) |
| `MedRiskct_23` | Number of medical health risks (of 4) |
| `MedRisk2more_23` | Child meets 2 or more of the 4 medical health risks |
| `CondCnt_23` | Number of current health conditions (of 24) |
| `mhneeds_23` | Special health care needs with ongoing emotional, behavioral or developmental issues |
| `RiskCombo_23` | Combination of the medical, social and relational risk domains of the Whole Child Risk Index |
| `ShareIdeas_23` | How well the child shares ideas or talks about things that matter with the parent (indicator 6.6) |
| `MakeFriend_23` | Difficulty making or keeping friends (indicator 2.6) |
| `GRADES` | Grades received in school |
| `K7Q70_R` | Child argues too much |
| `K7Q04R_R` | Times the school contacted the household about problems |
| `MEMORYCOND` | Serious difficulty concentrating, remembering or making decisions |
| `ScreenTime_23` | Time in front of a screen on most weekdays, not counting schoolwork (indicator 6.10) |

Mutual information scores each feature on its own and does not notice redundancy. Its 10-feature set therefore contains pairs that carry nearly the same information: `K8Q31` and `DiffCare_23`, `K8Q32` and `bother_23`, `MedRiskct_23` and `MedRisk2more_23`. This leaves fewer distinct pieces of information in 10 features and is a likely reason why mutual information needs 25 features. L1 logistic regression, which fits all features together, keeps only one feature of each such pair.

## D. Experiment registry

Every official experiment was run once, from committed code, and recorded in `experiments/registry.csv`. Table A4 lists the eight experiments of data version 2.

**Table A4.** Official experiments, in the order they were run. Source: `experiments/registry.csv`.

| Experiment | Content | Commit | Date |
|---|---|---|---|
| EXP-RQ1-SEL-01 | Feature selection: MI, L1, RF × k = 10, 25, 50, 100 × 5 folds | a691f22 | 18 Dec 2026 |
| EXP-BASE-CLU-01 | Clustering on all features: K-Means, Ward, GMM | ebc2826 | 19 Dec 2026 |
| EXP-E1-01 | Extension 1: selection stability | b0ae9c0 | 19 Dec 2026 |
| EXP-RQ1-CLU-01 | Clustering on the 12 consensus sets | 1613d48 | 19 Dec 2026 |
| EXP-BASE-CLS-01 | Classification on all features: 11 models + Dummy | a8da7d1 | 19 Dec 2026 |
| EXP-RQ1-CLS-01 | Classification on the reduced sets | b71826a | 19 Dec 2026 |
| EXP-BASE-CLS-02 | Sampling: class balance (undersampling) | b369e89 | 19 Dec 2026 |
| EXP-BASE-CLS-03 | Sampling: learning curve | 4f54fab | 19 Dec 2026 |

All eight runs started from a clean working tree and finished with the status "done". Each row also stores the SHA256 checksums of the data file, the folds and the configuration files, the seed (42) and the software versions (Python 3.11.9, scikit-learn 1.9.1, pandas 3.1.2). The README of the repository explains how to reproduce every result with `python -m scripts.run_all`.
