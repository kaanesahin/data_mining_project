# Abstract

This study investigates whether reduced feature subsets can achieve classification and clustering results comparable to the full feature set for child flourishing. The dataset, derived from the 2023 National Survey of Children's Health (NSCH), contains 32,934 child records and 132 eligible features. Mutual Information, L1-penalized Logistic Regression, and Random Forest feature importance were used to select subsets of 10, 25, 50, and 100 features.

Classification was evaluated using stratified five-fold cross-validation. Gradient Boosting achieved the highest mean AUC of 0.854, with an F1-score of 0.818 and a classification accuracy of 0.779. Comparable performance was obtained with 10 features using L1 and Random Forest selection and 25 features using Mutual Information.

Clustering analysis using K-Means, Ward clustering, and Gaussian Mixture Models identified two groups for each algorithm. Ward achieved the highest Silhouette score of 0.387, while K-Means demonstrated more consistent agreement across reduced feature sets.

Feature selection stability was evaluated using Jaccard similarity and random-selection and shuffled-label references, identifying three common features at k = 10 and eight at k = 25. Additional sampling experiments showed that class balancing improved specificity without increasing AUC, while 2,500 to 5,000 training records achieved near-full performance under the predefined learning curve criterion.

Overall, the findings indicate that feature selection can substantially reduce dimensionality while preserving useful predictive performance and clustering information, although clustering comparability depends on the algorithm and selected features.

**Keywords:** Child flourishing, data mining, feature selection, classification, clustering, feature stability, sampling.
