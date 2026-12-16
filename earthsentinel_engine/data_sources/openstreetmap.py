"""OpenStreetMap roads, buildings and waterways through the public Overpass API."""
from __future__ import annotations

from datetime import date

from shapely.geometry import shape

from .base import DataSourceAdapter, Observation, SourceInfo

URL = "https://overpass-api.de/api/interpreter"


class OSMAdapter(DataSourceAdapter):
    info = SourceInfo(
        key="openstreetmap",
        name="OpenStreetMap (Overpass API)",
        url="https://www.openstreetmap.org/",
        licence="ODbL 1.0",
        attribution="(c) OpenStreetMap contributors",
        limitations="Volunteer-mapped: coverage is incomplete and reflects the present "
                    "map, not the analysis period. The public server is often busy.",
    )

    def search(self, geometry: dict, start: date | None = None,
               end: date | None = None) -> list[Observation]:
        minx, miny, maxx, maxy = shape(geometry).bounds
        bbox = f"{miny},{minx},{maxy},{maxx}"
        query = (f"[out:json][timeout:60];("
                 f'way["highway"]({bbox});way["building"]({bbox});way["waterway"]({bbox});'
                 f");out tags geom 20000;")
        data = self.request("POST", URL, data={"data": query}).json()
        out = []
        for el in data.get("elements", []):
            coords = [[p["lon"], p["lat"]] for p in el.get("geometry", [])]
            tags = el.get("tags", {})
            kind = next((k for k in ("highway", "building", "waterway") if k in tags), None)
            if len(coords) < 2 or not kind:
                continue
            closed = kind == "building" and len(coords) >= 4 and coords[0] == coords[-1]
            out.append(Observation(
                source=self.info.key, external_id=f"way/{el['id']}",
                observation_type=kind, observed_at=date.today().isoformat(),
                geometry={"type": "Polygon", "coordinates": [coords]} if closed
                else {"type": "LineString", "coordinates": coords},
                measurements={"value": tags.get(kind), "name": tags.get("name")},
                licence=self.info.licence,
            ))
        return out
