"""Terrain-screened potential inundation. Not a flood warning product."""
from __future__ import annotations

import numpy as np

from ..geospatial.raster import Grid
from ..geospatial.vectorize import mask_to_features

VERSION = "flood-optical-1.0"


def analyse(water_gain: np.ndarray, slope: np.ndarray | None, grid: Grid,
            rainfall_anomaly_percent: float | None = None,
            max_slope_deg: float = 5.0, min_area_ha: float = 0.5) -> dict:
    """Water beyond the seasonal permanent extent, excluding steep terrain."""
    candidates = water_gain.copy()
    removed = 0
    if slope is not None:
        steep = np.nan_to_num(slope, nan=0.0) > max_slope_deg
        removed = int((candidates & steep).sum())
        candidates &= ~steep
    px = grid.pixel_area_ha
    limitations = [
        "Optical imagery cannot see through cloud, so peak flooding is often missed; "
        "radar (Sentinel-1) processing is not implemented.",
        "Irrigated paddy and reservoir operation can look like inundation.",
        "This is not an official flood warning.",
    ]
    if slope is None:
        limitations.append("Terrain screening was unavailable.")
    return {
        "status": "ok",
        "metrics": {
            "potential_inundation_ha": round(float(candidates.sum()) * px, 2),
            "removed_on_steep_terrain_ha": round(removed * px, 2),
            "rainfall_anomaly_percent": rainfall_anomaly_percent,
        },
        "features": mask_to_features(candidates, grid, min_area_ha,
                                     properties={"kind": "potential_inundation"}),
        "parameters": {"max_slope_deg": max_slope_deg, "version": VERSION},
        "limitations": limitations,
    }
