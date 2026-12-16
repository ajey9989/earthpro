"""Global Forest Watch annual tree-cover loss (requires GFW_API_KEY).

Written against the GFW Data API; NOT exercised because no key is available.
"""
from __future__ import annotations

import os
from datetime import date

from .base import DataSourceAdapter, Observation, SourceError, SourceInfo

URL = "https://data-api.globalforestwatch.org/dataset/umd_tree_cover_loss/latest/query/json"


class GFWAdapter(DataSourceAdapter):
    info = SourceInfo(
        key="global_forest_watch",
        name="Global Forest Watch tree-cover loss (Hansen/UMD)",
        url="https://www.globalforestwatch.org/",
        licence="CC BY 4.0",
        attribution="Hansen/UMD/Google/USGS/NASA, via Global Forest Watch",
        limitations="Annual product; loss includes plantation harvest and fire and is not "
                    "equivalent to deforestation.",
        requires_credentials="GFW_API_KEY",
    )

    def search(self, geometry: dict, start: date, end: date) -> list[Observation]:
        key = os.getenv("GFW_API_KEY")
        if not key:
            raise SourceError(self.info.key, "GFW_API_KEY is not configured")
        sql = ("SELECT umd_tree_cover_loss__year, SUM(area__ha) AS area_ha FROM results "
               f"WHERE umd_tree_cover_loss__year >= {start.year:d} "
               f"AND umd_tree_cover_loss__year <= {end.year:d} "
               "GROUP BY umd_tree_cover_loss__year")
        rows = self.request("POST", URL, headers={"x-api-key": key},
                            json={"sql": sql, "geometry": geometry}).json()["data"]
        return [Observation(
            source=self.info.key, external_id=f"loss:{r['umd_tree_cover_loss__year']}",
            observation_type="tree_cover_loss",
            observed_at=f"{r['umd_tree_cover_loss__year']}-12-31", geometry=geometry,
            measurements={"area_ha": r["area_ha"]}, licence=self.info.licence,
        ) for r in rows]
