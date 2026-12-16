"""Approved analytical tools. Agents can call only these; no SQL or generated code."""
from __future__ import annotations

import logging
from datetime import date
from functools import cached_property

import numpy as np
from rasterio.enums import Resampling

from ..data_sources.base import Observation, SourceError
from ..data_sources.elevation import ElevationAdapter
from ..data_sources.gbif import GBIFAdapter
from ..data_sources.nasa_hls import HLSAdapter
from ..data_sources.nasa_power import PowerAdapter
from ..data_sources.openstreetmap import OSMAdapter
from ..environmental import (
    climate,
    composite,
    flood,
    habitat,
    infrastructure,
    vegetation,
    water,
    wildlife,
)
from ..environmental.climate import shift_years
from ..geospatial.raster import Grid, read_to_grid, slope_degrees
from .schemas import InvestigationRequest

log = logging.getLogger(__name__)


class Toolbox:
    """Lazily fetches and caches data for one investigation. Adapters are injectable."""

    def __init__(self, request: InvestigationRequest, hls=None, power=None, dem=None,
                 gbif=None, osm=None, scene_loader=None):
        self.req = request
        self.hls = hls or HLSAdapter()
        self.power = power or PowerAdapter()
        self.dem = dem or ElevationAdapter()
        self.gbif = gbif or GBIFAdapter()
        self.osm = osm or OSMAdapter()
        self.loader = scene_loader or composite.hls_loader(self.hls)
        self.grid = Grid.for_geometry(request.geometry)
        self.inside = self.grid.inside_mask(request.geometry)

    def _composite(self, start: date, end: date) -> composite.Composite:
        found = self.hls.search(self.req.geometry, start, end)
        chosen = composite.select_scenes(found, self.req.geometry, self.req.max_scenes)
        return composite.build_composite(chosen, self.grid, self.inside, start, end, self.loader)

    @cached_property
    def current(self) -> composite.Composite:
        result = self._composite(self.req.start, self.req.end)
        if not result.scenes:
            raise SourceError("nasa_hls", "no usable scenes in the analysis period")
        return result

    @cached_property
    def baselines(self) -> list[composite.Composite]:
        out = []
        for years in range(1, self.req.baseline_years + 1):
            item = self._composite(shift_years(self.req.start, -years),
                                   shift_years(self.req.end, -years))
            if item.scenes:
                out.append(item)
        return out

    def scenes(self) -> list[Observation]:
        """Scenes actually used, without triggering new downloads."""
        cache = self.__dict__
        used = [cache["current"]] if "current" in cache else []
        used += cache.get("baselines", [])
        return [s for c in used for s in c.scenes]

    def vegetation_change(self) -> dict:
        return vegetation.analyse(self.current.ndvi, [b.ndvi for b in self.baselines],
                                  self.grid, self.inside,
                                  water=water.water_mask(self.current.mndwi))

    @cached_property
    def water_result(self) -> dict:
        return water.analyse(self.current.mndwi, [b.mndwi for b in self.baselines],
                             self.grid, self.inside)

    @cached_property
    def climate_result(self) -> dict:
        start = shift_years(self.req.start, -10)
        records = self.power.search(self.req.geometry, start, self.req.end)
        return climate.analyse(records, self.req.start, self.req.end)

    def slope(self) -> np.ndarray | None:
        tiles = self.dem.search(self.req.geometry)
        elevation = np.full(self.grid.shape, np.nan, "float32")
        for tile in tiles:
            try:
                data = read_to_grid(tile.assets["elevation"], self.grid, Resampling.bilinear,
                                    fill=-32767)
            except OSError as exc:
                log.warning("DEM tile %s unavailable: %s", tile.external_id, type(exc).__name__)
                continue
            elevation = np.where(np.isfinite(elevation), elevation, data)
        if not np.isfinite(elevation).any():
            return None
        return slope_degrees(elevation, self.grid.resolution)

    def flood_extent(self) -> dict:
        w = self.water_result
        if w["status"] != "ok":
            return w
        anomaly = None
        try:
            anomaly = self.climate_result.get("metrics", {}).get("rainfall_anomaly_percent")
        except SourceError as exc:
            log.warning("rainfall unavailable for flood analysis: %s", exc)
        return flood.analyse(w["gain_mask"], self.slope(), self.grid, anomaly)

    def habitat_metrics(self) -> dict:
        return habitat.analyse(self.current.ndvi, self.grid, self.inside)

    def biodiversity(self) -> dict:
        records = self.gbif.search(self.req.geometry, shift_years(self.req.end, -5), self.req.end)
        return wildlife.analyse(records)

    def exposure(self, changes: list[dict]) -> dict:
        return infrastructure.analyse(self.osm.search(self.req.geometry), changes, self.grid.epsg)
