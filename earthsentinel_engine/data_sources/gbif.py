"""GBIF occurrence records, with coordinates generalised to protect sensitive species."""
from __future__ import annotations

from datetime import date

from shapely.geometry import shape
from shapely.geometry.polygon import orient

from .base import DataSourceAdapter, Observation, SourceInfo

URL = "https://api.gbif.org/v1/occurrence/search"
THREATENED = {"VU", "EN", "CR", "EW", "EX"}


def generalise(lon: float, lat: float, threatened: bool) -> tuple[float, float]:
    """Snap to a coarse grid: ~1 km normally, ~11 km for threatened species."""
    step = 0.1 if threatened else 0.01
    return round(round(lon / step) * step, 4), round(round(lat / step) * step, 4)


class GBIFAdapter(DataSourceAdapter):
    info = SourceInfo(
        key="gbif",
        name="Global Biodiversity Information Facility",
        url="https://www.gbif.org/",
        licence="Per record: CC0, CC BY or CC BY-NC (stored with each record)",
        attribution="GBIF.org occurrence search; cite contributing datasets",
        limitations="Opportunistic records with strong observer bias. Absence of records "
                    "is not evidence that a species is absent.",
    )

    def search(self, geometry: dict, start: date, end: date,
               max_records: int = 900) -> list[Observation]:
        polygon = orient(shape(geometry).simplify(0.001), sign=1.0)  # GBIF requires CCW
        out: list[Observation] = []
        offset = 0
        while offset < max_records:
            page = self.request("GET", URL, params={
                "geometry": polygon.wkt, "hasCoordinate": "true",
                "eventDate": f"{start.isoformat()},{end.isoformat()}",
                "limit": 300, "offset": offset,
            }).json()
            for r in page.get("results", []):
                category = r.get("iucnRedListCategory")
                sensitive = category in THREATENED
                lon, lat = generalise(r["decimalLongitude"], r["decimalLatitude"], sensitive)
                out.append(Observation(
                    source=self.info.key, external_id=str(r["key"]),
                    observation_type="species_occurrence",
                    observed_at=(r.get("eventDate") or f"{r.get('year', start.year)}-01-01")[:10],
                    geometry={"type": "Point", "coordinates": [lon, lat]},
                    measurements={"species": r.get("species"), "class": r.get("class"),
                                  "iucn_category": category, "sensitive": sensitive},
                    licence=r.get("license") or "unspecified",
                    provider_metadata={"dataset_key": r.get("datasetKey")},
                    processing_metadata={"coordinates_generalised": True},
                ))
            offset += 300
            if page.get("endOfRecords", True):
                break
        return out
