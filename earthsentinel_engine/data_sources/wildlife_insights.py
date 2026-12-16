"""Wildlife Insights has no anonymous public query API.

A researcher obtains a CSV export under the project's terms and imports it here.
Camera-trap locations are always treated as sensitive.
"""
from __future__ import annotations

import csv
import io
from datetime import date

from .base import DataSourceAdapter, Observation, SourceError, SourceInfo
from .gbif import generalise


class WildlifeInsightsAdapter(DataSourceAdapter):
    info = SourceInfo(
        key="wildlife_insights",
        name="Wildlife Insights (CSV export)",
        url="https://www.wildlifeinsights.org/",
        licence="Per project (recorded from the export)",
        attribution="Wildlife Insights project owners",
        limitations="Camera traps sample specific points; no movement tracking.",
        requires_credentials="Manual export by an authorised user",
    )

    def search(self, geometry: dict, start: date, end: date) -> list[Observation]:
        raise SourceError(self.info.key, "no public API; import a CSV export instead")

    def parse_export(self, text: str, licence: str) -> list[Observation]:
        """Columns: id, timestamp, latitude, longitude, species."""
        out = []
        for row in csv.DictReader(io.StringIO(text)):
            lon, lat = generalise(float(row["longitude"]), float(row["latitude"]), True)
            out.append(Observation(
                source=self.info.key, external_id=row["id"],
                observation_type="species_occurrence", observed_at=row["timestamp"][:10],
                geometry={"type": "Point", "coordinates": [lon, lat]},
                measurements={"species": row["species"], "sensitive": True},
                licence=licence, processing_metadata={"coordinates_generalised": True},
            ))
        return out
