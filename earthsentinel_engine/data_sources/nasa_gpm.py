"""NASA GPM IMERG daily granule discovery via CMR.

Discovery is anonymous. Downloading granules needs an Earthdata bearer token, so this
adapter only records granule metadata; rainfall analysis uses NASA POWER.
"""
from __future__ import annotations

from datetime import date

from shapely.geometry import shape

from .base import DataSourceAdapter, Observation, SourceInfo

CMR = "https://cmr.earthdata.nasa.gov/search/granules.json"


class GPMAdapter(DataSourceAdapter):
    info = SourceInfo(
        key="nasa_gpm",
        name="NASA GPM IMERG daily",
        url="https://gpm.nasa.gov/",
        licence="NASA open data",
        attribution="NASA GES DISC, GPM IMERG",
        limitations="~0.1 degree grid; only granule metadata is ingested.",
        requires_credentials="EARTHDATA_TOKEN (download only)",
    )

    def search(self, geometry: dict, start: date, end: date) -> list[Observation]:
        bounds = ",".join(f"{v:.4f}" for v in shape(geometry).bounds)
        data = self.request("GET", CMR, params={
            "short_name": "GPM_3IMERGDF", "version": "07", "bounding_box": bounds,
            "temporal": f"{start.isoformat()}T00:00:00Z,{end.isoformat()}T23:59:59Z",
            "page_size": 200,
        }).json()
        return [Observation(
            source=self.info.key, external_id=e["id"], observation_type="rainfall_granule",
            observed_at=e["time_start"], geometry=geometry,
            assets={"download": e["links"][0]["href"]} if e.get("links") else {},
            licence=self.info.licence,
        ) for e in data["feed"]["entry"]]
