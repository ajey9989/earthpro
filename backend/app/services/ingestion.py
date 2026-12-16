"""Ingestion lifecycle:
DISCOVERED -> QUEUED -> DOWNLOADING -> VALIDATING -> PREPROCESSING -> READY
(or FAILED_RETRYABLE / FAILED_PERMANENT). Raster pixels stay in the provider's COGs and
are read on demand, so only metadata and asset references are stored.
"""
import logging
import uuid
from datetime import date, datetime

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert

from earthsentinel_engine.data_sources.base import Observation, SourceError
from earthsentinel_engine.data_sources.registry import ADAPTERS

from .. import models as m
from ..db import SessionLocal
from ..util import to_geojson, to_wkb

log = logging.getLogger(__name__)
MAX_ATTEMPTS = 3


def sync_sources(db) -> None:
    for _key, adapter in ADAPTERS.items():
        values = adapter.info.model_dump()
        db.execute(insert(m.DataSource).values(**values).on_conflict_do_update(
            index_elements=["key"], set_={k: v for k, v in values.items() if k != "key"}))
    db.commit()


def upsert_scene(db, data: dict) -> bool:
    """Insert a scene once. Returns False for duplicates."""
    obs = Observation(**data)
    scene_id = db.execute(insert(m.SatelliteScene).values(
        id=uuid.uuid4(), source_key=obs.source, external_id=obs.external_id,
        observed_at=datetime.fromisoformat(obs.observed_at.replace("Z", "+00:00")),
        footprint=to_wkb(obs.geometry), licence=obs.licence, checksum=obs.checksum,
        cloud_cover=obs.measurements.get("cloud_cover_percent"),
        meta=obs.provider_metadata,
    ).on_conflict_do_nothing(index_elements=["source_key", "external_id"])
     .returning(m.SatelliteScene.id)).scalar()
    if not scene_id:
        return False
    for name, uri in obs.assets.items():
        db.add(m.DatasetAsset(scene_id=scene_id, name=name, uri=uri))
    return True


def _store(db, obs: Observation) -> int:
    """Persist one observation; returns the number of new rows."""
    if obs.observation_type == "satellite_scene":
        return int(upsert_scene(db, obs.model_dump()))
    if obs.observation_type == "species_occurrence":
        stmt = insert(m.SpeciesObservation).values(
            id=uuid.uuid4(), source_key=obs.source, external_id=obs.external_id,
            species=obs.measurements.get("species"), observed_on=obs.observed_at[:10],
            geometry=to_wkb(obs.geometry), licence=obs.licence,
            sensitive=bool(obs.measurements.get("sensitive")))
        stmt = stmt.on_conflict_do_nothing().returning(m.SpeciesObservation.id)
        return int(db.execute(stmt).scalar() is not None)
    added = 0
    for variable, value in obs.measurements.items():
        if value is None:
            continue
        stmt = insert(m.EnvironmentalMeasurement).values(
            id=uuid.uuid4(), source_key=obs.source, external_id=obs.external_id,
            variable=variable, observed_on=obs.observed_at[:10], value=value,
            geometry=to_wkb(obs.geometry)).on_conflict_do_nothing()
        added += int(db.execute(stmt.returning(m.EnvironmentalMeasurement.id)).scalar()
                     is not None)
    return added


def execute(job_id: str, adapter=None) -> None:
    with SessionLocal() as db:
        job = db.get(m.IngestionJob, uuid.UUID(job_id))
        if not job or job.status not in ("QUEUED", "FAILED_RETRYABLE"):
            return

        def move(status: str) -> None:
            job.status = status
            job.history = [*job.history, {"status": status, "at": m.now().isoformat()}]
            db.commit()

        job.attempts += 1
        try:
            region = db.get(m.Region, job.region_id)
            move("DOWNLOADING")
            source = adapter or ADAPTERS[job.source_key]()
            found = source.search(to_geojson(region.geometry),
                                  date.fromisoformat(job.params["start"]),
                                  date.fromisoformat(job.params["end"]))
            move("VALIDATING")
            valid = [o for o in found if o.geometry and o.external_id and o.licence]
            move("PREPROCESSING")
            added = 0
            for obs in valid:
                new = _store(db, obs)
                added += new
                job.duplicates += int(new == 0)
            job.records, job.error = added, None
            move("READY")
        except SourceError as exc:
            db.rollback()
            job.error = str(exc)
            retry = exc.retryable and job.attempts < MAX_ATTEMPTS
            move("FAILED_RETRYABLE" if retry else "FAILED_PERMANENT")
        except Exception as exc:  # noqa: BLE001
            log.exception("ingestion %s failed", job_id)
            db.rollback()
            job.error = f"internal error ({type(exc).__name__})"
            move("FAILED_PERMANENT")


def retryable_jobs(db) -> list[str]:
    return [str(i) for i in db.scalars(
        select(m.IngestionJob.id).where(m.IngestionJob.status == "FAILED_RETRYABLE"))]
