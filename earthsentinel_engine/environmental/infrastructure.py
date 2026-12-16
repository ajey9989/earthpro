"""Mapped infrastructure near detected change polygons."""
from __future__ import annotations

from shapely.geometry import shape
from shapely.ops import unary_union

from ..data_sources.base import Observation
from ..geospatial.geometry import reproject

VERSION = "exposure-1.0"


def analyse(osm: list[Observation], changes: list[dict], utm_epsg: int,
            buffer_m: float = 100.0) -> dict:
    if not osm:
        return {"status": "insufficient_data", "reason": "no mapped features available"}
    zone = None
    if changes:
        zone = unary_union([reproject(shape(f["geometry"]), 4326, utm_epsg)
                            for f in changes]).buffer(buffer_m)
    road_m = exposed_road_m = 0.0
    buildings = exposed_buildings = 0
    for obs in osm:
        geom = reproject(shape(obs.geometry), 4326, utm_epsg)
        if obs.observation_type == "highway":
            road_m += geom.length
            if zone is not None:
                exposed_road_m += geom.intersection(zone).length
        elif obs.observation_type == "building":
            buildings += 1
            exposed_buildings += int(zone is not None and geom.intersects(zone))
    return {
        "status": "ok",
        "metrics": {
            "road_km": round(road_m / 1000, 2),
            "road_km_near_change": round(exposed_road_m / 1000, 2),
            "building_count": buildings,
            "buildings_near_change": exposed_buildings,
            "buffer_m": buffer_m,
        },
        "parameters": {"version": VERSION},
        "limitations": ["OpenStreetMap coverage is incomplete and current-day.",
                        "Proximity does not establish cause or damage."],
    }
