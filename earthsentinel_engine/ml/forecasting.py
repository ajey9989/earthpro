"""Small time-series forecasting: baselines compared by rolling-origin backtest."""
from __future__ import annotations

import numpy as np

from .metrics import mae, rmse

VERSION = "forecast-baselines-1.0"


def _last_value(y: np.ndarray, h: int) -> np.ndarray:
    return np.repeat(y[-1], h)


def _mean(y: np.ndarray, h: int) -> np.ndarray:
    return np.repeat(y.mean(), h)


def _linear_trend(y: np.ndarray, h: int) -> np.ndarray:
    slope, intercept = np.polyfit(np.arange(len(y)), y, 1)
    return intercept + slope * np.arange(len(y), len(y) + h)


MODELS = {"last_value": _last_value, "historical_mean": _mean, "linear_trend": _linear_trend}


def forecast(values: list[float], horizon: int = 1, min_train: int = 4) -> dict:
    """Pick the model with the lowest backtest MAE and attach an empirical interval."""
    y = np.asarray(values, float)
    if len(y) < min_train + 1 + horizon or not np.isfinite(y).all():
        return {"status": "insufficient_data",
                "reason": f"need at least {min_train + 1 + horizon} complete observations"}
    scores, residuals = {}, {}
    for name, model in MODELS.items():
        truth, pred = [], []
        for origin in range(min_train, len(y) - horizon + 1):
            pred.append(model(y[:origin], horizon)[-1])
            truth.append(y[origin + horizon - 1])
        scores[name] = {"mae": round(mae(truth, pred), 4), "rmse": round(rmse(truth, pred), 4),
                        "folds": len(truth)}
        residuals[name] = np.abs(np.asarray(truth) - np.asarray(pred))
    best = min(scores, key=lambda n: scores[n]["mae"])
    predictions = MODELS[best](y, horizon)
    half = float(np.quantile(residuals[best], 0.8))
    return {
        "status": "ok", "model": best, "model_version": VERSION, "horizon_steps": horizon,
        "predictions": [round(float(v), 4) for v in predictions],
        "interval_80": [[round(float(v) - half, 4), round(float(v) + half, 4)]
                        for v in predictions],
        "evaluation": scores,
        "assumptions": ["Evenly spaced comparable observations.",
                        "No structural break; external drivers are not modelled.",
                        "The interval is the 80th percentile of past backtest errors."],
    }
