"""Run the engine for one investigation and persist everything it produced."""
import logging
import uuid

from sqlalchemy import delete

from earthsentinel_engine.agents.graph import run_investigation
from earthsentinel_engine.agents.schemas import InvestigationRequest, InvestigationResult
from earthsentinel_engine.data_sources.base import SourceError
from earthsentinel_engine.environmental.composite import PIPELINE_VERSION

from .. import models as m
from .. import storage
from ..db import SessionLocal
from ..util import to_geojson, to_wkb
from .ingestion import upsert_scene

log = logging.getLogger(__name__)


def build_request(inv: m.Investigation, region: m.Region) -> InvestigationRequest:
    return InvestigationRequest(geometry=to_geojson(region.geometry), start=inv.start_date,
                                end=inv.end_date, **inv.params)


def persist(db, inv: m.Investigation, result: InvestigationResult) -> None:
    for model in (m.EvidenceItem, m.HypothesisRow, m.AgentRunRow, m.ChangeEvent,
                  m.HabitatPatch, m.Report):
        db.execute(delete(model).where(model.investigation_id == inv.id))

    codes: dict[str, uuid.UUID] = {}
    for e in result.evidence:
        row = m.EvidenceItem(id=uuid.uuid4(), investigation_id=inv.id, code=e.id,
                             domain=e.domain, quality=e.quality, data=e.model_dump())
        codes[e.id] = row.id
        db.add(row)
    db.flush()
    for h in result.hypotheses:
        row = m.HypothesisRow(id=uuid.uuid4(), investigation_id=inv.id, key=h["key"],
                              statement=h["statement"], status=h["status"],
                              support_score=h["support_score"], data=h)
        db.add(row)
        db.flush()
        for stance in ("supporting", "contradicting"):
            for link in h[stance]:
                db.add(m.HypothesisEvidence(
                    hypothesis_id=row.id, evidence_id=codes[link["evidence_id"]],
                    rule=link["rule"], stance=stance, weight=link["weight"]))
    for run in result.agent_runs:
        db.add(m.AgentRunRow(investigation_id=inv.id, agent=run.agent, model=run.model,
                             prompt_version=run.prompt_version, status=run.status,
                             data=run.model_dump(mode="json")))
    for features in result.layers.values():
        for f in features:
            props = f["properties"]
            if props["kind"] == "habitat_patch":
                db.add(m.HabitatPatch(investigation_id=inv.id, geometry=to_wkb(f["geometry"]),
                                      area_ha=props["area_ha"]))
            elif props["kind"] in ("vegetation_decline", "water_gain", "water_loss",
                                   "potential_inundation"):
                db.add(m.ChangeEvent(
                    investigation_id=inv.id, region_id=inv.region_id, kind=props["kind"],
                    geometry=to_wkb(f["geometry"]), area_ha=props["area_ha"],
                    period_start=inv.start_date, period_end=inv.end_date))
    for scene in result.scenes:
        upsert_scene(db, scene)
    db.add(m.ProcessingRun(
        owner_id=inv.owner_id, region_id=inv.region_id, investigation_id=inv.id,
        kind="investigation", status="completed", pipeline_version=PIPELINE_VERSION,
        parameters=inv.params, result={"scene_ids": [s["external_id"] for s in result.scenes]}))
    report = m.Report(id=uuid.uuid4(), investigation_id=inv.id, content=result.report)
    report.artifact_uri = storage.put_json(f"reports/{report.id}.json", result.report)
    db.add(report)
    inv.layers, inv.series, inv.missing = result.layers, result.series, result.missing


def execute(investigation_id: str, tools_factory=None) -> None:
    """Background entry point. Status: queued -> running -> completed | failed | cancelled."""
    with SessionLocal() as db:
        inv = db.get(m.Investigation, uuid.UUID(investigation_id))
        if not inv or inv.status != "queued":
            return
        region = db.get(m.Region, inv.region_id)
        inv.status, inv.timeline, inv.error = "running", [], None
        db.commit()

        def progress(agent: str, message: str) -> None:
            db.refresh(inv, ["status"])
            if inv.status == "cancelled":
                raise InterruptedError
            inv.timeline = [*inv.timeline,
                            {"agent": agent, "message": message, "at": m.now().isoformat()}]
            db.commit()

        try:
            request = build_request(inv, region)
            tools = tools_factory(request) if tools_factory else None
            result = run_investigation(request, tools, progress)
            db.refresh(inv, ["status"])
            if inv.status == "cancelled":
                return
            persist(db, inv, result)
            inv.status = "completed" if result.evidence else "failed"
            if not result.evidence:
                inv.error = "No evidence could be produced; see missing data."
        except InterruptedError:
            db.rollback()
            return
        except (SourceError, ValueError) as exc:
            db.rollback()
            inv.status, inv.error = "failed", str(exc)
        except Exception as exc:  # noqa: BLE001
            log.exception("investigation %s failed", investigation_id)
            db.rollback()
            inv.status, inv.error = "failed", f"internal error ({type(exc).__name__})"
        inv.finished_at = m.now()
        db.commit()
        if inv.status == "completed":
            from .monitoring import evaluate_rules

            evaluate_rules(db, inv)
