"""NASA POWER daily point meteorology (rainfall and air temperature)."""
from __future__ import annotations

from datetime import date

from shapely.geometry import shape

from .base import DataSourceAdapter, Observation, SourceInfo

URL = "https://power.larc.nasa.gov/api/temporal/daily/point"
FILL = -999.0


class PowerAdapter(DataSourceAdapter):
    info = SourceInfo(
        key="nasa_power",
        name="NASA POWER daily meteorology",
        url="https://power.larc.nasa.gov/",
        licence="NASA open data",
        attribution="NASA Langley Research Center POWER Project",
        limitations="Model reanalysis on a ~0.5 degree grid: regional context only, "
                    "not a rain-gauge measurement inside the study area.",
    )

    def search(self, geometry: dict, start: date, end: date) -> list[Observation]:
        point = shape(geometry).representative_point()
        data = self.request("GET", URL, params={
            "parameters": "PRECTOTCORR,T2M", "community": "AG",
            "longitude": round(point.x, 4), "latitude": round(point.y, 4),
            "start": start.strftime("%Y%m%d"), "end": end.strftime("%Y%m%d"),
            "format": "JSON",
        }).json()
        params = data["properties"]["parameter"]
        out: list[Observation] = []
        for day, rain in params["PRECTOTCORR"].items():
            temp = params["T2M"].get(day, FILL)
            out.append(Observation(
                source=self.info.key,
                external_id=f"power:{point.y:.3f}:{point.x:.3f}:{day}",
                observation_type="daily_meteorology",
                observed_at=f"{day[:4]}-{day[4:6]}-{day[6:]}",
                geometry={"type": "Point", "coordinates": [point.x, point.y]},
                measurements={"precipitation_mm": None if rain <= FILL else rain,
                              "temperature_c": None if temp <= FILL else temp},
                licence=self.info.licence,
            ))
        return out
