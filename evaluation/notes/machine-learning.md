# Machine learning

## Bias and variance

A model with high bias is too simple and underfits.
A model with high variance follows noise in the training set and overfits.

## Regularization

L1 regularization pushes some weights to exactly zero, which selects features.
L2 regularization shrinks all weights smoothly.

## Gradient descent

Gradient descent moves weights against the gradient of the loss.
A learning rate that is too large makes training diverge.

## Precision and recall

Precision is the share of predicted positives that are correct.
Recall is the share of actual positives that the model finds.
The F1 score is their harmonic mean.

## Cross-validation

K-fold cross-validation trains k times and tests on a different fold each time.
It gives a steadier estimate than a single split.

## Decision trees and random forests

A decision tree splits data on the feature that reduces impurity most.
A random forest averages many trees trained on bootstrap samples.

## K-means clustering

K-means assigns every point to its nearest centroid and then moves the centroids.
The elbow method helps to choose the number of clusters.
