"""Random-forest land-cover classifier with spatially separated evaluation.

No trained model ships: there is no labelled dataset for any study area. Supply labelled
samples; the report compares the forest against a majority-class baseline.
"""
from __future__ import annotations

from collections import Counter

import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, confusion_matrix, f1_score
from sklearn.model_selection import GroupKFold

VERSION = "rf-landcover-1.0"


def spatial_blocks(xy: np.ndarray, block_size_m: float = 1000.0) -> np.ndarray:
    cells = np.floor(np.asarray(xy) / block_size_m).astype(int)
    _, groups = np.unique(cells, axis=0, return_inverse=True)
    return groups.ravel()


def train_and_evaluate(features: np.ndarray, labels: np.ndarray, xy: np.ndarray,
                       folds: int = 5, block_size_m: float = 1000.0):
    """Cross-validate on whole spatial blocks, then fit on all samples."""
    groups = spatial_blocks(xy, block_size_m)
    folds = min(folds, len(np.unique(groups)))
    if folds < 2:
        raise ValueError("samples must span at least two spatial blocks")

    def forest():
        return RandomForestClassifier(n_estimators=200, min_samples_leaf=3, random_state=42)

    truth, predicted, baseline = [], [], []
    for train, test in GroupKFold(folds).split(features, labels, groups):
        model = forest().fit(features[train], labels[train])
        majority = Counter(labels[train]).most_common(1)[0][0]
        truth.extend(labels[test])
        predicted.extend(model.predict(features[test]))
        baseline.extend([majority] * len(test))
    classes = sorted(set(labels.tolist()))

    def score(p):
        return {"accuracy": round(float(accuracy_score(truth, p)), 4),
                "macro_f1": round(float(f1_score(truth, p, average="macro")), 4)}

    report = {"version": VERSION, "folds": folds, "block_size_m": block_size_m,
              "samples": len(labels), "classes": classes,
              "random_forest": score(predicted), "majority_baseline": score(baseline),
              "confusion_matrix": confusion_matrix(truth, predicted, labels=classes).tolist()}
    return forest().fit(features, labels), report
