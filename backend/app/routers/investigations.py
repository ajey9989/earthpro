import asyncio
import uuid
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Query, WebSocket, WebSocketDisconnect
from pydantic import ValidationError
from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import models as m
from .. import schemas as s
from .. import tasks
from ..config import get_settings
from ..db import SessionLocal, get_db
from ..security import current_user, require, user_from_token, writer
from ..services.investigations import build_request
from ..util import audit, owned, paginate, row_dict, to_geojson

router = APIRouter(tags=["investigations"])
REVIEWERS = ("reviewer",)
HEAVY = ("layers", "series", "timeline")
HOSTING_LIMIT_SECONDS = 310


def expire_if_abandoned(db: Session, inv: m.Investigation) -> None:
    """A serverless function killed at its time limit cannot record its own failure."""
    if get_settings().task_mode != "request" or inv.status != "running" or not inv.timeline:
        return
    last = datetime.fromisoformat(inv.timeline[-1]["at"])
    if (m.now() - last).total_seconds() > HOSTING_LIMIT_SECONDS:
        inv.status, inv.finished_at = "failed", m.now()
        inv.error = "Exceeded the hosting time limit; try a smaller region or fewer years."
        db.commit()


def get_investigation(db, investigation_id, user):
    return owned(db, m.Investigation, investigation_id, user, also=REVIEWERS)


def create_row(db: Session, user: m.User, region_id, title, start, end, domains,
               baseline_years, max_scenes) -> m.Investigation:
    region = owned(db, m.Region, region_id, user)
    params = {"baseline_years": baseline_years, "max_scenes": max_scenes}
    if domains:
        params["domains"] = domains
    inv = m.Investigation(owner_id=user.id, region_id=region.id, start_date=start,
                          end_date=end, params=params,
                          title=title or f"{region.name}: {start} to {end}")
    try:
        build_request(inv, region)  # validate before persisting
    except ValidationError as exc:
        raise HTTPException(422, "; ".join(e["msg"] for e in exc.errors())) from exc
    db.add(inv)
    db.flush()
    audit(db, user, "create_investigation", inv.id)
    db.commit()
    return inv


def start(db: Session, inv: m.Investigation) -> None:
    if inv.status in ("queued", "running"):
        raise HTTPException(409, "Investigation is already in progress")
    inv.status = "queued"
    db.commit()
    tasks.dispatch("investigation", str(inv.id))


@router.post("/investigations", status_code=201)
def create(body: s.InvestigationIn, user: m.User = Depends(writer),
           db: Session = Depends(get_db)):
    inv = create_row(db, user, body.region_id, body.title, body.start, body.end, body.domains,
                     body.baseline_years, body.max_scenes)
    return row_dict(inv, *HEAVY)


@router.get("/investigations")
def index(status: str | None = None, region_id: uuid.UUID | None = None,
          limit: int = Query(50, ge=1, le=200), offset: int = Query(0, ge=0),
          user: m.User = Depends(current_user), db: Session = Depends(get_db)):
    query = select(m.Investigation).order_by(m.Investigation.created_at.desc())
    if user.role not in ("admin", *REVIEWERS):
        query = query.where(m.Investigation.owner_id == user.id)
    if status:
        query = query.where(m.Investigation.status == status)
    if region_id:
        query = query.where(m.Investigation.region_id == region_id)
    return paginate(db, query, limit, offset, lambda r: row_dict(r, *HEAVY))


@router.get("/investigations/{investigation_id}")
def read(investigation_id: uuid.UUID, user: m.User = Depends(current_user),
         db: Session = Depends(get_db)):
    inv = get_investigation(db, investigation_id, user)
    expire_if_abandoned(db, inv)
    region = db.get(m.Region, inv.region_id)
    report = db.scalar(select(m.Report).where(m.Report.investigation_id == inv.id))
    runs = db.scalars(select(m.AgentRunRow).where(m.AgentRunRow.investigation_id == inv.id)
                      .order_by(m.AgentRunRow.created_at))
    return {**row_dict(inv), "report_id": report.id if report else None,
            "region": {"name": region.name, "geometry": to_geojson(region.geometry),
                       "area_ha": region.area_ha},
            "agent_runs": [r.data for r in runs]}


@router.post("/investigations/{investigation_id}/start", status_code=202)
def start_one(investigation_id: uuid.UUID, user: m.User = Depends(writer),
              db: Session = Depends(get_db)):
    inv = owned(db, m.Investigation, investigation_id, user)
    start(db, inv)
    return {"id": inv.id, "status": inv.status}


@router.post("/investigations/{investigation_id}/cancel")
def cancel(investigation_id: uuid.UUID, user: m.User = Depends(writer),
           db: Session = Depends(get_db)):
    inv = owned(db, m.Investigation, investigation_id, user)
    if inv.status not in ("created", "queued", "running"):
        raise HTTPException(409, f"Cannot cancel a {inv.status} investigation")
    inv.status = "cancelled"
    audit(db, user, "cancel_investigation", inv.id)
    db.commit()
    return {"id": inv.id, "status": inv.status}


@router.get("/investigations/{investigation_id}/timeline")
def timeline(investigation_id: uuid.UUID, user: m.User = Depends(current_user),
             db: Session = Depends(get_db)):
    inv = get_investigation(db, investigation_id, user)
    return {"status": inv.status, "events": inv.timeline}


@router.get("/investigations/{investigation_id}/evidence")
def evidence(investigation_id: uuid.UUID, user: m.User = Depends(current_user),
             db: Session = Depends(get_db)):
    inv = get_investigation(db, investigation_id, user)
    return [r.data for r in db.scalars(select(m.EvidenceItem).where(
        m.EvidenceItem.investigation_id == inv.id).order_by(m.EvidenceItem.code))]


@router.get("/investigations/{investigation_id}/hypotheses")
def hypotheses(investigation_id: uuid.UUID, user: m.User = Depends(current_user),
               db: Session = Depends(get_db)):
    inv = get_investigation(db, investigation_id, user)
    return [r.data for r in db.scalars(select(m.HypothesisRow).where(
        m.HypothesisRow.investigation_id == inv.id)
        .order_by(m.HypothesisRow.support_score.desc()))]


@router.get("/investigations/{investigation_id}/scenes")
def used_scenes(investigation_id: uuid.UUID, user: m.User = Depends(current_user),
                db: Session = Depends(get_db)):
    """Satellite scenes read by the latest run, for before/after inspection."""
    inv = get_investigation(db, investigation_id, user)
    run = db.scalar(select(m.ProcessingRun).where(m.ProcessingRun.investigation_id == inv.id)
                    .order_by(m.ProcessingRun.created_at.desc()).limit(1))
    ids = run.result.get("scene_ids", []) if run else []
    rows = db.scalars(select(m.SatelliteScene).where(m.SatelliteScene.external_id.in_(ids))
                      .order_by(m.SatelliteScene.observed_at))
    return [{"external_id": r.external_id, "observed_at": r.observed_at,
             "provider_metadata": r.meta,
             "measurements": {"cloud_cover_percent": r.cloud_cover}} for r in rows]


def get_report(db, report_id, user):
    report = db.get(m.Report, report_id)
    if not report:
        raise HTTPException(404, "Report not found")
    get_investigation(db, report.investigation_id, user)
    return report


@router.get("/reports")
def reports(limit: int = Query(50, ge=1, le=200), offset: int = Query(0, ge=0),
            user: m.User = Depends(current_user), db: Session = Depends(get_db)):
    query = select(m.Report).join(m.Investigation,
                                  m.Investigation.id == m.Report.investigation_id)
    if user.role not in ("admin", *REVIEWERS):
        query = query.where(m.Investigation.owner_id == user.id)
    return paginate(db, query.order_by(m.Report.created_at.desc()), limit, offset,
                    lambda r: {**row_dict(r, "content", "artifact_uri"),
                               "title": r.content.get("title")})


@router.get("/reports/{report_id}")
def report(report_id: uuid.UUID, user: m.User = Depends(current_user),
           db: Session = Depends(get_db)):
    row = get_report(db, report_id, user)
    reviews = db.scalars(select(m.ReportReview).where(m.ReportReview.report_id == row.id)
                         .order_by(m.ReportReview.created_at))
    return {**row_dict(row, "artifact_uri"), "reviews": [row_dict(r) for r in reviews]}


@router.post("/reports/{report_id}/review")
def review(report_id: uuid.UUID, body: s.ReviewIn,
           user: m.User = Depends(require("admin", "reviewer")),
           db: Session = Depends(get_db)):
    row = get_report(db, report_id, user)
    row.review_status = body.decision
    db.add(m.ReportReview(report_id=row.id, reviewer_id=user.id, decision=body.decision,
                          comment=body.comment))
    audit(db, user, "review_report", row.id)
    db.commit()
    return {"id": row.id, "review_status": row.review_status}


ws_router = APIRouter()


@ws_router.websocket("/ws/investigations/{investigation_id}")
async def stream(websocket: WebSocket, investigation_id: uuid.UUID):
    """Client sends its access token as the first message (never in the URL)."""
    await websocket.accept()
    try:
        token = await asyncio.wait_for(websocket.receive_text(), 10)
        sent = 0
        while True:
            with SessionLocal() as db:
                user = user_from_token(db, token)
                inv = db.get(m.Investigation, investigation_id)
                if not user or not inv or (inv.owner_id != user.id
                                           and user.role not in ("admin", *REVIEWERS)):
                    await websocket.close(code=4401)
                    return
                events, status = inv.timeline[sent:], inv.status
            sent += len(events)
            await websocket.send_json({"status": status, "events": events})
            if status in ("completed", "failed", "cancelled"):
                await websocket.close()
                return
            await asyncio.sleep(1.5)
    except (WebSocketDisconnect, TimeoutError):
        return
