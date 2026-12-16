"""Cloud-masked median composites from HLS scenes on a common grid."""
from __future__ import annotations

import logging
import warnings
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from datetime import date

import numpy as np
from rasterio.enums import Resampling
from shapely.geometry import shape

from ..data_sources.base import Observation, SourceError
from ..data_sources.nasa_hls import HLSAdapter
from ..geospatial import indices
from ..geospatial.raster import Grid, read_to_grid

log = logging.getLogger(__name__)
PIPELINE_VERSION = "composite-1.0"
REFLECTANCE_SCALE = 0.0001
BAND_NAMES = ("green", "red", "nir", "swir1")

# A scene loader returns {band: reflectance array with NaN where not clear}.
SceneLoader = Callable[[Observation, Grid], dict[str, np.ndarray]]


@dataclass
class Composite:
    ndvi: np.ndarray
    ndwi: np.ndarray
    mndwi: np.ndarray
    valid_fraction: float
    start: date
    end: date
    scenes: list[Observation] = field(default_factory=list)
    failed_scenes: list[str] = field(default_factory=list)

    @property
    def scene_ids(self) -> list[str]:
        return [s.external_id for s in self.scenes]


def hls_loader(adapter: HLSAdapter) -> SceneLoader:
    def load(obs: Observation, grid: Grid) -> dict[str, np.ndarray]:
        collection = obs.provider_metadata["collection"]
        fmask = read_to_grid(adapter.sign(obs.assets["fmask"], collection), grid,
                             Resampling.nearest, fill=indices.FMASK_FILL)
        clear = indices.clear_mask(fmask)
        out = {}
        for band in BAND_NAMES:
            data = read_to_grid(adapter.sign(obs.assets[band], collection), grid, fill=-9999)
            out[band] = np.where(clear, data * REFLECTANCE_SCALE, np.nan).astype("float32")
        return out
    return load


def select_scenes(scenes: list[Observation], geometry: dict, limit: int) -> list[Observation]:
    """Prefer scenes that cover more of the region and have less cloud."""
    region = shape(geometry)

    def score(s: Observation) -> float:
        coverage = shape(s.geometry).intersection(region).area / region.area
        cloud = s.measurements.get("cloud_cover_percent") or 0
        return coverage * (1 - cloud / 100)

    return sorted(scenes, key=score, reverse=True)[:limit]


def build_composite(scenes: list[Observation], grid: Grid, inside: np.ndarray,
                    start: date, end: date, loader: SceneLoader) -> Composite:
    stacks: dict[str, list[np.ndarray]] = {b: [] for b in BAND_NAMES}
    used, failed = [], []

    def attempt(scene: Observation):
        try:
            return scene, loader(scene, grid)
        except (SourceError, OSError) as exc:  # rasterio IO errors subclass OSError
            log.warning("scene %s failed: %s", scene.external_id, type(exc).__name__)
            return scene, None

    with ThreadPoolExecutor(max_workers=4) as pool:
        for scene, bands in pool.map(attempt, scenes):
            if bands is None:
                failed.append(scene.external_id)
                continue
            used.append(scene)
            for name in BAND_NAMES:
                stacks[name].append(np.where(inside, bands[name], np.nan))

    if used:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", RuntimeWarning)  # all-NaN pixels stay NaN
            median = {b: np.nanmedian(np.stack(stacks[b]), axis=0) for b in BAND_NAMES}
    else:
        median = {b: np.full(grid.shape, np.nan, "float32") for b in BAND_NAMES}

    ndvi = indices.ndvi(median["nir"], median["red"])
    total = max(1, int(inside.sum()))
    return Composite(
        ndvi=ndvi,
        ndwi=indices.ndwi(median["green"], median["nir"]),
        mndwi=indices.mndwi(median["green"], median["swir1"]),
        valid_fraction=round(float(np.isfinite(ndvi)[inside].sum()) / total, 4),
        start=start, end=end, scenes=used, failed_scenes=failed,
    )
