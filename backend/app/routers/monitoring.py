import uuid

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from .. import models as m
from .. import schemas as s
from ..db import get_db
from ..security import current_user, writer
from ..util import audit, owned, paginate, row_dict

router = APIRouter(tags=["monitoring"])


@router.post("/monitoring/rules", status_code=201)
def create_rule(body: s.RuleIn, user: m.User = Depends(writer), db: Session = Depends(get_db)):
    owned(db, m.Region, body.region_id, user)
    monitor = db.scalar(select(m.MonitoredRegion).where(
        m.MonitoredRegion.region_id == body.region_id))
    if monitor:
        monitor.interval_days, monitor.active = body.interval_days, True
    else:
        db.add(m.MonitoredRegion(region_id=body.region_id, owner_id=user.id,
                                 interval_days=body.interval_days))
    rule = m.AlertRule(owner_id=user.id, **body.model_dump(exclude={"interval_days"}))
    db.add(rule)
    db.flush()
    audit(db, user, "create_alert_rule", rule.id)
    db.commit()
    return row_dict(rule)


@router.get("/monitoring/rules")
def rules(user: m.User = Depends(current_user), db: Session = Depends(get_db)):
    return [row_dict(r) for r in db.scalars(select(m.AlertRule).where(
        m.AlertRule.owner_id == user.id).order_by(m.AlertRule.created_at.desc()))]


@router.patch("/monitoring/rules/{rule_id}")
def update_rule(rule_id: uuid.UUID, body: s.RulePatch, user: m.User = Depends(writer),
                db: Session = Depends(get_db)):
    rule = owned(db, m.AlertRule, rule_id, user)
    for key, value in body.model_dump(exclude_none=True).items():
        setattr(rule, key, value)
    db.commit()
    return row_dict(rule)


@router.get("/alerts")
def alerts(status: str | None = None, limit: int = Query(50, ge=1, le=200),
           offset: int = Query(0, ge=0), user: m.User = Depends(current_user),
           db: Session = Depends(get_db)):
    query = select(m.Alert).where(m.Alert.owner_id == user.id).order_by(
        m.Alert.created_at.desc())
    if status:
        query = query.where(m.Alert.status == status)
    return paginate(db, query, limit, offset, row_dict)


@router.patch("/alerts/{alert_id}")
def update_alert(alert_id: uuid.UUID, body: s.AlertPatch, user: m.User = Depends(current_user),
                 db: Session = Depends(get_db)):
    alert = owned(db, m.Alert, alert_id, user)
    alert.status = body.status
    db.commit()
    return row_dict(alert)


@router.get("/overview")
def overview(user: m.User = Depends(current_user), db: Session = Depends(get_db)):
    def count(model, *where):
        query = select(func.count()).select_from(model).where(*where)
        if user.role != "admin":
            query = query.where(model.owner_id == user.id)
        return db.scalar(query)

    events = select(m.ChangeEvent, m.Region.name).join(
        m.Region, m.Region.id == m.ChangeEvent.region_id)
    if user.role != "admin":
        events = events.where(m.Region.owner_id == user.id)
    anomalies = db.execute(events.order_by(m.ChangeEvent.period_end.desc(),
                                           m.ChangeEvent.area_ha.desc()).limit(10))
    scenes = db.scalars(select(m.SatelliteScene)
                        .order_by(m.SatelliteScene.observed_at.desc()).limit(8))
    return {
        "regions": count(m.Region),
        "monitored_regions": count(m.MonitoredRegion, m.MonitoredRegion.active.is_(True)),
        "active_investigations": count(m.Investigation,
                                       m.Investigation.status.in_(["queued", "running"])),
        "completed_investigations": count(m.Investigation,
                                          m.Investigation.status == "completed"),
        "new_alerts": count(m.Alert, m.Alert.status == "new"),
        "anomalies": [{"kind": e.kind, "area_ha": e.area_ha, "region": name,
                       "end": e.period_end, "investigation_id": e.investigation_id}
                      for e, name in anomalies],
        "latest_scenes": [row_dict(x, "footprint", "meta") for x in scenes],
    }
