import uuid

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from earthsentinel_engine.ml import forecasting
from earthsentinel_engine.simulation import VERSION as SIM_VERSION

from .. import models as m
from .. import schemas as s
from .. import tasks
from ..db import get_db
from ..security import current_user, writer
from ..util import owned, row_dict
from .investigations import create_row, start

router = APIRouter(prefix="/analysis", tags=["analysis"])
KINDS = {
    "vegetation": ["vegetation"], "water": ["water"], "climate": ["climate"],
    "flood": ["water", "climate", "flood"], "habitat": ["habitat", "wildlife"],
    "change-detection": ["vegetation", "water"],
}


@router.post("/forecast")
def forecast(body: s.ForecastIn, user: m.User = Depends(writer), db: Session = Depends(get_db)):
    result = forecasting.forecast(body.values, body.horizon)
    if result["status"] == "ok":
        model = db.scalar(select(m.ModelRegistry).where(
            m.ModelRegistry.version == forecasting.VERSION))
        if model:
            db.add(m.ModelPrediction(owner_id=user.id, model_id=model.id,
                                     inputs=body.model_dump(), output=result))
            db.commit()
    return result


@router.post("/simulate", status_code=202)
def simulate(body: s.SimulationIn, user: m.User = Depends(writer),
             db: Session = Depends(get_db)):
    owned(db, m.Region, body.region_id, user)
    if body.end < body.start or (body.end - body.start).days > 200:
        raise HTTPException(422, "Window must be 0 to 200 days")
    run = m.ProcessingRun(owner_id=user.id, region_id=body.region_id, kind="simulation",
                          pipeline_version=SIM_VERSION,
                          parameters=body.model_dump(mode="json", exclude={"region_id"}))
    db.add(run)
    db.commit()
    tasks.dispatch("simulation", str(run.id))
    return row_dict(run)


@router.get("/jobs/{job_id}")
def job(job_id: uuid.UUID, user: m.User = Depends(current_user), db: Session = Depends(get_db)):
    run = db.get(m.ProcessingRun, job_id)
    if run:
        return row_dict(owned(db, m.ProcessingRun, job_id, user))
    inv = owned(db, m.Investigation, job_id, user)
    return {"id": inv.id, "kind": "analysis", "status": inv.status, "error": inv.error}


@router.post("/{kind}", status_code=202)
def analyse(kind: str, body: s.AnalysisIn, user: m.User = Depends(writer),
            db: Session = Depends(get_db)):
    if kind not in KINDS:
        raise HTTPException(404, "Unknown analysis type")
    inv = create_row(db, user, body.region_id, f"{kind} analysis {body.start} to {body.end}",
                     body.start, body.end, KINDS[kind], body.baseline_years, body.max_scenes)
    start(db, inv)
    return {"job_id": inv.id, "status": inv.status}
