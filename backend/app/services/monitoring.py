"""Scheduled monitoring: check for new imagery, investigate, evaluate alert rules."""
import logging
from datetime import date, timedelta

from sqlalchemy import select

from earthsentinel_engine.data_sources.base import SourceError
from earthsentinel_engine.data_sources.nasa_hls import HLSAdapter

from .. import models as m
from ..db import SessionLocal
from ..util import to_geojson

log = logging.getLogger(__name__)
WINDOW_DAYS = 60
OPERATORS = {"gt": lambda v, t: v > t, "lt": lambda v, t: v < t}


def evaluate_rules(db, inv: m.Investigation) -> int:
    rules = db.scalars(select(m.AlertRule).where(
        m.AlertRule.region_id == inv.region_id, m.AlertRule.owner_id == inv.owner_id,
        m.AlertRule.active.is_(True))).all()
    evidence = {e.domain: e.data for e in db.scalars(
        select(m.EvidenceItem).where(m.EvidenceItem.investigation_id == inv.id))}
    raised = 0
    for rule in rules:
        value = evidence.get(rule.domain, {}).get("metrics", {}).get(rule.metric)
        if not isinstance(value, (int, float)) or not OPERATORS[rule.operator](value,
                                                                              rule.threshold):
            continue
        sign = ">" if rule.operator == "gt" else "<"
        alert = m.Alert(
            rule_id=rule.id, owner_id=rule.owner_id, investigation_id=inv.id, value=value,
            message=f"{rule.domain}.{rule.metric} = {value} ({sign} {rule.threshold}) "
                    f"for {inv.start_date} to {inv.end_date}")
        db.add(alert)
        db.flush()
        db.add(m.NotificationDelivery(alert_id=alert.id))
        raised += 1
    db.commit()
    return raised


def due_monitors(db) -> list[m.MonitoredRegion]:
    rows = db.scalars(select(m.MonitoredRegion).where(m.MonitoredRegion.active.is_(True))).all()
    return [r for r in rows if r.last_run_at is None
            or m.now() - r.last_run_at >= timedelta(days=r.interval_days)]


def run_due(dispatch, hls=None) -> int:
    """Queue an investigation for every due region that has newer imagery than last time."""
    queued = 0
    with SessionLocal() as db:
        for monitor in due_monitors(db):
            region = db.get(m.Region, monitor.region_id)
            end = date.today()
            start = end - timedelta(days=WINDOW_DAYS)
            try:
                scenes = (hls or HLSAdapter()).search(to_geojson(region.geometry), start, end)
            except SourceError as exc:
                log.warning("monitor %s: %s", monitor.id, exc)
                continue  # stays due; retried on the next tick
            newest = max((s.observed_at for s in scenes), default=None)
            monitor.last_run_at = m.now()
            if not newest or newest == monitor.last_observation:
                db.commit()
                continue
            monitor.last_observation = newest
            inv = m.Investigation(
                owner_id=monitor.owner_id, region_id=region.id, status="queued",
                title=f"Monitoring: {region.name} to {end}", start_date=start, end_date=end,
                params={})
            db.add(inv)
            db.commit()
            dispatch("investigation", str(inv.id))
            queued += 1
    return queued
