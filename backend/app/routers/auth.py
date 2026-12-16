import time
from collections import defaultdict, deque

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import models as m
from .. import schemas as s
from ..config import get_settings
from ..db import get_db
from ..security import current_user, digest, hash_password, issue_tokens, require, verify_password
from ..util import audit, paginate

router = APIRouter()
_hits: dict[str, deque] = defaultdict(deque)
DUMMY_HASH = hash_password("timing-equaliser-password")


def rate_limit(request: Request, limit: int = 20, window: int = 60) -> None:
    """Per-process sliding window on credential endpoints."""
    key = f"{request.client.host if request.client else '?'}:{request.url.path}"
    hits, t = _hits[key], time.monotonic()
    while hits and t - hits[0] > window:
        hits.popleft()
    if len(hits) >= limit:
        raise HTTPException(429, "Too many requests", headers={"Retry-After": str(window)})
    hits.append(t)


@router.post("/auth/register", response_model=s.UserOut, status_code=201,
             dependencies=[Depends(rate_limit)])
def register(body: s.Register, db: Session = Depends(get_db)):
    email = body.email.lower()
    if db.scalar(select(m.User).where(m.User.email == email)):
        raise HTTPException(409, "That email is already registered")
    user = m.User(email=email, full_name=body.full_name, role=get_settings().default_role,
                  password_hash=hash_password(body.password))
    db.add(user)
    db.flush()
    audit(db, user, "register", user.id)
    db.commit()
    return user


@router.post("/auth/login", dependencies=[Depends(rate_limit)])
def login(body: s.Login, db: Session = Depends(get_db)):
    user = db.scalar(select(m.User).where(m.User.email == body.email.lower()))
    ok = verify_password(user.password_hash if user else DUMMY_HASH, body.password)
    if not user or not ok or not user.is_active:
        audit(db, None, "login_failed")
        db.commit()
        raise HTTPException(401, "Invalid email or password")
    audit(db, user, "login")
    return issue_tokens(db, user)


@router.post("/auth/refresh", dependencies=[Depends(rate_limit)])
def refresh(body: s.Refresh, db: Session = Depends(get_db)):
    row = db.scalar(select(m.RefreshToken).where(
        m.RefreshToken.token_hash == digest(body.refresh_token)).with_for_update())
    if not row or row.expires_at < m.now():
        raise HTTPException(401, "Invalid refresh token")
    if row.revoked_at:  # reuse of a rotated token: revoke the whole family
        for other in db.scalars(select(m.RefreshToken).where(
                m.RefreshToken.user_id == row.user_id, m.RefreshToken.revoked_at.is_(None))):
            other.revoked_at = m.now()
        audit(db, None, "refresh_reuse", row.user_id)
        db.commit()
        raise HTTPException(401, "Invalid refresh token")
    row.revoked_at = m.now()
    user = db.get(m.User, row.user_id)
    if not user or not user.is_active:
        raise HTTPException(401, "Invalid refresh token")
    return issue_tokens(db, user)


@router.get("/users/me", response_model=s.UserOut)
def me(user: m.User = Depends(current_user)):
    return user


@router.patch("/users/me", response_model=s.UserOut)
def update_me(body: s.UserPatch, user: m.User = Depends(current_user),
              db: Session = Depends(get_db)):
    row = db.get(m.User, user.id)
    if body.full_name is not None:
        row.full_name = body.full_name
    if body.password:
        row.password_hash = hash_password(body.password)
        for token in db.scalars(select(m.RefreshToken).where(
                m.RefreshToken.user_id == row.id, m.RefreshToken.revoked_at.is_(None))):
            token.revoked_at = m.now()
    audit(db, row, "update_profile")
    db.commit()
    return row


@router.get("/admin/users")
def list_users(limit: int = 50, offset: int = 0, _: m.User = Depends(require("admin")),
               db: Session = Depends(get_db)):
    return paginate(db, select(m.User).order_by(m.User.created_at), min(limit, 200), offset,
                    lambda u: s.UserOut.model_validate(u).model_dump(mode="json"))


@router.patch("/admin/users/{user_id}", response_model=s.UserOut)
def admin_update(user_id: str, body: s.AdminUserPatch,
                 admin: m.User = Depends(require("admin")), db: Session = Depends(get_db)):
    import uuid

    try:
        row = db.get(m.User, uuid.UUID(user_id))
    except ValueError:
        row = None
    if not row:
        raise HTTPException(404, "User not found")
    if row.id == admin.id and (body.is_active is False or body.role not in (None, "admin")):
        raise HTTPException(400, "Administrators cannot demote or disable themselves")
    if body.role:
        row.role = body.role
    if body.is_active is not None:
        row.is_active = body.is_active
    audit(db, admin, "admin_update_user", row.id)
    db.commit()
    return row
