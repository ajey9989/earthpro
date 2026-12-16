"""Evaluation metrics for classification, segmentation and regression."""
from __future__ import annotations

import numpy as np


def confusion_binary(truth: np.ndarray, pred: np.ndarray) -> dict[str, int]:
    t, p = np.asarray(truth, bool).ravel(), np.asarray(pred, bool).ravel()
    if t.shape != p.shape:
        raise ValueError("truth and prediction differ in size")
    return {"tp": int((t & p).sum()), "fp": int((~t & p).sum()),
            "fn": int((t & ~p).sum()), "tn": int((~t & ~p).sum())}


def binary_scores(truth: np.ndarray, pred: np.ndarray) -> dict:
    c = confusion_binary(truth, pred)
    tp, fp, fn = c["tp"], c["fp"], c["fn"]

    def ratio(a: int, b: int) -> float | None:
        return round(a / b, 4) if b else None

    return {"precision": ratio(tp, tp + fp), "recall": ratio(tp, tp + fn),
            "f1": ratio(2 * tp, 2 * tp + fp + fn), "iou": ratio(tp, tp + fp + fn),
            "dice": ratio(2 * tp, 2 * tp + fp + fn), **c}


def mae(truth, pred) -> float:
    return float(np.mean(np.abs(np.asarray(truth) - np.asarray(pred))))


def rmse(truth, pred) -> float:
    return float(np.sqrt(np.mean((np.asarray(truth) - np.asarray(pred)) ** 2)))
