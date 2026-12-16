from earthsentinel_engine.agents.graph import run_investigation
from earthsentinel_engine.agents.llm import validate_narrative
from synthetic import FakePower, Unavailable, request, toolbox


def run(**overrides):
    req = request()
    return run_investigation(req, toolbox(req, **overrides))


def test_benchmark_drought_case_has_known_measurements():
    result = run()
    by_domain = {e.domain: e for e in result.evidence}
    # 20 x 20 pixel cleared block = 36 ha
    assert by_domain["vegetation"].metrics["decline_area_ha"] == 36.0
    assert by_domain["water"].metrics["gain_area_ha"] > 40
    assert by_domain["climate"].metrics["rainfall_anomaly_percent"] < -75
    drought = next(h for h in result.hypotheses if h["key"] == "drought_stress")
    # Rain deficit supports drought, but the much larger pond argues against it:
    # (0.85 + 2*0.6 + 0.5*0.6 - 0.85) / 4.5 = 0.333, under the 0.4 "supported" threshold.
    assert drought["status"] == "weakly_supported"
    assert drought["support_score"] == 0.333
    # Flooded vegetation is reported apart from decline.
    assert by_domain["vegetation"].metrics["vegetation_now_water_ha"] > 40
    # The expanded water contradicts drought and must be kept.
    assert any("Surface water" in c["rule"] for c in drought["contradicting"])
    clearing = next(h for h in result.hypotheses if h["key"] == "local_clearing")
    assert clearing["status"] != "supported" and clearing["contradicting"]


def test_references_resolve_and_missing_data_is_reported():
    result = run()
    ids = {e.id for e in result.evidence}
    for h in result.hypotheses:
        assert {x["evidence_id"] for x in h["supporting"] + h["contradicting"]} <= ids
    assert any(m.startswith("infrastructure:") and "outage" in m for m in result.missing)
    assert any(m.startswith("wildlife:") and "absent" in m for m in result.missing)
    assert result.report["missing_data"] == result.missing
    failed = next(r for r in result.agent_runs if r.agent == "infrastructure_agent")
    assert failed.status == "failed"


def test_wetter_year_flips_the_drought_hypothesis():
    result = run(power=FakePower(current_rain=12))
    drought = next(h for h in result.hypotheses if h["key"] == "drought_stress")
    assert drought["status"] == "contradicted"


def test_climate_outage_yields_insufficient_evidence():
    result = run(power=Unavailable("nasa_power"))
    drought = next(h for h in result.hypotheses if h["key"] == "drought_stress")
    assert drought["status"] == "insufficient_evidence"


def test_repeatable():
    first, second = run(), run()
    assert [h["support_score"] for h in first.hypotheses] == \
           [h["support_score"] for h in second.hypotheses]
    assert [e.metrics for e in first.evidence] == [e.metrics for e in second.evidence]


def test_narrative_guard():
    payload = {"observations": [{"evidence_id": "EV-01", "statement": "36.0 ha declined"}]}
    assert validate_narrative("Decline of 36 ha [EV-01].", payload) == []
    assert validate_narrative("Decline of 99 ha [EV-01].", payload)
    assert validate_narrative("Decline of 36 ha [EV-07].", payload)
    assert validate_narrative("Decline of 36 ha.", payload)
