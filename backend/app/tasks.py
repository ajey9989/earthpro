"""Dispatch background work to Celery, or to a small thread pool in `inline` mode."""
from concurrent.futures import ThreadPoolExecutor

from celery import Celery

from .config import get_settings
from .services import ingestion, investigations, monitoring, simulations

settings = get_settings()
celery = Celery("earthsentinel", broker=settings.redis_url, backend=settings.redis_url)
celery.conf.update(
    task_acks_late=True, worker_prefetch_multiplier=1,
    beat_schedule={"monitoring": {"task": "monitor",
                                   "schedule": float(settings.monitor_interval_seconds)}})

pool = ThreadPoolExecutor(max_workers=2)
HANDLERS = {"investigation": investigations.execute, "ingestion": ingestion.execute,
            "simulation": simulations.execute}


@celery.task(name="run")
def run_task(kind: str, item_id: str) -> None:
    HANDLERS[kind](item_id)


@celery.task(name="monitor")
def monitor_task() -> int:
    from .db import SessionLocal

    with SessionLocal() as db:
        for job_id in ingestion.retryable_jobs(db):
            dispatch("ingestion", job_id)
    return monitoring.run_due(dispatch)


def dispatch(kind: str, item_id: str) -> None:
    if settings.task_mode == "celery":
        run_task.delay(kind, item_id)
    elif settings.task_mode == "request":  # serverless: work only continues while we respond
        HANDLERS[kind](item_id)
    else:
        pool.submit(HANDLERS[kind], item_id)
