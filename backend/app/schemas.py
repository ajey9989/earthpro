from __future__ import annotations

import uuid
from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class ORM(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class Register(BaseModel):
    email: EmailStr
    password: str = Field(min_length=10, max_length=128)
    full_name: str = Field("", max_length=200)


class Login(BaseModel):
    email: EmailStr
    password: str = Field(max_length=128)


class Refresh(BaseModel):
    refresh_token: str = Field(max_length=200)


class UserOut(ORM):
    id: uuid.UUID
    email: str
    full_name: str
    role: str


class UserPatch(BaseModel):
    full_name: str | None = Field(None, max_length=200)
    password: str | None = Field(None, min_length=10, max_length=128)


class AdminUserPatch(BaseModel):
    role: Literal["admin", "researcher", "viewer", "reviewer"] | None = None
    is_active: bool | None = None


class RegionIn(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    description: str = Field("", max_length=5000)
    geometry: dict


class RegionPatch(BaseModel):
    name: str | None = Field(None, min_length=1, max_length=200)
    description: str | None = Field(None, max_length=5000)
    geometry: dict | None = None


class GeometryIn(BaseModel):
    geometry: dict


class RegionOut(BaseModel):
    id: uuid.UUID
    name: str
    description: str
    geometry: dict
    area_ha: float
    meta: dict
    created_at: datetime


class Page(BaseModel):
    items: list
    total: int
    limit: int
    offset: int


class SceneSearch(BaseModel):
    region_id: uuid.UUID
    start: date
    end: date
    max_cloud: float = Field(60, ge=0, le=100)


class IngestionIn(BaseModel):
    region_id: uuid.UUID
    source: Literal["nasa_hls", "nasa_power", "gbif"] = "nasa_hls"
    start: date
    end: date


class InvestigationIn(BaseModel):
    region_id: uuid.UUID
    title: str = Field("", max_length=300)
    start: date
    end: date
    domains: list[str] | None = None
    baseline_years: int = 3
    max_scenes: int = 4


class AnalysisIn(BaseModel):
    region_id: uuid.UUID
    start: date
    end: date
    baseline_years: int = 3
    max_scenes: int = 4


class ForecastIn(BaseModel):
    values: list[float] = Field(min_length=6, max_length=1000)
    horizon: int = Field(1, ge=1, le=12)


class SimulationIn(BaseModel):
    region_id: uuid.UUID
    scenario: Literal["habitat_patch_loss", "water_expansion"]
    start: date
    end: date
    remove_patches: int = Field(1, ge=1, le=20)
    buffer_m: float = Field(100, ge=30, le=2000)


class ReviewIn(BaseModel):
    decision: Literal["approved", "rejected", "needs_revision"]
    comment: str = Field("", max_length=5000)


class RuleIn(BaseModel):
    region_id: uuid.UUID
    domain: Literal["vegetation", "water", "climate", "flood", "habitat"]
    metric: str = Field(max_length=60, pattern=r"^[a-z_]+$")
    operator: Literal["gt", "lt"]
    threshold: float
    interval_days: int = Field(16, ge=1, le=120)


class RulePatch(BaseModel):
    threshold: float | None = None
    active: bool | None = None


class AlertPatch(BaseModel):
    status: Literal["new", "acknowledged", "resolved"]
