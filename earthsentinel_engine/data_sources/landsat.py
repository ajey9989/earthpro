"""Landsat 8/9 surface reflectance through the harmonised HLS L30 product."""
from .nasa_hls import HLSAdapter


class LandsatAdapter(HLSAdapter):
    collections = ("hls2-l30",)
