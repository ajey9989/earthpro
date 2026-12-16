import logging
import uuid

from earthsentinel_engine import simulation
from earthsentinel_engine.agents.schemas import InvestigationRequest
from earthsentinel_engine.agents.tools import Toolbox
from earthsentinel_engine.data_sources.base import SourceError
from earthsentinel_engine.environmental.water import water_mask

from .. import models as m
from ..db import SessionLocal
from ..util import to_geojson

log = logging.getLogger(__name__)


def execute(run_id: str, tools_factory=Toolbox) -> None:
    with SessionLocal() as db:
        run = db.get(m.ProcessingRun, uuid.UUID(run_id))
        if not run or run.status != "queued":
            return
        run.status = "running"
        db.commit()
        p = run.parameters
        try:
            region = db.get(m.Region, run.region_id)
            tools = tools_factory(InvestigationRequest(
                geometry=to_geojson(region.geometry), start=p["start"], end=p["end"]))
            if p["scenario"] == "habitat_patch_loss":
                result = simulation.patch_loss(tools.current.ndvi, tools.grid, tools.inside,
                                               p["remove_patches"])
            else:
                water = water_mask(tools.current.mndwi) & tools.inside
                result = simulation.water_expansion(water, tools.grid, tools.inside,
                                                    p["buffer_m"])
            result["scene_ids"] = tools.current.scene_ids
            run.result, run.status = result, "completed"
        except (SourceError, ValueError, OSError) as exc:
            run.result, run.status = {"error": str(exc)}, "failed"
        except Exception as exc:  # noqa: BLE001
            log.exception("simulation %s failed", run_id)
            run.result, run.status = {"error": type(exc).__name__}, "failed"
        db.commit()
