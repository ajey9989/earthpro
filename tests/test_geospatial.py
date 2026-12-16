import numpy as np
import pytest
import rasterio
from affine import Affine
from shapely.geometry import box, mapping

from earthsentinel_engine.geospatial import indices
from earthsentinel_engine.geospatial.geometry import GeometryError, validate_region
from earthsentinel_engine.geospatial.raster import Grid, read_to_grid, slope_degrees
from earthsentinel_engine.geospatial.vectorize import mask_to_features
from synthetic import AOI


def test_valid_region_area_and_utm_zone():
    info = validate_region({"type": "Feature", "geometry": AOI})
    assert info["utm_epsg"] == 32643
    # 0.02 x 0.02 degrees at 11.6 N is about 2.18 km x 2.21 km
    assert info["area_ha"] == pytest.approx(482, rel=0.02)


@pytest.mark.parametrize("geometry", [
    None,
    {"type": "Point", "coordinates": [0, 0]},
    {"type": "Polygon", "coordinates": [[[0, 0], [1, 0], [1, 1]]]},
    {"type": "Polygon", "coordinates": [[[0, 0], [1, 0], [1, 1], [0, 1]]]},
    {"type": "Polygon", "coordinates": [[[0, 0], [1, 1], [1, 0], [0, 1], [0, 0]]]},
    {"type": "Polygon", "coordinates": [[[200, 0], [201, 0], [201, 1], [200, 0]]]},
    {"type": "Polygon", "coordinates": [[[0, 0], [5, 0], [5, 5], [0, 5], [0, 0]]]},
    {"type": "Polygon", "coordinates": [[[0, 0], [float("nan"), 0], [1, 1], [0, 0]]]},
])
def test_invalid_regions_are_rejected(geometry):
    with pytest.raises(GeometryError):
        validate_region(geometry)


def test_indices_and_nodata():
    red = np.array([0.1, 0.2, np.nan, -0.1, 0.0])
    nir = np.array([0.5, 0.2, 0.5, 0.5, 0.0])
    out = indices.ndvi(nir, red)
    assert out[0] == pytest.approx(0.6667, abs=1e-3)
    assert out[1] == 0
    assert np.isnan(out[2:]).all()
    assert indices.ndwi(np.array([0.3]), np.array([0.1]))[0] == pytest.approx(0.5)
    assert indices.mndwi(np.array([0.1]), np.array([0.3]))[0] == pytest.approx(-0.5)


def test_cloud_mask_bits():
    # clear, water, cloud, adjacent, shadow, snow, fill
    fmask = np.array([0, 1 << 5, 1 << 1, 1 << 2, 1 << 3, 1 << 4, 255], "float32")
    assert indices.clear_mask(fmask).tolist() == [True, True] + [False] * 5


def test_reprojection_aligns_different_crs(tmp_path):
    path = tmp_path / "src.tif"
    data = np.full((100, 100), 7, "int16")
    data[:, :10] = -9999
    with rasterio.open(path, "w", driver="GTiff", width=100, height=100, count=1,
                       dtype="int16", crs="EPSG:4326", nodata=-9999,
                       transform=Affine(0.0004, 0, 76.09, 0, -0.0004, 11.63)) as dst:
        dst.write(data, 1)
    grid = Grid.for_geometry(AOI)
    out = read_to_grid(str(path), grid)
    assert out.shape == grid.shape
    assert grid.resolution == 30
    assert np.nanmax(out) == 7 and np.nanmin(out) == 7  # nodata never blends in


def test_mask_to_area():
    grid = Grid.for_geometry(AOI)
    mask = np.zeros(grid.shape, bool)
    mask[0:10, 0:10] = True  # 300 m x 300 m = 9 ha
    mask[30, 30] = True      # 0.09 ha, below the minimum
    features = mask_to_features(mask, grid, min_area_ha=0.5)
    assert [f["properties"]["area_ha"] for f in features] == [9.0]
    assert validate_region(features[0]["geometry"])["area_ha"] == pytest.approx(9.0, rel=0.01)


def test_large_region_grid_is_coarsened():
    grid = Grid.for_geometry(mapping(box(76, 11, 77, 12)))
    assert grid.width * grid.height <= 4_100_000 and grid.resolution > 30


def test_slope():
    ramp = np.tile(np.arange(10) * 30.0, (10, 1))
    assert slope_degrees(ramp, 30)[5, 5] == pytest.approx(45)
