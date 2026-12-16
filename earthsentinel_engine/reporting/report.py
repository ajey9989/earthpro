"""Structured report separating observations, interpretations and unknowns."""
from __future__ import annotations

from datetime import datetime, timezone

from ..agents import llm
from ..agents.schemas import AgentRun, InvestigationRequest
from ..data_sources.registry import ADAPTERS
from ..evidence.engine import Evidence


def build_report(req: InvestigationRequest, evidence: list[Evidence], hypotheses: list[dict],
                 missing: list[str]) -> tuple[dict, AgentRun]:
    used = sorted({s for e in evidence for s in e.sources})
    observations = [{"evidence_id": e.id, "domain": e.domain, "type": e.kind,
                     "statement": e.statement, "quality": e.quality} for e in evidence]
    if evidence:
        lead = [h for h in hypotheses if h["status"] == "supported"]
        summary = f"{len(evidence)} evidence items for {req.start} to {req.end}. " + (
            "Possible explanation(s) with support: " + " ".join(h["statement"] for h in lead)
            if lead else "No explanation reaches the support threshold.")
    else:
        summary = "No evidence could be produced; see missing data."
    payload = {"observations": observations, "missing": missing,
               "hypotheses": [{k: h[k] for k in ("statement", "status", "support_score")}
                              for h in hypotheses]}
    narrative, error = llm.narrate(payload) if evidence else (None, "no evidence")
    report = {
        "title": f"Environmental investigation, {req.start} to {req.end}",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "summary": summary,
        "narrative": narrative,
        "narrative_source": "llm (validated)" if narrative else "none",
        "observations": observations,
        "interpretations": hypotheses,
        "missing_data": missing,
        "limitations": sorted({x for e in evidence for x in e.limitations}),
        "attribution": [{"source": ADAPTERS[s].info.name, "licence": ADAPTERS[s].info.licence,
                         "attribution": ADAPTERS[s].info.attribution}
                        for s in used if s in ADAPTERS],
        "disclaimer": "Support scores are rule-based weightings, not probabilities. "
                      "This is not an official warning or a proof of cause.",
    }
    run = AgentRun(agent="report_agent", output={"observations": len(observations)},
                   model=llm.MODEL if narrative else "deterministic",
                   prompt_version=llm.PROMPT_VERSION if narrative else None)
    if error and error not in ("disabled", "no evidence"):
        run.error = f"narrative rejected: {error}"
    return report, run
