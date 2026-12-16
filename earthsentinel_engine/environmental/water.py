"""Surface-water mapping and change against a multi-year seasonal baseline."""
from __future__ import annotations

import numpy as np

from ..geospatial.raster import Grid
from ..geospatial.vectorize import mask_to_features

VERSION = "water-mndwi-1.0"


def water_mask(mndwi: np.ndarray, threshold: float = 0.0) -> np.ndarray:
    return np.isfinite(mndwi) & (mndwi > threshold)


def permanent_water(baselines: list[np.ndarray], threshold: float = 0.0):
    """(permanent mask, observed mask): water in the majority of observed baseline years."""
    stack = np.stack(baselines)
    observed = np.isfinite(stack).sum(axis=0)
    wet = np.stack([water_mask(b, threshold) for b in baselines]).sum(axis=0)
    return (observed > 0) & (wet * 2 > observed), observed > 0


def analyse(current: np.ndarray, baselines: list[np.ndarray], grid: Grid, inside: np.ndarray,
            threshold: float = 0.0, min_area_ha: float = 0.5) -> dict:
    if not baselines:
        return {"status": "insufficient_data", "reason": "no baseline imagery"}
    permanent, seen = permanent_water(baselines, threshold)
    comparable = inside & seen & np.isfinite(current)
    if not comparable.any():
        return {"status": "insufficient_data", "reason": "no cloud-free overlap with baseline"}
    now = water_mask(current, threshold) & comparable
    before = permanent & comparable
    gain, loss = now & ~before, before & ~now
    px = grid.pixel_area_ha
    before_ha, now_ha = float(before.sum()) * px, float(now.sum()) * px
    return {
        "status": "ok",
        "metrics": {
            "current_water_ha": round(now_ha, 2),
            "baseline_water_ha": round(before_ha, 2),
            "water_change_percent": round((now_ha - before_ha) / before_ha * 100, 2)
            if before_ha else None,
            "gain_area_ha": round(float(gain.sum()) * px, 2),
            "loss_area_ha": round(float(loss.sum()) * px, 2),
            "comparable_fraction": round(float(comparable.sum()) / max(1, int(inside.sum())), 4),
        },
        "features": mask_to_features(gain, grid, min_area_ha, properties={"kind": "water_gain"})
        + mask_to_features(loss, grid, min_area_ha, properties={"kind": "water_loss"}),
        "gain_mask": gain,
        "parameters": {"mndwi_threshold": threshold, "min_area_ha": min_area_ha,
                       "version": VERSION},
        "limitations": ["The MNDWI threshold has not been locally validated.",
                        "Narrow channels below 30 m and water under canopy are missed.",
                        "Terrain or cloud shadow can be mistaken for water."],
    }
