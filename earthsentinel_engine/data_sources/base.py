"""Common contract for every external data source.

Adapters return normalised `Observation` records and never invent data: if a provider
cannot be reached or needs credentials that are not configured, they raise `SourceError`.
"""
from __future__ import annotations

import hashlib
import json
import logging
import time
from abc import ABC, abstractmethod
from datetime import date
from typing import Any

import httpx
from pydantic import BaseModel, Field

log = logging.getLogger(__name__)
USER_AGENT = "EarthSentinel/0.1 (environmental research software)"


class SourceError(Exception):
    """A provider failure. `retryable` separates transient from permanent errors."""

    def __init__(self, source: str, message: str, retryable: bool = False):
        super().__init__(f"{source}: {message}")
        self.source = source
        self.retryable = retryable


class Observation(BaseModel):
    source: str
    external_id: str
    observation_type: str
    observed_at: str  # ISO-8601 date or datetime
    geometry: dict[str, Any]  # GeoJSON, EPSG:4326
    measurements: dict[str, Any] = Field(default_factory=dict)
    assets: dict[str, str] = Field(default_factory=dict)
    licence: str
    provider_metadata: dict[str, Any] = Field(default_factory=dict)
    processing_metadata: dict[str, Any] = Field(default_factory=dict)

    @property
    def checksum(self) -> str:
        """Checksum of the metadata record (not of the raster assets)."""
        payload = json.dumps([self.source, self.external_id, self.observed_at,
                              self.measurements], sort_keys=True, default=str)
        return hashlib.sha256(payload.encode()).hexdigest()


class SourceInfo(BaseModel):
    key: str
    name: str
    url: str
    licence: str
    attribution: str
    limitations: str
    requires_credentials: str | None = None


class DataSourceAdapter(ABC):
    info: SourceInfo

    def __init__(self, client: httpx.Client | None = None, max_retries: int = 3,
                 backoff: float = 2.0):
        self.client = client or httpx.Client(
            timeout=60, headers={"User-Agent": USER_AGENT}, follow_redirects=True)
        self.max_retries = max_retries
        self.backoff = backoff

    def request(self, method: str, url: str, **kwargs: Any) -> httpx.Response:
        """HTTP with exponential backoff on 429/5xx/transport errors."""
        last = "unknown error"
        for attempt in range(self.max_retries):
            try:
                response = self.client.request(method, url, **kwargs)
                if response.status_code < 400:
                    return response
                last = f"HTTP {response.status_code}"
                if response.status_code != 429 and response.status_code < 500:
                    raise SourceError(self.info.key, f"{last}: {response.text[:200]}")
            except httpx.TransportError as exc:
                last = f"{type(exc).__name__}: {exc}"
            if attempt < self.max_retries - 1:
                time.sleep(self.backoff * 2**attempt)
        log.warning("source %s failed after retries: %s", self.info.key, last)
        raise SourceError(self.info.key, last, retryable=True)

    @abstractmethod
    def search(self, geometry: dict[str, Any], start: date, end: date) -> list[Observation]:
        """Find observations intersecting a GeoJSON geometry within [start, end]."""
