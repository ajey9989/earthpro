"""Raster masks to WGS84 polygons with areas."""
from __future__ import annotations

import numpy as np
from rasterio.features import shapes
from shapely.geometry import mapping, shape

from .geometry import reproject
from .raster import Grid


def mask_to_features(mask: np.ndarray, grid: Grid, min_area_ha: float = 0.5,
                     max_features: int = 500, properties: dict | None = None) -> list[dict]:
    """Largest-first GeoJSON features for connected True regions (8-connectivity)."""
    found = []
    for geom, value in shapes(mask.astype("uint8"), mask=mask.astype(bool),
                              transform=grid.transform, connectivity=8):
        if value != 1:
            continue
        projected = shape(geom)
        area = projected.area / 10_000
        if area >= min_area_ha:
            found.append((area, projected))
    found.sort(key=lambda item: -item[0])
    return [{
        "type": "Feature",
        "geometry": mapping(reproject(p, grid.epsg, 4326)),
        "properties": {"area_ha": round(a, 2), **(properties or {})},
    } for a, p in found[:max_features]]
