"""What-if scenarios. Outputs are hypothetical and always labelled as such."""
from __future__ import annotations

import numpy as np
from scipy import ndimage

from .environmental import habitat
from .geospatial.raster import Grid

VERSION = "simulation-1.0"


def patch_loss(ndvi: np.ndarray, grid: Grid, inside: np.ndarray, remove_patches: int = 1,
               ndvi_threshold: float = 0.6) -> dict:
    """Remove the N largest habitat patches and recompute connectivity."""
    mask = inside & (np.nan_to_num(ndvi, nan=-1.0) >= ndvi_threshold)
    labels, kept = habitat.patches(mask, grid)

    def summary(selection):
        graph = habitat.connectivity_graph(labels, selection, grid)
        return {"patch_count": len(selection),
                "habitat_area_ha": round(sum(a for _, a in selection), 2),
                "connectivity_index": round(habitat.connectivity_index(graph), 4)}

    return {"kind": "SIMULATION", "scenario": "habitat_patch_loss",
            "assumptions": {"removed_largest_patches": remove_patches, "version": VERSION},
            "before": summary(kept), "after": summary(kept[remove_patches:])}


def water_expansion(water: np.ndarray, grid: Grid, inside: np.ndarray,
                    distance_m: float = 100.0) -> dict:
    """Buffer current water by a distance. A geometric what-if, not a hydraulic model."""
    px = grid.pixel_area_ha
    grown = water
    if water.any():
        grown = (ndimage.distance_transform_edt(~water) * grid.resolution <= distance_m) & inside
    return {"kind": "SIMULATION", "scenario": "water_expansion",
            "assumptions": {"buffer_m": distance_m, "ignores_terrain": True, "version": VERSION},
            "before": {"water_ha": round(float(water.sum()) * px, 2)},
            "after": {"water_ha": round(float(grown.sum()) * px, 2)}}
