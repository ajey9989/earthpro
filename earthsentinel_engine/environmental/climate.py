"""Rainfall and temperature anomalies for a date window against previous years."""
from __future__ import annotations

from datetime import date
from statistics import mean, pstdev

from ..data_sources.base import Observation

VERSION = "climate-anomaly-1.0"


def shift_years(d: date, years: int) -> date:
    try:
        return d.replace(year=d.year + years)
    except ValueError:  # 29 February
        return d.replace(year=d.year + years, day=28)


def window_stats(records: list[Observation], start: date, end: date) -> dict | None:
    rows = [r.measurements for r in records
            if start.isoformat() <= r.observed_at <= end.isoformat()]
    rain = [r["precipitation_mm"] for r in rows if r["precipitation_mm"] is not None]
    temp = [r["temperature_c"] for r in rows if r["temperature_c"] is not None]
    expected = (end - start).days + 1
    if len(rain) < 0.8 * expected or len(temp) < 0.8 * expected:
        return None
    dry_run = longest = 0
    for value in rain:
        dry_run = dry_run + 1 if value < 1.0 else 0
        longest = max(longest, dry_run)
    return {"rain_total_mm": sum(rain), "temp_mean_c": mean(temp),
            "longest_dry_spell_days": longest}


def analyse(records: list[Observation], start: date, end: date, years: int = 10) -> dict:
    current = window_stats(records, start, end)
    history = [s for y in range(1, years + 1)
               if (s := window_stats(records, shift_years(start, -y), shift_years(end, -y)))]
    if current is None or len(history) < 3:
        return {"status": "insufficient_data",
                "reason": "incomplete meteorology for the window or fewer than 3 baseline years"}
    rain_base = mean(h["rain_total_mm"] for h in history)
    temp_base = mean(h["temp_mean_c"] for h in history)
    rain_std = pstdev([h["rain_total_mm"] for h in history])
    temp_std = pstdev([h["temp_mean_c"] for h in history])
    anomaly = (current["rain_total_mm"] - rain_base) / rain_base * 100 if rain_base > 1 else None
    return {
        "status": "ok",
        "metrics": {
            "rainfall_mm": round(current["rain_total_mm"], 1),
            "rainfall_baseline_mm": round(rain_base, 1),
            "rainfall_anomaly_percent": None if anomaly is None else round(anomaly, 1),
            "rainfall_z": round((current["rain_total_mm"] - rain_base) / rain_std, 2)
            if rain_std > 0 else None,
            "temperature_c": round(current["temp_mean_c"], 2),
            "temperature_baseline_c": round(temp_base, 2),
            "temperature_anomaly_c": round(current["temp_mean_c"] - temp_base, 2),
            "temperature_z": round((current["temp_mean_c"] - temp_base) / temp_std, 2)
            if temp_std > 0 else None,
            "longest_dry_spell_days": current["longest_dry_spell_days"],
            "baseline_years": len(history),
        },
        "series": [round(h["rain_total_mm"], 1) for h in reversed(history)]
        + [round(current["rain_total_mm"], 1)],
        "series_years": [start.year - y for y in range(len(history), 0, -1)] + [start.year],
        "parameters": {"version": VERSION},
        "limitations": ["Reanalysis on a coarse grid; not a station measurement.",
                        "Dry-spell length is a simple drought indicator, not SPI/SPEI."],
    }
