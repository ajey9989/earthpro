import json
import uuid

from fastapi import HTTPException
from geoalchemy2.shape import from_shape, to_shape
from shapely.geometry import mapping, shape
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from .models import AuditLog, User


def to_wkb(geojson: dict):
    return from_shape(shape(geojson), srid=4326)


def to_geojson(element) -> dict:
    return json.loads(json.dumps(mapping(to_shape(element))))


def audit(db: Session, user: User | None, action: str, target: object = "") -> None:
    db.add(AuditLog(user_id=user.id if user else None, action=action, target=str(target)))


def owned(db: Session, model, item_id: uuid.UUID, user: User, also: tuple[str, ...] = ()):
    """Fetch a row the user may access. Others get 404 so IDs are not disclosed."""
    item = db.get(model, item_id)
    if not item or (item.owner_id != user.id and user.role not in ("admin", *also)):
        raise HTTPException(404, f"{model.__name__} not found")
    return item


def paginate(db: Session, query, limit: int, offset: int, convert) -> dict:
    total = db.scalar(select(func.count()).select_from(query.order_by(None).subquery()))
    rows = db.scalars(query.limit(limit).offset(offset)).all()
    return {"items": [convert(r) for r in rows], "total": total, "limit": limit, "offset": offset}


def row_dict(row, *exclude: str) -> dict:
    return {c.key: getattr(row, c.key) for c in row.__table__.columns if c.key not in exclude}
