import uuid

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from earthsentinel_engine.data_sources.base import SourceError
from earthsentinel_engine.data_sources.nasa_hls import HLSAdapter

from .. import models as m
from .. import schemas as s
from .. import tasks
from ..db import get_db
from ..security import current_user, writer
from ..util import owned, paginate, row_dict, to_geojson

router = APIRouter(prefix="/data", tags=["data"])


def get_hls() -> HLSAdapter:
    return HLSAdapter()


@router.post("/scenes/search")
def search(body: s.SceneSearch, user: m.User = Depends(current_user),
           db: Session = Depends(get_db), hls: HLSAdapter = Depends(get_hls)):
    region = owned(db, m.Region, body.region_id, user)
    if body.end < body.start or (body.end - body.start).days > 400:
        raise HTTPException(422, "Date range must be 0 to 400 days")
    try:
        found = hls.search(to_geojson(region.geometry), body.start, body.end,
                           max_cloud=body.max_cloud)
    except SourceError as exc:
        raise HTTPException(502, str(exc)) from exc
    return {"items": [o.model_dump(exclude={"assets"}) for o in found], "total": len(found)}


@router.get("/scenes")
def scenes(limit: int = Query(50, ge=1, le=200), offset: int = Query(0, ge=0),
           _: m.User = Depends(current_user), db: Session = Depends(get_db)):
    query = select(m.SatelliteScene).order_by(m.SatelliteScene.observed_at.desc())
    return paginate(db, query, limit, offset, lambda r: row_dict(r, "footprint"))


@router.get("/scenes/{scene_id}")
def scene(scene_id: uuid.UUID, _: m.User = Depends(current_user), db: Session = Depends(get_db)):
    row = db.get(m.SatelliteScene, scene_id)
    if not row:
        raise HTTPException(404, "Scene not found")
    assets = db.scalars(select(m.DatasetAsset).where(m.DatasetAsset.scene_id == row.id))
    return {**row_dict(row, "footprint"), "footprint": to_geojson(row.footprint),
            "assets": {a.name: a.uri for a in assets}}


@router.post("/ingestion", status_code=202)
def ingest(body: s.IngestionIn, user: m.User = Depends(writer), db: Session = Depends(get_db)):
    owned(db, m.Region, body.region_id, user)
    if body.end < body.start or (body.end - body.start).days > 3700:
        raise HTTPException(422, "Invalid date range")
    stamp = m.now().isoformat()
    job = m.IngestionJob(
        owner_id=user.id, region_id=body.region_id, source_key=body.source, status="QUEUED",
        history=[{"status": "DISCOVERED", "at": stamp}, {"status": "QUEUED", "at": stamp}],
        params={"start": body.start.isoformat(), "end": body.end.isoformat()})
    db.add(job)
    db.commit()
    tasks.dispatch("ingestion", str(job.id))
    return row_dict(job)


@router.get("/ingestion")
def jobs(limit: int = Query(50, ge=1, le=200), offset: int = Query(0, ge=0),
         user: m.User = Depends(current_user), db: Session = Depends(get_db)):
    query = select(m.IngestionJob).order_by(m.IngestionJob.created_at.desc())
    if user.role != "admin":
        query = query.where(m.IngestionJob.owner_id == user.id)
    return paginate(db, query, limit, offset, row_dict)


@router.get("/ingestion/{job_id}")
def job(job_id: uuid.UUID, user: m.User = Depends(current_user), db: Session = Depends(get_db)):
    return row_dict(owned(db, m.IngestionJob, job_id, user))


@router.get("/sources")
def sources(_: m.User = Depends(current_user), db: Session = Depends(get_db)):
    return [row_dict(r) for r in db.scalars(select(m.DataSource).order_by(m.DataSource.key))]


@router.get("/coverage")
def coverage(_: m.User = Depends(current_user), db: Session = Depends(get_db)):
    rows = db.execute(select(
        m.SatelliteScene.source_key, func.count(), func.min(m.SatelliteScene.observed_at),
        func.max(m.SatelliteScene.observed_at)).group_by(m.SatelliteScene.source_key))
    return [{"source": k, "scenes": n, "first": a, "latest": b} for k, n, a, b in rows]
