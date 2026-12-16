"""Evidence records and rule-based hypothesis support scores.

Support scores are documented weightings, NOT calibrated probabilities.

score = (Σ w·q supporting − Σ w·q contradicting) / Σ w over all rules of the hypothesis
where w is the rule weight and q the evidence quality. Clamped to 0..1. A rule with no
evidence contributes nothing and is listed as missing.
"""
from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from pydantic import BaseModel, Field

VERSION = "evidence-rules-1.0"
# Prior trust in each source for this use (documented judgement, not measured).
SOURCE_QUALITY = {"nasa_hls": 0.85, "nasa_power": 0.6, "copernicus_dem": 0.8,
                  "gbif": 0.4, "openstreetmap": 0.6}


class Evidence(BaseModel):
    id: str
    domain: str
    kind: str = "measurement"  # measurement | context | prediction
    statement: str
    metrics: dict
    sources: list[str]
    source_record_ids: list[str] = Field(default_factory=list)
    period: str
    pipeline_version: str
    quality: float
    quality_components: dict
    limitations: list[str] = Field(default_factory=list)


def quality_score(sources: list[str], coverage: float | None) -> tuple[float, dict]:
    source = min((SOURCE_QUALITY.get(s, 0.5) for s in sources), default=0.5)
    cover = 1.0 if coverage is None else max(0.0, min(1.0, coverage))
    return round(source * cover, 3), {"source_quality": source, "data_coverage": cover}


@dataclass(frozen=True)
class Rule:
    domain: str
    description: str
    test: Callable[[dict], bool | None]  # True supports, False contradicts, None unknown
    weight: float


def _cmp(key: str, predicate: Callable[[float], bool]) -> Callable[[dict], bool | None]:
    def test(metrics: dict) -> bool | None:
        value = metrics.get(key)
        return None if value is None else bool(predicate(value))
    return test


def _share(part: str, whole: str, minimum: float) -> Callable[[dict], bool | None]:
    def test(m: dict) -> bool | None:
        if not m.get(whole) or m.get(part) is None:
            return None
        return m[part] / m[whole] >= minimum
    return test


HYPOTHESES: dict[str, tuple[str, str, list[Rule]]] = {
    # key: (statement, trigger domain, rules)
    "drought_stress": (
        "Vegetation decline is consistent with rainfall-deficit stress.", "vegetation", [
            Rule("vegetation", "NDVI decline covers at least 2% of baseline vegetation",
                 _share("decline_area_ha", "baseline_vegetated_ha", 0.02), 1.0),
            Rule("climate", "Rainfall at least 20% below the seasonal baseline",
                 _cmp("rainfall_anomaly_percent", lambda v: v <= -20), 2.0),
            Rule("climate", "Temperature at least 0.5 C above the seasonal baseline",
                 _cmp("temperature_anomaly_c", lambda v: v >= 0.5), 0.5),
            Rule("water", "Surface water below the seasonal baseline",
                 _cmp("water_change_percent", lambda v: v <= -10), 1.0),
        ]),
    "local_clearing": (
        "Vegetation decline is consistent with localised clearing or land-use change.",
        "vegetation", [
            Rule("vegetation", "NDVI decline covers at least 2% of baseline vegetation",
                 _share("decline_area_ha", "baseline_vegetated_ha", 0.02), 1.0),
            Rule("climate", "Rainfall was near normal, so drought is less likely",
                 _cmp("rainfall_anomaly_percent", lambda v: v > -20), 1.5),
            Rule("infrastructure", "Mapped roads lie near the declining areas",
                 _cmp("road_km_near_change", lambda v: v > 0.2), 0.5),
        ]),
    "inundation": (
        "Water extent expansion is consistent with rainfall-driven inundation.", "flood", [
            Rule("flood", "At least 5 ha of new water on gentle terrain",
                 _cmp("potential_inundation_ha", lambda v: v >= 5), 2.0),
            Rule("climate", "Rainfall at least 20% above the seasonal baseline",
                 _cmp("rainfall_anomaly_percent", lambda v: v >= 20), 1.5),
            Rule("water", "Total surface water above the seasonal baseline",
                 _cmp("water_change_percent", lambda v: v >= 10), 1.0),
        ]),
    "water_depletion": (
        "Surface-water reduction is consistent with reduced inflow or drawdown.", "water", [
            Rule("water", "Surface water at least 10% below the seasonal baseline",
                 _cmp("water_change_percent", lambda v: v <= -10), 2.0),
            Rule("climate", "Rainfall at least 20% below the seasonal baseline",
                 _cmp("rainfall_anomaly_percent", lambda v: v <= -20), 1.5),
        ]),
}


def evaluate(evidence: list[Evidence]) -> list[dict]:
    by_domain = {e.domain: e for e in evidence}
    results = []
    for key, (statement, trigger, rules) in HYPOTHESES.items():
        if trigger not in by_domain:
            continue
        supporting, contradicting, missing = [], [], []
        total = sum(r.weight for r in rules)
        net = 0.0
        for rule in rules:
            item = by_domain.get(rule.domain)
            outcome = rule.test(item.metrics) if item else None
            if outcome is None:
                missing.append(f"{rule.domain}: {rule.description}")
                continue
            entry = {"evidence_id": item.id, "rule": rule.description, "weight": rule.weight}
            (supporting if outcome else contradicting).append(entry)
            net += (1 if outcome else -1) * rule.weight * item.quality
        score = round(max(0.0, min(1.0, net / total)), 3)
        sources = {s for e in evidence if any(x["evidence_id"] == e.id for x in supporting)
                   for s in e.sources}
        answered = sum(x["weight"] for x in supporting + contradicting)
        if answered < total / 2:
            status = "insufficient_evidence"
        elif score >= 0.4 and len(sources) >= 2:
            status = "supported"
        elif sum(x["weight"] for x in contradicting) >= sum(x["weight"] for x in supporting):
            status = "contradicted"
        else:
            status = "weakly_supported"
        results.append({
            "key": key, "statement": statement, "support_score": score, "status": status,
            "score_type": "rule_weighted_support (not a probability)",
            "supporting": supporting, "contradicting": contradicting, "missing": missing,
            "independent_sources": sorted(sources), "rules_version": VERSION,
        })
    return sorted(results, key=lambda h: -h["support_score"])
