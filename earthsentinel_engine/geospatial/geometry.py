"""GeoJSON validation and geodesic measurements."""
from __future__ import annotations

import math
from typing import Any

from pyproj import CRS, Geod, Transformer
from shapely.geometry import mapping, shape
from shapely.ops import transform
from shapely.validation import explain_validity

GEOD = Geod(ellps="WGS84")
MAX_VERTICES = 2000


class GeometryError(ValueError):
    pass


def geodesic_area_ha(geom) -> float:
    return abs(GEOD.geometry_area_perimeter(geom)[0]) / 10_000


def utm_crs(lon: float, lat: float) -> CRS:
    zone = int((lon + 180) // 6) % 60 + 1
    return CRS.from_epsg((32600 if lat >= 0 else 32700) + zone)


def reproject(geom, src: Any, dst: Any):
    t = Transformer.from_crs(src, dst, always_xy=True)
    return transform(t.transform, geom)


def validate_region(geojson: Any, max_area_km2: float = 2500.0,
                    min_area_ha: float = 1.0) -> dict[str, Any]:
    """Validate a GeoJSON Polygon (or Feature wrapping one) and return metadata."""
    if isinstance(geojson, dict) and geojson.get("type") == "Feature":
        geojson = geojson.get("geometry")
    if not isinstance(geojson, dict) or geojson.get("type") != "Polygon":
        raise GeometryError("geometry must be a GeoJSON Polygon")
    rings = geojson.get("coordinates")
    if not isinstance(rings, (list, tuple)) or not rings:
        raise GeometryError("polygon has no coordinate rings")
    total = 0
    for ring in rings:
        if not isinstance(ring, (list, tuple)) or len(ring) < 4:
            raise GeometryError("each ring needs at least 4 positions")
        total += len(ring)
        for pos in ring:
            if (not isinstance(pos, (list, tuple)) or len(pos) < 2 or
                    not all(isinstance(v, (int, float)) and math.isfinite(v) for v in pos[:2])):
                raise GeometryError("positions must be finite [longitude, latitude] pairs")
            if not (-180 <= pos[0] <= 180 and -90 <= pos[1] <= 90):
                raise GeometryError("coordinate out of range; expected [longitude, latitude]")
        if list(ring[0][:2]) != list(ring[-1][:2]):
            raise GeometryError("rings must be closed (first position equals last)")
    if total > MAX_VERTICES:
        raise GeometryError(f"polygon exceeds {MAX_VERTICES} vertices")

    geom = shape({"type": "Polygon", "coordinates": [[p[:2] for p in r] for r in rings]})
    if not geom.is_valid:
        raise GeometryError(f"invalid polygon: {explain_validity(geom)}")
    minx, _, maxx, _ = geom.bounds
    if maxx - minx > 180:
        raise GeometryError("antimeridian-crossing polygons are not supported")
    area = geodesic_area_ha(geom)
    if area < min_area_ha:
        raise GeometryError(f"region is smaller than {min_area_ha} ha")
    if area > max_area_km2 * 100:
        raise GeometryError(f"region exceeds the {max_area_km2:g} km2 limit")
    centroid = geom.centroid
    return {
        "geometry": mapping(geom),
        "area_ha": round(area, 2),
        "centroid": [round(centroid.x, 6), round(centroid.y, 6)],
        "bbox": [round(v, 6) for v in geom.bounds],
        "utm_epsg": utm_crs(centroid.x, centroid.y).to_epsg(),
        "vertex_count": total,
    }
