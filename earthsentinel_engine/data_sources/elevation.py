"""Copernicus DEM GLO-30 tiles from the AWS open-data bucket."""
from __future__ import annotations

import math
from datetime import date

from shapely.geometry import box, mapping, shape

from .base import DataSourceAdapter, Observation, SourceInfo

BUCKET = "https://copernicus-dem-30m.s3.amazonaws.com"


def tile_name(lat: int, lon: int) -> str:
    ns, ew = ("N" if lat >= 0 else "S"), ("E" if lon >= 0 else "W")
    return f"Copernicus_DSM_COG_10_{ns}{abs(lat):02d}_00_{ew}{abs(lon):03d}_00_DEM"


class ElevationAdapter(DataSourceAdapter):
    info = SourceInfo(
        key="copernicus_dem",
        name="Copernicus DEM GLO-30",
        url="https://registry.opendata.aws/copernicus-dem/",
        licence="Copernicus DEM free-of-charge licence",
        attribution="(c) DLR e.V. 2010-2014 and (c) Airbus Defence and Space GmbH "
                    "2014-2018 provided under COPERNICUS by the European Union and ESA",
        limitations="Surface model (includes canopy and buildings), so slope under forest "
                    "is approximate.",
    )

    def search(self, geometry: dict, start: date | None = None,
               end: date | None = None) -> list[Observation]:
        minx, miny, maxx, maxy = shape(geometry).bounds
        out = []
        for lat in range(math.floor(miny), math.floor(maxy) + 1):
            for lon in range(math.floor(minx), math.floor(maxx) + 1):
                name = tile_name(lat, lon)
                out.append(Observation(
                    source=self.info.key, external_id=name, observation_type="elevation_tile",
                    observed_at="2015-01-01", geometry=mapping(box(lon, lat, lon + 1, lat + 1)),
                    assets={"elevation": f"{BUCKET}/{name}/{name}.tif"},
                    licence=self.info.licence,
                ))
        return out
