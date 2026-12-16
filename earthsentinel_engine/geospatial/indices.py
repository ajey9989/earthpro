"""Spectral indices and HLS quality masking."""
from __future__ import annotations

import numpy as np

# HLS v2.0 Fmask bit positions (User Guide table).
CLOUD, ADJACENT, SHADOW, SNOW, WATER = 1, 2, 3, 4, 5
FMASK_FILL = 255


def clear_mask(fmask: np.ndarray) -> np.ndarray:
    """True where a pixel is free of cloud, cloud-adjacency, shadow, snow and fill."""
    valid = np.isfinite(fmask) & (fmask != FMASK_FILL)
    bits = np.where(valid, fmask, FMASK_FILL).astype("uint8")
    bad = (1 << CLOUD) | (1 << ADJACENT) | (1 << SHADOW) | (1 << SNOW)
    return valid & ((bits & bad) == 0)


def normalised_difference(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    """(a - b) / (a + b); NaN where undefined or either input is non-positive."""
    a, b = np.asarray(a, "float32"), np.asarray(b, "float32")
    ok = np.isfinite(a) & np.isfinite(b) & (a > 0) & (b > 0)
    out = np.full(a.shape, np.nan, "float32")
    np.divide(a - b, a + b, out=out, where=ok)
    return out


def ndvi(nir: np.ndarray, red: np.ndarray) -> np.ndarray:
    return normalised_difference(nir, red)


def ndwi(green: np.ndarray, nir: np.ndarray) -> np.ndarray:
    return normalised_difference(green, nir)


def mndwi(green: np.ndarray, swir1: np.ndarray) -> np.ndarray:
    return normalised_difference(green, swir1)
