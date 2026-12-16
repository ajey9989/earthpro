"""Typed inputs and outputs of the investigation workflow."""
from __future__ import annotations

from datetime import date, datetime, timezone

from pydantic import BaseModel, Field, model_validator

from ..evidence.engine import Evidence

DOMAINS = ("vegetation", "water", "climate", "flood", "habitat", "wildlife", "infrastructure")


class InvestigationRequest(BaseModel):
    geometry: dict
    start: date
    end: date
    domains: list[str] = Field(default_factory=lambda: list(DOMAINS))
    baseline_years: int = Field(3, ge=2, le=6)
    max_scenes: int = Field(4, ge=1, le=10)

    @model_validator(mode="after")
    def check(self):
        if self.end < self.start:
            raise ValueError("end date precedes start date")
        if (self.end - self.start).days > 200:
            raise ValueError("analysis window is limited to 200 days")
        if self.end > date.today():
            raise ValueError("end date is in the future")
        if self.start.year - self.baseline_years < 2016:
            raise ValueError("baseline would precede reliable HLS coverage (2016)")
        unknown = set(self.domains) - set(DOMAINS)
        if unknown:
            raise ValueError(f"unknown domains: {sorted(unknown)}")
        return self


class AgentRun(BaseModel):
    agent: str
    status: str = "ok"  # ok | insufficient_data | failed
    input: dict = Field(default_factory=dict)
    tool_calls: list[dict] = Field(default_factory=list)
    output: dict = Field(default_factory=dict)
    error: str | None = None
    model: str = "deterministic"
    prompt_version: str | None = None
    started_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    finished_at: str | None = None


class InvestigationResult(BaseModel):
    agent_runs: list[AgentRun]
    evidence: list[Evidence]
    hypotheses: list[dict]
    missing: list[str]
    layers: dict[str, list[dict]]
    series: dict
    scenes: list[dict]
    report: dict
