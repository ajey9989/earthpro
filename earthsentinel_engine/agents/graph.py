"""LangGraph investigation workflow.

orchestrator -> specialists (in planned order) -> evidence -> hypotheses -> report

Specialist agents are deterministic: they call one approved tool and turn its measurements
into an evidence record. An LLM is only used, optionally, to narrate the finished report.
"""
from __future__ import annotations

import logging
from collections.abc import Callable
from datetime import datetime, timezone
from typing import TypedDict

from langgraph.graph import END, START, StateGraph

from ..data_sources.base import SourceError
from ..evidence.engine import Evidence, evaluate, quality_score
from ..reporting.report import build_report
from .schemas import AgentRun, InvestigationRequest, InvestigationResult
from .tools import Toolbox

log = logging.getLogger(__name__)
# Execution order matters: climate and water feed flood; change layers feed infrastructure.
ORDER = ("vegetation", "water", "climate", "flood", "habitat", "wildlife", "infrastructure")
Progress = Callable[[str, str], None]


class State(TypedDict):
    queue: list[str]
    runs: list[AgentRun]
    evidence: list[Evidence]
    missing: list[str]
    layers: dict
    series: dict
    result: dict


def _statement(domain: str, m: dict) -> str:
    """Deterministic sentence built only from measured values."""
    if domain == "vegetation":
        return (f"Mean NDVI {m['current_mean_ndvi']} vs seasonal baseline "
                f"{m['baseline_mean_ndvi']}; anomalous decline over {m['decline_area_ha']} ha.")
    if domain == "water":
        return (f"Surface water {m['current_water_ha']} ha vs seasonal baseline "
                f"{m['baseline_water_ha']} ha.")
    if domain == "climate":
        return (f"Rainfall {m['rainfall_mm']} mm vs baseline {m['rainfall_baseline_mm']} mm; "
                f"temperature anomaly {m['temperature_anomaly_c']} C.")
    if domain == "flood":
        return f"{m['potential_inundation_ha']} ha of new water on gentle terrain."
    if domain == "habitat":
        return (f"{m['patch_count']} dense-vegetation patches totalling {m['habitat_area_ha']} ha; "
                f"connectivity index {m['connectivity_index']}.")
    if domain == "wildlife":
        return (f"{m['record_count']} occurrence records covering {m['species_count']} species "
                "in the last five years.")
    return (f"{m['road_km_near_change']} km of mapped road and {m['buildings_near_change']} "
            "buildings lie near detected changes.")


def _sources(domain: str, tools: Toolbox) -> tuple[list[str], list[str]]:
    mapping = {"vegetation": ["nasa_hls"], "water": ["nasa_hls"], "habitat": ["nasa_hls"],
               "climate": ["nasa_power"], "flood": ["nasa_hls", "copernicus_dem"],
               "wildlife": ["gbif"], "infrastructure": ["openstreetmap"]}
    ids = ([s.external_id for s in tools.scenes()]
           if "nasa_hls" in mapping[domain] else [])
    return mapping[domain], ids


def build_graph(req: InvestigationRequest, tools: Toolbox, progress: Progress):
    calls = {
        "vegetation": ("vegetation_change", tools.vegetation_change),
        "water": ("water_change", lambda: tools.water_result),
        "climate": ("climate_anomaly", lambda: tools.climate_result),
        "flood": ("flood_extent", tools.flood_extent),
        "habitat": ("habitat_metrics", tools.habitat_metrics),
        "wildlife": ("biodiversity_summary", tools.biodiversity),
        "infrastructure": ("infrastructure_exposure", None),
    }

    def orchestrator(state: State) -> dict:
        queue = [d for d in ORDER if d in req.domains]
        progress("orchestrator", "planned: " + ", ".join(queue))
        run = AgentRun(agent="orchestrator", output={"plan": queue},
                       input=req.model_dump(mode="json", exclude={"geometry"}))
        run.finished_at = datetime.now(timezone.utc).isoformat()
        return {"queue": queue, "runs": state["runs"] + [run]}

    def specialist(state: State) -> dict:
        domain, rest = state["queue"][0], state["queue"][1:]
        tool_name, tool = calls[domain]
        run = AgentRun(agent=f"{domain}_agent", input={"tool": tool_name})
        evidence, missing = list(state["evidence"]), list(state["missing"])
        layers, series = dict(state["layers"]), dict(state["series"])
        progress(run.agent, "running")
        try:
            if domain == "infrastructure":
                changes = [f for key in ("vegetation", "water", "flood")
                           for f in layers.get(key, [])]
                result = tools.exposure(changes)
            else:
                result = tool()
            run.tool_calls.append({"tool": tool_name, "parameters": result.get("parameters", {}),
                                   "status": result["status"]})
            if result["status"] != "ok":
                run.status = "insufficient_data"
                missing.append(f"{domain}: {result['reason']}")
                run.output = {"reason": result["reason"]}
            else:
                metrics = result["metrics"]
                sources, record_ids = _sources(domain, tools)
                coverage = metrics.get("comparable_fraction", metrics.get("observed_fraction"))
                if domain == "flood":
                    coverage = next((e.quality_components["data_coverage"] for e in evidence
                                     if e.domain == "water"), None)
                quality, parts = quality_score(sources, coverage)
                item = Evidence(
                    id=f"EV-{len(evidence) + 1:02d}", domain=domain,
                    kind="context" if domain in ("wildlife", "infrastructure") else "measurement",
                    statement=_statement(domain, metrics), metrics=metrics, sources=sources,
                    source_record_ids=record_ids, period=f"{req.start}/{req.end}",
                    pipeline_version=result["parameters"]["version"], quality=quality,
                    quality_components=parts, limitations=result.get("limitations", []))
                evidence.append(item)
                run.output = {"evidence_id": item.id, "metrics": metrics}
                layers[domain] = result.get("features", [])
                if result.get("series"):
                    series["rainfall_mm"] = {"years": result["series_years"],
                                             "values": result["series"]}
        except (SourceError, OSError) as exc:
            # A provider outage degrades the investigation instead of aborting it.
            message = str(exc) if isinstance(exc, SourceError) else "raster read failed"
            run.status, run.error = "failed", message
            missing.append(f"{domain}: {message}")
        except Exception as exc:  # noqa: BLE001 - keep other agents running, record it
            log.exception("%s failed", run.agent)
            run.status, run.error = "failed", f"internal error ({type(exc).__name__})"
            missing.append(f"{domain}: internal error")
        run.finished_at = datetime.now(timezone.utc).isoformat()
        progress(run.agent, run.status)
        return {"queue": rest, "runs": state["runs"] + [run], "evidence": evidence,
                "missing": missing, "layers": layers, "series": series}

    def judge(state: State) -> dict:
        progress("evidence_agent", "evaluating hypotheses")
        hypotheses = evaluate(state["evidence"])
        valid = {e.id for e in state["evidence"]}
        for h in hypotheses:  # reference integrity
            assert all(x["evidence_id"] in valid for x in h["supporting"] + h["contradicting"])
        run = AgentRun(agent="evidence_agent", output={
            "hypotheses": [{"key": h["key"], "status": h["status"]} for h in hypotheses]})
        run.finished_at = datetime.now(timezone.utc).isoformat()
        return {"result": {"hypotheses": hypotheses}, "runs": state["runs"] + [run]}

    def reporter(state: State) -> dict:
        progress("report_agent", "writing report")
        report, run = build_report(req, state["evidence"], state["result"]["hypotheses"],
                                   state["missing"])
        run.finished_at = datetime.now(timezone.utc).isoformat()
        return {"result": {**state["result"], "report": report}, "runs": state["runs"] + [run]}

    def route(state: State) -> str:
        return "specialist" if state["queue"] else "evidence"

    graph = StateGraph(State)
    graph.add_node("orchestrator", orchestrator)
    graph.add_node("specialist", specialist)
    graph.add_node("evidence", judge)
    graph.add_node("report", reporter)
    graph.add_edge(START, "orchestrator")
    graph.add_conditional_edges("orchestrator", route, ["specialist", "evidence"])
    graph.add_conditional_edges("specialist", route, ["specialist", "evidence"])
    graph.add_edge("evidence", "report")
    graph.add_edge("report", END)
    return graph.compile()


def run_investigation(req: InvestigationRequest, tools: Toolbox | None = None,
                      progress: Progress = lambda agent, message: None) -> InvestigationResult:
    tools = tools or Toolbox(req)
    state: State = {"queue": [], "runs": [], "evidence": [], "missing": [], "layers": {},
                    "series": {}, "result": {}}
    final = build_graph(req, tools, progress).invoke(state, {"recursion_limit": 40})
    scenes = {s.external_id: s for s in tools.scenes()}
    return InvestigationResult(
        agent_runs=final["runs"], evidence=final["evidence"],
        hypotheses=final["result"]["hypotheses"], missing=final["missing"],
        layers=final["layers"], series=final["series"],
        scenes=[s.model_dump() for s in scenes.values()], report=final["result"]["report"])
