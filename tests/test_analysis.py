from datetime import date

import httpx
import numpy as np
import pytest

from earthsentinel_engine.data_sources.base import SourceError
from earthsentinel_engine.data_sources.elevation import tile_name
from earthsentinel_engine.data_sources.gbif import GBIFAdapter
from earthsentinel_engine.data_sources.nasa_power import PowerAdapter
from earthsentinel_engine.environmental import climate, flood, habitat, vegetation, water
from earthsentinel_engine.geospatial.raster import Grid
from earthsentinel_engine.ml import forecasting, landcover, metrics
from synthetic import AOI, FakePower

GRID = Grid.for_geometry(AOI)
INSIDE = np.ones(GRID.shape, bool)


def test_vegetation_anomaly_measures_only_the_cleared_block():
    baseline = [np.full(GRID.shape, v, "float32") for v in (0.78, 0.80, 0.82)]
    current = np.full(GRID.shape, 0.80, "float32")
    current[:10, :10] = 0.2
    result = vegetation.analyse(current, baseline, GRID, INSIDE)
    assert result["metrics"]["decline_area_ha"] == 9.0
    assert len(result["features"]) == 1


def test_vegetation_needs_baseline_and_clear_pixels():
    nan = np.full(GRID.shape, np.nan, "float32")
    assert vegetation.analyse(nan, [nan], GRID, INSIDE)["status"] == "insufficient_data"
    assert vegetation.analyse(nan, [nan, nan], GRID, INSIDE)["status"] == "insufficient_data"


def test_water_gain_and_flood_slope_screen():
    dry = np.full(GRID.shape, -0.4, "float32")
    wet = dry.copy()
    wet[:10, :10] = 0.5
    result = water.analyse(wet, [dry, dry, dry], GRID, INSIDE)
    assert result["metrics"]["gain_area_ha"] == 9.0
    slope = np.zeros(GRID.shape)
    slope[:5] = 20
    screened = flood.analyse(result["gain_mask"], slope, GRID)
    assert screened["metrics"]["potential_inundation_ha"] == 4.5
    assert screened["metrics"]["removed_on_steep_terrain_ha"] == 4.5


def test_habitat_connectivity_and_corridor():
    ndvi = np.full(GRID.shape, 0.1, "float32")
    ndvi[5:20, 5:20] = 0.8
    ndvi[5:20, 50:70] = 0.8
    result = habitat.analyse(ndvi, GRID, INSIDE)
    assert result["metrics"]["patch_count"] == 2
    assert result["metrics"]["connected_components"] == 2  # 900 m apart
    assert 0.4 < result["metrics"]["connectivity_index"] < 0.6
    assert result["features"][-1]["properties"]["kind"] == "potential_corridor"


def test_climate_anomaly():
    records = FakePower(current_rain=1, base_rain=5).search(AOI, date(2014, 1, 1),
                                                            date(2024, 2, 15))
    result = climate.analyse(records, date(2024, 1, 1), date(2024, 2, 15))
    assert result["metrics"]["rainfall_anomaly_percent"] == pytest.approx(-80, abs=2)
    assert result["metrics"]["temperature_anomaly_c"] == 1.0
    assert result["metrics"]["baseline_years"] == 10


def test_metrics():
    scores = metrics.binary_scores([1, 1, 0, 0], [1, 0, 1, 0])
    assert scores["precision"] == scores["recall"] == scores["f1"] == 0.5
    assert scores["iou"] == pytest.approx(0.3333, abs=1e-3)
    assert metrics.rmse([0, 0], [3, 4]) == pytest.approx(3.5355, abs=1e-3)


def test_forecast_picks_trend_for_trending_series():
    result = forecasting.forecast([1, 2, 3, 4, 5, 6, 7, 8], horizon=2)
    assert result["model"] == "linear_trend"
    assert result["predictions"] == [9.0, 10.0]
    assert forecasting.forecast([1, 2])["status"] == "insufficient_data"


def test_landcover_uses_spatial_folds_and_reports_baseline():
    rng = np.random.default_rng(0)
    labels = rng.integers(0, 2, 400)
    features = labels[:, None] + rng.normal(0, 0.2, (400, 3))
    _, report = landcover.train_and_evaluate(features, labels, rng.uniform(0, 5000, (400, 2)))
    assert report["random_forest"]["accuracy"] > report["majority_baseline"]["accuracy"]


def client(handler):
    return httpx.Client(transport=httpx.MockTransport(handler))


def test_gbif_generalises_threatened_coordinates():
    record = {"key": 1, "decimalLongitude": 76.11234, "decimalLatitude": 11.61234,
              "eventDate": "2023-03-04", "species": "x", "iucnRedListCategory": "EN"}
    adapter = GBIFAdapter(client=client(
        lambda _: httpx.Response(200, json={"results": [record], "endOfRecords": True})))
    found = adapter.search(AOI, date(2023, 1, 1), date(2023, 12, 31))
    assert found[0].geometry["coordinates"] == [76.1, 11.6]


def test_adapter_retries_then_raises_retryable():
    calls = []
    adapter = PowerAdapter(client=client(lambda r: calls.append(r) or httpx.Response(503)),
                           backoff=0)
    with pytest.raises(SourceError) as error:
        adapter.search(AOI, date(2024, 1, 1), date(2024, 1, 2))
    assert error.value.retryable and len(calls) == 3


def test_dem_tile_names():
    assert tile_name(11, 76) == "Copernicus_DSM_COG_10_N11_00_E076_00_DEM"
    assert tile_name(-4, -60) == "Copernicus_DSM_COG_10_S04_00_W060_00_DEM"
