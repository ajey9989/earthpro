"""Summaries of biodiversity occurrence records."""
from __future__ import annotations

from collections import Counter

from ..data_sources.base import Observation

VERSION = "biodiversity-summary-1.0"


def analyse(records: list[Observation]) -> dict:
    if not records:
        return {"status": "insufficient_data",
                "reason": "no occurrence records (this does not mean species are absent)"}
    species = Counter(r.measurements.get("species") for r in records
                      if r.measurements.get("species"))
    threatened = {r.measurements.get("species") for r in records
                  if r.measurements.get("sensitive")}
    return {
        "status": "ok",
        "metrics": {
            "record_count": len(records),
            "species_count": len(species),
            "threatened_species_count": len(threatened - {None}),
            "records_by_class": dict(Counter(
                r.measurements.get("class") or "unknown" for r in records).most_common(8)),
            "records_by_month": dict(sorted(Counter(r.observed_at[5:7] for r in records).items())),
        },
        "features": [{"type": "Feature", "geometry": r.geometry,
                      "properties": {"kind": "occurrence", "class": r.measurements.get("class")}}
                     for r in records if not r.measurements.get("sensitive")],
        "parameters": {"version": VERSION},
        "limitations": ["Observer bias dominates record counts.",
                        "Locations are generalised; threatened species are never mapped."],
    }
