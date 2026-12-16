import logging
import time
import uuid
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import select, text, update
from starlette.exceptions import HTTPException as StarletteHTTPException

from earthsentinel_engine.environmental import flood, habitat, vegetation, water
from earthsentinel_engine.evidence.engine import VERSION as RULES_VERSION
from earthsentinel_engine.ml import forecasting

from . import models as m
from .config import get_settings
from .db import SessionLocal
from .routers import analysis, auth, data, investigations, monitoring, regions
from .services.ingestion import sync_sources

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
log = logging.getLogger("earthsentinel")
settings = get_settings()


def seed_registry(db) -> None:
    """Record the deterministic algorithms in use. None has a measured accuracy yet."""
    for name, version in (("vegetation anomaly", vegetation.VERSION),
                          ("water mapping", water.VERSION), ("flood screening", flood.VERSION),
                          ("habitat graph", habitat.VERSION), ("evidence rules", RULES_VERSION),
                          ("forecast baselines", forecasting.VERSION)):
        if not db.scalar(select(m.ModelRegistry).where(m.ModelRegistry.version == version)):
            db.add(m.ModelRegistry(name=name, version=version,
                                   dataset="none (rule-based or per-request baseline)",
                                   metrics={"status": "not evaluated against labelled data"}))
    db.commit()


@asynccontextmanager
async def lifespan(_: FastAPI):
    settings.check()
    with SessionLocal() as db:
        sync_sources(db)
        seed_registry(db)
        if settings.task_mode == "inline":  # threads died with the previous process
            db.execute(update(m.Investigation).where(
                m.Investigation.status.in_(["queued", "running"]))
                .values(status="failed", error="Interrupted by a server restart"))
            db.commit()
    yield


if settings.sentry_dsn:
    import sentry_sdk  # optional dependency: pip install sentry-sdk

    sentry_sdk.init(settings.sentry_dsn, environment=settings.environment, send_default_pii=False)

app = FastAPI(title="EarthSentinel API", version="0.1.0", lifespan=lifespan,
              docs_url="/api/v1/docs", openapi_url="/api/v1/openapi.json")
app.add_middleware(CORSMiddleware, allow_origins=settings.cors_origins.split(","),
                   allow_methods=["*"], allow_headers=["Authorization", "Content-Type"])


@app.middleware("http")
async def request_log(request: Request, call_next):
    request_id = uuid.uuid4().hex[:12]
    started = time.perf_counter()
    if int(request.headers.get("content-length") or 0) > 1_000_000:
        return error(413, "Request body too large")
    response = await call_next(request)
    response.headers["X-Request-ID"] = request_id
    response.headers["X-Content-Type-Options"] = "nosniff"
    log.info("%s %s %s %s %.0fms", request_id, request.method, request.url.path,
             response.status_code, (time.perf_counter() - started) * 1000)
    return response


def error(status: int, message: str, details=None, headers=None) -> JSONResponse:
    body = {"error": {"status": status, "message": message}}
    if details:
        body["error"]["details"] = details
    return JSONResponse(body, status, headers=headers)


@app.exception_handler(StarletteHTTPException)
async def http_error(_: Request, exc: StarletteHTTPException):
    return error(exc.status_code, str(exc.detail), headers=exc.headers)


@app.exception_handler(RequestValidationError)
async def validation_error(_: Request, exc: RequestValidationError):
    return error(422, "Validation failed", [
        {"field": ".".join(map(str, e["loc"][1:])), "message": e["msg"]} for e in exc.errors()])


@app.exception_handler(Exception)
async def unhandled(_: Request, exc: Exception):
    log.error("unhandled error", exc_info=exc)
    return error(500, "Internal server error")


@app.get("/health")
def health():
    """Liveness only: no database query, so health probes never wake a serverless DB."""
    return {"status": "ok", "task_mode": settings.task_mode}


@app.get("/health/ready")
def ready():
    try:
        with SessionLocal() as db:
            version = db.execute(text("SELECT postgis_version()")).scalar()
    except Exception:  # noqa: BLE001
        return error(503, "database unavailable")
    return {"status": "ok", "postgis": version, "task_mode": settings.task_mode}


for r in (auth.router, regions.router, data.router, analysis.router, investigations.router,
          monitoring.router):
    app.include_router(r, prefix="/api/v1")
app.include_router(investigations.ws_router)
