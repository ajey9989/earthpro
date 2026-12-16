import uuid

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from earthsentinel_engine.geospatial.geometry import GeometryError, validate_region

from .. import models as m
from .. import schemas as s
from ..config import get_settings
from ..db import get_db
from ..security import current_user, writer
from ..util import audit, owned, paginate, to_geojson, to_wkb

router = APIRouter(prefix="/regions", tags=["regions"])


def out(r: m.Region) -> s.RegionOut:
    return s.RegionOut(id=r.id, name=r.name, description=r.description,
                       geometry=to_geojson(r.geometry), area_ha=r.area_ha, meta=r.meta,
                       created_at=r.created_at)


def checked(geometry: dict) -> dict:
    try:
        return validate_region(geometry, get_settings().max_region_km2)
    except GeometryError as exc:
        raise HTTPException(422, str(exc)) from exc


def apply_geometry(region: m.Region, geometry: dict) -> None:
    info = checked(geometry)
    region.geometry = to_wkb(info["geometry"])
    region.area_ha = info["area_ha"]
    region.meta = {k: info[k] for k in ("centroid", "bbox", "utm_epsg", "vertex_count")}


@router.post("/validate-geometry")
def validate_geometry(body: s.GeometryIn, _: m.User = Depends(current_user)):
    return {"valid": True, **checked(body.geometry)}


@router.post("", response_model=s.RegionOut, status_code=201)
def create(body: s.RegionIn, user: m.User = Depends(writer), db: Session = Depends(get_db)):
    region = m.Region(owner_id=user.id, name=body.name, description=body.description)
    apply_geometry(region, body.geometry)
    db.add(region)
    db.flush()
    audit(db, user, "create_region", region.id)
    db.commit()
    return out(region)


@router.get("")
def index(q: str | None = None, limit: int = Query(50, ge=1, le=200),
          offset: int = Query(0, ge=0), user: m.User = Depends(current_user),
          db: Session = Depends(get_db)):
    query = select(m.Region).order_by(m.Region.created_at.desc())
    if user.role != "admin":
        query = query.where(m.Region.owner_id == user.id)
    if q:
        query = query.where(m.Region.name.icontains(q, autoescape=True))
    return paginate(db, query, limit, offset, lambda r: out(r).model_dump(mode="json"))


@router.get("/{region_id}", response_model=s.RegionOut)
def read(region_id: uuid.UUID, user: m.User = Depends(current_user),
         db: Session = Depends(get_db)):
    return out(owned(db, m.Region, region_id, user))


@router.patch("/{region_id}", response_model=s.RegionOut)
def update(region_id: uuid.UUID, body: s.RegionPatch, user: m.User = Depends(writer),
           db: Session = Depends(get_db)):
    region = owned(db, m.Region, region_id, user)
    if body.name is not None:
        region.name = body.name
    if body.description is not None:
        region.description = body.description
    if body.geometry is not None:
        if db.scalar(select(m.Investigation.id).where(m.Investigation.region_id == region.id)):
            raise HTTPException(409, "Geometry is fixed once a region has investigations")
        apply_geometry(region, body.geometry)
    audit(db, user, "update_region", region.id)
    db.commit()
    return out(region)


@router.delete("/{region_id}", status_code=204)
def delete(region_id: uuid.UUID, user: m.User = Depends(writer), db: Session = Depends(get_db)):
    region = owned(db, m.Region, region_id, user)
    audit(db, user, "delete_region", region.id)
    db.delete(region)
    db.commit()


@router.post("/{region_id}/validate")
def validate(region_id: uuid.UUID, user: m.User = Depends(current_user),
             db: Session = Depends(get_db)):
    region = owned(db, m.Region, region_id, user)
    return {"valid": True, **checked(to_geojson(region.geometry))}
