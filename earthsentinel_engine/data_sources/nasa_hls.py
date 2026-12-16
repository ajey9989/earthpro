"""NASA Harmonized Landsat Sentinel-2 (HLS v2.0), served by Microsoft Planetary Computer.

The mirror exposes Cloud-Optimised GeoTIFFs with anonymous, short-lived SAS tokens, so
no Earthdata account is needed. Mirror ingestion can lag behind LP DAAC.
"""
from __future__ import annotations

import time
from datetime import date
from typing import Any

from .base import DataSourceAdapter, Observation, SourceError, SourceInfo

STAC = "https://planetarycomputer.microsoft.com/api/stac/v1"
TOKEN = "https://planetarycomputer.microsoft.com/api/sas/v1/token"

# Logical band name -> HLS band id per sensor.
BANDS = {
    "hls2-s30": {"green": "B03", "red": "B04", "nir": "B8A", "swir1": "B11", "fmask": "Fmask"},
    "hls2-l30": {"green": "B03", "red": "B04", "nir": "B05", "swir1": "B06", "fmask": "Fmask"},
}


class HLSAdapter(DataSourceAdapter):
    info = SourceInfo(
        key="nasa_hls",
        name="NASA Harmonized Landsat and Sentinel-2 (HLS v2.0)",
        url="https://hls.gsfc.nasa.gov/",
        licence="NASA open data policy; contains modified Copernicus Sentinel data",
        attribution="NASA LP DAAC HLS v2.0; access via Microsoft Planetary Computer",
        limitations="30 m pixels; optical only, so clouds and shadows cause gaps; "
                    "residual sensor differences remain after harmonisation.",
    )
    collections: tuple[str, ...] = ("hls2-s30", "hls2-l30")

    def __init__(self, *args: Any, **kwargs: Any):
        super().__init__(*args, **kwargs)
        self._tokens: dict[str, tuple[float, str]] = {}

    def search(self, geometry: dict, start: date, end: date, limit: int = 250,
               max_cloud: float = 80.0) -> list[Observation]:
        body: dict[str, Any] = {
            "collections": list(self.collections),
            "intersects": geometry,
            "datetime": f"{start.isoformat()}T00:00:00Z/{end.isoformat()}T23:59:59Z",
            "limit": min(limit, 250),
            "query": {"eo:cloud_cover": {"lte": max_cloud}},
        }
        features = self.request("POST", f"{STAC}/search", json=body).json().get("features", [])
        return [obs for f in features if (obs := self._normalise(f))]

    def _normalise(self, feature: dict) -> Observation | None:
        collection = feature["collection"]
        wanted = BANDS.get(collection)
        assets = feature.get("assets", {})
        if not wanted or any(band not in assets for band in wanted.values()):
            return None
        props = feature["properties"]
        return Observation(
            source=self.info.key,
            external_id=feature["id"],
            observation_type="satellite_scene",
            observed_at=props["datetime"],
            geometry=feature["geometry"],
            measurements={"cloud_cover_percent": props.get("eo:cloud_cover")},
            assets={name: assets[band]["href"] for name, band in wanted.items()},
            licence=self.info.licence,
            provider_metadata={"collection": collection, "platform": props.get("platform")},
        )

    def sign(self, href: str, collection: str) -> str:
        """Append a cached SAS token to an asset URL."""
        expiry, token = self._tokens.get(collection, (0.0, ""))
        if time.time() > expiry:
            data = self.request("GET", f"{TOKEN}/{collection}").json()
            if "token" not in data:
                raise SourceError(self.info.key, "token endpoint returned no token", True)
            token = data["token"]
            self._tokens[collection] = (time.time() + 1800, token)
        return f"{href}?{token}"
