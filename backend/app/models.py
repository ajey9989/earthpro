"""Relational model. Geometry is stored in EPSG:4326; areas and distances are computed
geodesically or in the region's UTM zone, never in degrees."""
from __future__ import annotations

import uuid
from datetime import date, datetime, timezone

from geoalchemy2 import Geometry
from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from .db import Base

ROLES = ("admin", "researcher", "viewer", "reviewer")


def now() -> datetime:
    return datetime.now(timezone.utc)


def pk() -> Mapped[uuid.UUID]:
    return mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)


def fk(target: str, nullable: bool = False, ondelete: str = "CASCADE") -> Mapped:
    return mapped_column(UUID(as_uuid=True), ForeignKey(target, ondelete=ondelete),
                         nullable=nullable, index=True)


def created() -> Mapped[datetime]:
    return mapped_column(DateTime(timezone=True), default=now, index=True)


def json_col() -> Mapped:
    return mapped_column(JSONB, default=dict)


def geom(kind: str = "GEOMETRY", nullable: bool = False) -> Mapped:
    return mapped_column(Geometry(kind, srid=4326, spatial_index=True), nullable=nullable)


class User(Base):
    __tablename__ = "users"
    __table_args__ = (CheckConstraint("role in ('admin','researcher','viewer','reviewer')",
                                      name="ck_users_role"),)
    id: Mapped[uuid.UUID] = pk()
    email: Mapped[str] = mapped_column(String(320), unique=True, index=True)
    full_name: Mapped[str] = mapped_column(String(200), default="")
    password_hash: Mapped[str] = mapped_column(String(255))
    role: Mapped[str] = mapped_column(String(20), default="viewer")
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = created()


class RefreshToken(Base):
    __tablename__ = "refresh_tokens"
    id: Mapped[uuid.UUID] = pk()
    user_id: Mapped[uuid.UUID] = fk("users.id")
    token_hash: Mapped[str] = mapped_column(String(64), unique=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class Region(Base):
    __tablename__ = "regions"
    id: Mapped[uuid.UUID] = pk()
    owner_id: Mapped[uuid.UUID] = fk("users.id")
    name: Mapped[str] = mapped_column(String(200))
    description: Mapped[str] = mapped_column(Text, default="")
    geometry = geom("POLYGON")
    area_ha: Mapped[float] = mapped_column(Float)
    meta: Mapped[dict] = json_col()
    created_at: Mapped[datetime] = created()


class MonitoredRegion(Base):
    __tablename__ = "monitored_regions"
    __table_args__ = (UniqueConstraint("region_id"),)
    id: Mapped[uuid.UUID] = pk()
    region_id: Mapped[uuid.UUID] = fk("regions.id")
    owner_id: Mapped[uuid.UUID] = fk("users.id")
    interval_days: Mapped[int] = mapped_column(Integer, default=16)
    active: Mapped[bool] = mapped_column(Boolean, default=True)
    last_run_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    last_observation: Mapped[str | None] = mapped_column(String(40))


class DataSource(Base):
    __tablename__ = "data_sources"
    key: Mapped[str] = mapped_column(String(50), primary_key=True)
    name: Mapped[str] = mapped_column(String(200))
    url: Mapped[str] = mapped_column(String(500))
    licence: Mapped[str] = mapped_column(Text)
    attribution: Mapped[str] = mapped_column(Text)
    limitations: Mapped[str] = mapped_column(Text)
    requires_credentials: Mapped[str | None] = mapped_column(String(200))


class IngestionJob(Base):
    __tablename__ = "ingestion_jobs"
    id: Mapped[uuid.UUID] = pk()
    owner_id: Mapped[uuid.UUID] = fk("users.id")
    region_id: Mapped[uuid.UUID] = fk("regions.id")
    source_key: Mapped[str] = mapped_column(ForeignKey("data_sources.key"))
    status: Mapped[str] = mapped_column(String(30), default="DISCOVERED", index=True)
    history: Mapped[list] = mapped_column(JSONB, default=list)
    params: Mapped[dict] = json_col()
    records: Mapped[int] = mapped_column(Integer, default=0)
    duplicates: Mapped[int] = mapped_column(Integer, default=0)
    attempts: Mapped[int] = mapped_column(Integer, default=0)
    error: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = created()


class SatelliteScene(Base):
    __tablename__ = "satellite_scenes"
    __table_args__ = (UniqueConstraint("source_key", "external_id"),)
    id: Mapped[uuid.UUID] = pk()
    source_key: Mapped[str] = mapped_column(ForeignKey("data_sources.key"))
    external_id: Mapped[str] = mapped_column(String(200))
    observed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    footprint = geom()
    cloud_cover: Mapped[float | None] = mapped_column(Float)
    licence: Mapped[str] = mapped_column(Text)
    checksum: Mapped[str] = mapped_column(String(64))
    meta: Mapped[dict] = json_col()


class DatasetAsset(Base):
    __tablename__ = "dataset_assets"
    __table_args__ = (UniqueConstraint("scene_id", "name"),)
    id: Mapped[uuid.UUID] = pk()
    scene_id: Mapped[uuid.UUID] = fk("satellite_scenes.id")
    name: Mapped[str] = mapped_column(String(50))
    uri: Mapped[str] = mapped_column(Text)


class Investigation(Base):
    __tablename__ = "investigations"
    id: Mapped[uuid.UUID] = pk()
    owner_id: Mapped[uuid.UUID] = fk("users.id")
    region_id: Mapped[uuid.UUID] = fk("regions.id")
    title: Mapped[str] = mapped_column(String(300))
    status: Mapped[str] = mapped_column(String(20), default="created", index=True)
    start_date: Mapped[date] = mapped_column(Date)
    end_date: Mapped[date] = mapped_column(Date)
    params: Mapped[dict] = json_col()
    layers: Mapped[dict] = json_col()
    series: Mapped[dict] = json_col()
    missing: Mapped[list] = mapped_column(JSONB, default=list)
    timeline: Mapped[list] = mapped_column(JSONB, default=list)
    error: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = created()
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class ProcessingRun(Base):
    __tablename__ = "processing_runs"
    id: Mapped[uuid.UUID] = pk()
    owner_id: Mapped[uuid.UUID] = fk("users.id")
    region_id: Mapped[uuid.UUID | None] = fk("regions.id", nullable=True)
    investigation_id: Mapped[uuid.UUID | None] = fk("investigations.id", nullable=True)
    kind: Mapped[str] = mapped_column(String(50))
    status: Mapped[str] = mapped_column(String(20), default="queued", index=True)
    pipeline_version: Mapped[str] = mapped_column(String(80))
    parameters: Mapped[dict] = json_col()
    result: Mapped[dict] = json_col()
    created_at: Mapped[datetime] = created()


class ChangeEvent(Base):
    __tablename__ = "change_events"
    id: Mapped[uuid.UUID] = pk()
    investigation_id: Mapped[uuid.UUID] = fk("investigations.id")
    region_id: Mapped[uuid.UUID] = fk("regions.id")
    kind: Mapped[str] = mapped_column(String(50), index=True)
    geometry = geom()
    area_ha: Mapped[float] = mapped_column(Float)
    period_start: Mapped[date] = mapped_column(Date)
    period_end: Mapped[date] = mapped_column(Date)


class HabitatPatch(Base):
    __tablename__ = "habitat_patches"
    id: Mapped[uuid.UUID] = pk()
    investigation_id: Mapped[uuid.UUID] = fk("investigations.id")
    geometry = geom()
    area_ha: Mapped[float] = mapped_column(Float)


class SpeciesObservation(Base):
    __tablename__ = "species_observations"
    __table_args__ = (UniqueConstraint("source_key", "external_id"),)
    id: Mapped[uuid.UUID] = pk()
    source_key: Mapped[str] = mapped_column(ForeignKey("data_sources.key"))
    external_id: Mapped[str] = mapped_column(String(100))
    species: Mapped[str | None] = mapped_column(String(300), index=True)
    observed_on: Mapped[str] = mapped_column(String(10))
    geometry = geom("POINT")  # generalised before storage
    sensitive: Mapped[bool] = mapped_column(Boolean, default=False)
    licence: Mapped[str] = mapped_column(Text)


class EnvironmentalMeasurement(Base):
    __tablename__ = "environmental_measurements"
    __table_args__ = (UniqueConstraint("source_key", "external_id", "variable"),)
    id: Mapped[uuid.UUID] = pk()
    source_key: Mapped[str] = mapped_column(ForeignKey("data_sources.key"))
    external_id: Mapped[str] = mapped_column(String(150))
    variable: Mapped[str] = mapped_column(String(60), index=True)
    observed_on: Mapped[str] = mapped_column(String(10), index=True)
    value: Mapped[float] = mapped_column(Float)
    geometry = geom("POINT")


class AgentRunRow(Base):
    __tablename__ = "agent_runs"
    id: Mapped[uuid.UUID] = pk()
    investigation_id: Mapped[uuid.UUID] = fk("investigations.id")
    agent: Mapped[str] = mapped_column(String(60))
    model: Mapped[str] = mapped_column(String(80))
    prompt_version: Mapped[str | None] = mapped_column(String(40))
    status: Mapped[str] = mapped_column(String(30))
    data: Mapped[dict] = json_col()
    created_at: Mapped[datetime] = created()


class EvidenceItem(Base):
    __tablename__ = "evidence_items"
    __table_args__ = (UniqueConstraint("investigation_id", "code"),)
    id: Mapped[uuid.UUID] = pk()
    investigation_id: Mapped[uuid.UUID] = fk("investigations.id")
    code: Mapped[str] = mapped_column(String(10))
    domain: Mapped[str] = mapped_column(String(40))
    quality: Mapped[float] = mapped_column(Float)
    data: Mapped[dict] = json_col()


class HypothesisRow(Base):
    __tablename__ = "hypotheses"
    id: Mapped[uuid.UUID] = pk()
    investigation_id: Mapped[uuid.UUID] = fk("investigations.id")
    key: Mapped[str] = mapped_column(String(60))
    statement: Mapped[str] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(40))
    support_score: Mapped[float] = mapped_column(Float)
    data: Mapped[dict] = json_col()


class HypothesisEvidence(Base):
    __tablename__ = "hypothesis_evidence"
    hypothesis_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("hypotheses.id", ondelete="CASCADE"), primary_key=True)
    evidence_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("evidence_items.id", ondelete="CASCADE"), primary_key=True)
    rule: Mapped[str] = mapped_column(String(200), primary_key=True)
    stance: Mapped[str] = mapped_column(String(20))
    weight: Mapped[float] = mapped_column(Float)


class Report(Base):
    __tablename__ = "reports"
    id: Mapped[uuid.UUID] = pk()
    investigation_id: Mapped[uuid.UUID] = fk("investigations.id")
    review_status: Mapped[str] = mapped_column(String(30), default="awaiting_review")
    content: Mapped[dict] = json_col()
    artifact_uri: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = created()


class ReportReview(Base):
    __tablename__ = "report_reviews"
    id: Mapped[uuid.UUID] = pk()
    report_id: Mapped[uuid.UUID] = fk("reports.id")
    reviewer_id: Mapped[uuid.UUID] = fk("users.id")
    decision: Mapped[str] = mapped_column(String(30))
    comment: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = created()


class AlertRule(Base):
    __tablename__ = "alert_rules"
    id: Mapped[uuid.UUID] = pk()
    owner_id: Mapped[uuid.UUID] = fk("users.id")
    region_id: Mapped[uuid.UUID] = fk("regions.id")
    domain: Mapped[str] = mapped_column(String(40))
    metric: Mapped[str] = mapped_column(String(60))
    operator: Mapped[str] = mapped_column(String(2))
    threshold: Mapped[float] = mapped_column(Float)
    active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = created()


class Alert(Base):
    __tablename__ = "alerts"
    __table_args__ = (UniqueConstraint("rule_id", "investigation_id"),)
    id: Mapped[uuid.UUID] = pk()
    rule_id: Mapped[uuid.UUID] = fk("alert_rules.id")
    owner_id: Mapped[uuid.UUID] = fk("users.id")
    investigation_id: Mapped[uuid.UUID] = fk("investigations.id")
    message: Mapped[str] = mapped_column(Text)
    value: Mapped[float] = mapped_column(Float)
    status: Mapped[str] = mapped_column(String(20), default="new", index=True)
    created_at: Mapped[datetime] = created()


class NotificationDelivery(Base):
    __tablename__ = "notification_deliveries"
    id: Mapped[uuid.UUID] = pk()
    alert_id: Mapped[uuid.UUID] = fk("alerts.id")
    channel: Mapped[str] = mapped_column(String(30), default="in_app")
    status: Mapped[str] = mapped_column(String(20), default="delivered")
    created_at: Mapped[datetime] = created()


class ModelRegistry(Base):
    __tablename__ = "model_registry"
    __table_args__ = (UniqueConstraint("name", "version"),)
    id: Mapped[uuid.UUID] = pk()
    name: Mapped[str] = mapped_column(String(100))
    version: Mapped[str] = mapped_column(String(60))
    dataset: Mapped[str] = mapped_column(Text, default="")
    preprocessing: Mapped[dict] = json_col()
    training: Mapped[dict] = json_col()
    metrics: Mapped[dict] = json_col()
    artifact_uri: Mapped[str | None] = mapped_column(Text)


class ModelPrediction(Base):
    __tablename__ = "model_predictions"
    id: Mapped[uuid.UUID] = pk()
    owner_id: Mapped[uuid.UUID] = fk("users.id")
    model_id: Mapped[uuid.UUID] = fk("model_registry.id")
    inputs: Mapped[dict] = json_col()
    output: Mapped[dict] = json_col()
    created_at: Mapped[datetime] = created()


class AuditLog(Base):
    __tablename__ = "audit_logs"
    id: Mapped[uuid.UUID] = pk()
    user_id: Mapped[uuid.UUID | None] = fk("users.id", nullable=True, ondelete="SET NULL")
    action: Mapped[str] = mapped_column(String(80), index=True)
    target: Mapped[str] = mapped_column(String(200), default="")
    created_at: Mapped[datetime] = created()


Index("ix_evidence_data_gin", EvidenceItem.data, postgresql_using="gin")
