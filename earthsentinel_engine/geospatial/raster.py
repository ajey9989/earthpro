"""Common analysis grid and windowed COG reads.

Every raster is warped onto one UTM grid per region, so different dates and sensors are
pixel-aligned before any comparison.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np
import rasterio
from affine import Affine
from rasterio.crs import CRS
from rasterio.enums import Resampling
from rasterio.features import geometry_mask
from rasterio.vrt import WarpedVRT
from shapely.geometry import mapping, shape

from .geometry import reproject, utm_crs

MAX_PIXELS = 4_000_000
GDAL_ENV = {
    "GDAL_DISABLE_READDIR_ON_OPEN": "EMPTY_DIR",
    "GDAL_HTTP_MAX_RETRY": "4",
    "GDAL_HTTP_RETRY_DELAY": "2",
    "GDAL_HTTP_TIMEOUT": "60",
    "VSI_CACHE": "TRUE",
}


@dataclass(frozen=True)
class Grid:
    epsg: int
    transform: Affine
    width: int
    height: int

    @property
    def shape(self) -> tuple[int, int]:
        return self.height, self.width

    @property
    def resolution(self) -> float:
        return self.transform.a

    @property
    def pixel_area_ha(self) -> float:
        return self.resolution**2 / 10_000

    @classmethod
    def for_geometry(cls, geometry: dict, resolution: float = 30.0) -> Grid:
        """Grid covering the geometry; coarsens automatically for very large regions."""
        geom = shape(geometry)
        c = geom.centroid
        crs = utm_crs(c.x, c.y)
        minx, miny, maxx, maxy = reproject(geom, 4326, crs).bounds
        estimate = (maxx - minx) * (maxy - miny) / resolution**2
        if estimate > MAX_PIXELS:
            resolution = math.ceil(resolution * math.sqrt(estimate / MAX_PIXELS))
        minx = math.floor(minx / resolution) * resolution
        maxy = math.ceil(maxy / resolution) * resolution
        width = max(1, math.ceil((maxx - minx) / resolution))
        height = max(1, math.ceil((maxy - miny) / resolution))
        return cls(crs.to_epsg(), Affine(resolution, 0, minx, 0, -resolution, maxy),
                   width, height)

    def inside_mask(self, geometry: dict) -> np.ndarray:
        """True for pixels whose centre lies inside the geometry."""
        projected = reproject(shape(geometry), 4326, self.epsg)
        return geometry_mask([mapping(projected)], out_shape=self.shape,
                             transform=self.transform, invert=True)


def read_to_grid(url: str, grid: Grid, resampling: Resampling = Resampling.bilinear,
                 fill: float | None = None) -> np.ndarray:
    """Read band 1 of a (remote) raster warped onto the grid. Missing pixels are NaN."""
    with rasterio.Env(**GDAL_ENV), rasterio.open(url) as src:
        nodata = src.nodata if src.nodata is not None else fill
        with WarpedVRT(src, crs=CRS.from_epsg(grid.epsg), transform=grid.transform,
                       width=grid.width, height=grid.height, resampling=resampling,
                       src_nodata=nodata, nodata=nodata) as vrt:
            data = vrt.read(1).astype("float32")
    if nodata is not None:
        data[data == nodata] = np.nan
    return data


def slope_degrees(elevation: np.ndarray, resolution: float) -> np.ndarray:
    dy, dx = np.gradient(elevation, resolution)
    return np.degrees(np.arctan(np.hypot(dx, dy))).astype("float32")
