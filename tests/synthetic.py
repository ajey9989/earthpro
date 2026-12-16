"""SYNTHETIC test fixtures. Nothing here is a real observation and none of it is
importable by application code."""
from datetime import date, timedelta

import numpy as np

from earthsentinel_engine.agents.schemas import InvestigationRequest
from earthsentinel_engine.agents.tools import Toolbox
from earthsentinel_engine.data_sources.base import Observation, SourceError

AOI = {"type": "Polygon", "coordinates": [[
    [76.10, 11.60], [76.12, 11.60], [76.12, 11.62], [76.10, 11.62], [76.10, 11.60]]]}
CURRENT_YEAR = 2024


def scene(day: date) -> Observation:
    return Observation(
        source="nasa_hls", external_id=f"SYNTHETIC-{day.isoformat()}",
        observation_type="satellite_scene", observed_at=f"{day.isoformat()}T05:00:00Z",
        geometry=AOI, measurements={"cloud_cover_percent": 5.0},
        assets={"red": "synthetic://red"}, licence="synthetic test data",
        provider_metadata={"collection": "hls2-s30"})


class FakeHLS:
    def search(self, geometry, start, end, **_):
        return [scene(start), scene(start + timedelta(days=10))]


def loader(obs, grid):
    """Baseline: all vegetation plus a small pond. Current year: a cleared block and a
    much larger pond."""
    h, w = grid.shape
    bands = {"green": 0.08, "red": 0.05, "nir": 0.40, "swir1": 0.20}
    out = {k: np.full((h, w), v, "float32") for k, v in bands.items()}
    current = obs.observed_at.startswith(str(CURRENT_YEAR))

    def paint(rows, cols, values):
        for key, value in values.items():
            out[key][rows, cols] = value

    water = {"green": 0.10, "red": 0.06, "nir": 0.03, "swir1": 0.02}
    paint(slice(h - 8, h - 4), slice(4, 8), water)
    if current:
        paint(slice(10, 30), slice(10, 30), {"red": 0.20, "nir": 0.25, "swir1": 0.30})
        paint(slice(h - 25, h - 4), slice(4, 30), water)
    return out


class FakePower:
    def __init__(self, current_rain=1.0, base_rain=5.0):
        self.current, self.base = current_rain, base_rain

    def search(self, geometry, start, end):
        out, day = [], start
        while day <= end:
            rain = self.current if day.year == CURRENT_YEAR else self.base + day.year % 3 * 0.1
            out.append(Observation(
                source="nasa_power", external_id=f"SYNTHETIC-{day}",
                observation_type="daily_meteorology", observed_at=day.isoformat(),
                geometry={"type": "Point", "coordinates": [76.11, 11.61]},
                measurements={"precipitation_mm": rain,
                              "temperature_c": 26.0 if day.year == CURRENT_YEAR else 25.0},
                licence="synthetic test data"))
            day += timedelta(days=1)
        return out


class NoTiles:
    def search(self, *_):
        return []


class Unavailable:
    def __init__(self, key):
        self.key = key

    def search(self, *_):
        raise SourceError(self.key, "simulated outage", retryable=True)


class Empty:
    def search(self, *_):
        return []


def request(**kwargs) -> InvestigationRequest:
    values = {"geometry": AOI, "start": date(CURRENT_YEAR, 1, 1),
              "end": date(CURRENT_YEAR, 2, 15), "baseline_years": 3, "max_scenes": 2}
    return InvestigationRequest(**{**values, **kwargs})


def toolbox(req: InvestigationRequest, **overrides) -> Toolbox:
    args = {"hls": FakeHLS(), "power": FakePower(), "dem": NoTiles(), "gbif": Empty(),
            "osm": Unavailable("openstreetmap"), "scene_loader": loader}
    return Toolbox(req, **{**args, **overrides})
