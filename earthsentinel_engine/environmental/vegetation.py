"""Seasonal NDVI anomaly detection."""
from __future__ import annotations

import warnings

import numpy as np

from ..geospatial.raster import Grid
from ..geospatial.vectorize import mask_to_features

VERSION = "veg-zscore-1.1"
EPSILON = 1e-6
STD_FLOOR = 0.05  # few baseline years make raw std unreliable


def analyse(current: np.ndarray, baselines: list[np.ndarray], grid: Grid, inside: np.ndarray,
            z_threshold: float = -2.0, drop_threshold: float = -0.15,
            vegetation_threshold: float = 0.4, min_area_ha: float = 1.0,
            water: np.ndarray | None = None) -> dict:
    """Pixel z-score of current NDVI against the same season in previous years.

    A pixel is anomalous only when it was vegetated in the baseline, fell by at least
    `drop_threshold`, and is `z_threshold` standard deviations below the seasonal mean.
    """
    total = max(1, int(inside.sum()))
    if len(baselines) < 2:
        return {"status": "insufficient_data",
                "reason": "need at least two baseline years with imagery"}
    stack = np.stack(baselines)
    count = np.isfinite(stack).sum(axis=0)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        mean = np.nanmean(stack, axis=0)
        std = np.nanstd(stack, axis=0)
    comparable = inside & (count >= 2) & np.isfinite(current)
    if not comparable.any():
        return {"status": "insufficient_data", "reason": "no cloud-free overlap with baseline"}
    delta = current - mean
    z = delta / (np.maximum(std, STD_FLOOR) + EPSILON)
    vegetated = comparable & (mean >= vegetation_threshold)
    decline = vegetated & (z <= z_threshold) & (delta <= drop_threshold)
    # New water also lowers NDVI. It is reported separately so that flooding is never
    # counted as vegetation stress or clearing.
    under_water = decline & water if water is not None else np.zeros_like(decline)
    decline = decline & ~under_water
    gain = comparable & (z >= -z_threshold) & (delta >= -drop_threshold)
    px = grid.pixel_area_ha
    features = mask_to_features(decline, grid, min_area_ha,
                                properties={"kind": "vegetation_decline"})
    return {
        "status": "ok",
        "metrics": {
            "current_mean_ndvi": round(float(np.mean(current[comparable])), 4),
            "baseline_mean_ndvi": round(float(np.mean(mean[comparable])), 4),
            "mean_ndvi_change": round(float(np.mean(delta[comparable])), 4),
            "baseline_vegetated_ha": round(float(vegetated.sum()) * px, 2),
            "decline_area_ha": round(float(decline.sum()) * px, 2),
            "mapped_decline_area_ha": round(sum(f["properties"]["area_ha"] for f in features), 2),
            "vegetation_now_water_ha": round(float(under_water.sum()) * px, 2),
            "gain_area_ha": round(float(gain.sum()) * px, 2),
            "comparable_fraction": round(float(comparable.sum()) / total, 4),
            "baseline_years": len(baselines),
        },
        "features": features,
        "parameters": {"z_threshold": z_threshold, "drop_threshold": drop_threshold,
                       "vegetation_threshold": vegetation_threshold, "std_floor": STD_FLOOR,
                       "min_area_ha": min_area_ha, "version": VERSION},
        "limitations": ["NDVI decline is not by itself deforestation: harvest, phenology "
                        "shifts, fire, drought or residual cloud can cause it.",
                        "Vegetated land now classed as water is excluded from decline.",
                        f"Baseline uses only {len(baselines)} years."],
    }
