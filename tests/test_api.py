"""API and database tests against a real PostGIS database (TEST_DATABASE_URL)."""
import os
import uuid

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url

URL = os.getenv("TEST_DATABASE_URL",
                "postgresql+psycopg://earthsentinel:earthsentinel@localhost:55432/es_test")


def _prepare() -> bool:
    url = make_url(URL)
    # These tests drop and recreate the database: never point them at a hosted one.
    if url.host not in ("localhost", "127.0.0.1", "postgres"):
        raise RuntimeError("TEST_DATABASE_URL must be a local or CI PostGIS server")
    try:
        admin = create_engine(url.set(database="postgres"), isolation_level="AUTOCOMMIT")
        with admin.connect() as c:
            c.execute(text(f'DROP DATABASE IF EXISTS "{url.database}" WITH (FORCE)'))
            c.execute(text(f'CREATE DATABASE "{url.database}"'))
    except Exception:  # noqa: BLE001
        return False
    return True


if not _prepare():
    if os.getenv("CI"):
        raise RuntimeError("PostGIS is required in CI")
    pytest.skip("PostGIS is not reachable", allow_module_level=True)

os.environ.update(DATABASE_URL=URL, ARTIFACT_DIR="data/test-artifacts", S3_ENDPOINT="",
                  TASK_MODE="inline")

from alembic import command  # noqa: E402
from alembic.config import Config  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app import tasks  # noqa: E402
from app.db import SessionLocal  # noqa: E402
from app.main import app  # noqa: E402
from app.models import User  # noqa: E402
from app.routers import auth  # noqa: E402
from app.routers.data import get_hls  # noqa: E402
from app.services import ingestion, investigations, monitoring  # noqa: E402
from synthetic import AOI, FakeHLS, FakePower, toolbox  # noqa: E402

command.upgrade(Config("backend/alembic.ini"), "head")
API = "/api/v1"


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture(autouse=True)
def inline(monkeypatch):
    """Run background jobs synchronously with synthetic providers."""
    handlers = {
        "investigation": lambda i: investigations.execute(i, tools_factory=toolbox),
        "ingestion": lambda i: ingestion.execute(i, adapter=FakePower()),
    }
    monkeypatch.setattr(tasks, "dispatch", lambda kind, i: handlers[kind](i))
    auth._hits.clear()


def signup(client, role=None):
    email = f"{uuid.uuid4().hex[:10]}@example.org"
    body = {"email": email, "password": "correct-horse-battery"}
    assert client.post(f"{API}/auth/register", json=body).status_code == 201
    if role:
        with SessionLocal() as db:
            db.query(User).filter_by(email=email).update({"role": role})
            db.commit()
    tokens = client.post(f"{API}/auth/login", json=body).json()
    return {"Authorization": f"Bearer {tokens['access_token']}"}, tokens


def make_region(client, headers):
    r = client.post(f"{API}/regions", json={"name": "Test AOI", "geometry": AOI},
                    headers=headers)
    assert r.status_code == 201, r.text
    return r.json()


def test_health(client):
    assert client.get("/health").json()["status"] == "ok"
    assert client.get("/health/ready").json()["postgis"]


def test_auth_and_refresh_rotation(client):
    headers, tokens = signup(client)
    assert client.get(f"{API}/users/me", headers=headers).json()["role"] == "researcher"
    assert client.get(f"{API}/users/me").status_code == 401
    first = {"refresh_token": tokens["refresh_token"]}
    rotated = client.post(f"{API}/auth/refresh", json=first)
    assert rotated.status_code == 200
    assert client.post(f"{API}/auth/refresh", json=first).status_code == 401  # reuse
    newer = {"refresh_token": rotated.json()["refresh_token"]}
    assert client.post(f"{API}/auth/refresh", json=newer).status_code == 401  # family revoked
    bad = client.post(f"{API}/auth/login", json={"email": "no@example.org", "password": "x"})
    assert bad.status_code == 401 and bad.json()["error"]["message"]


def test_rate_limit(client):
    body = {"email": "nobody@example.org", "password": "x"}
    codes = [client.post(f"{API}/auth/login", json=body).status_code for _ in range(22)]
    assert codes[-1] == 429


def test_region_crud_validation_and_authorization(client):
    owner, _ = signup(client)
    other, _ = signup(client)
    viewer, _ = signup(client, "viewer")
    region = make_region(client, owner)
    assert region["area_ha"] == pytest.approx(482, rel=0.02)
    url = f"{API}/regions/{region['id']}"
    assert client.get(url, headers=other).status_code == 404
    assert client.delete(url, headers=other).status_code == 404
    assert client.post(f"{API}/regions", json={"name": "v", "geometry": AOI},
                       headers=viewer).status_code == 403
    bowtie = {"type": "Polygon", "coordinates": [[[0, 0], [1, 1], [1, 0], [0, 1], [0, 0]]]}
    bad = client.post(f"{API}/regions", json={"name": "b", "geometry": bowtie}, headers=owner)
    assert bad.status_code == 422 and "invalid polygon" in bad.json()["error"]["message"]
    assert client.post(url + "/validate", headers=owner).json()["valid"]
    assert client.patch(url, json={"name": "new"}, headers=owner).json()["name"] == "new"
    assert client.get(f"{API}/regions?limit=1", headers=owner).json()["total"] == 1
    assert client.delete(url, headers=owner).status_code == 204


def test_investigation_report_review_and_alerts(client):
    owner, _ = signup(client)
    reviewer, _ = signup(client, "reviewer")
    stranger, _ = signup(client)
    region = make_region(client, owner)
    rule = client.post(f"{API}/monitoring/rules", headers=owner, json={
        "region_id": region["id"], "domain": "vegetation", "metric": "decline_area_ha",
        "operator": "gt", "threshold": 10})
    assert rule.status_code == 201
    body = {"region_id": region["id"], "start": "2024-01-01", "end": "2024-02-15",
            "max_scenes": 2}
    inv = client.post(f"{API}/investigations", json=body, headers=owner).json()
    url = f"{API}/investigations/{inv['id']}"
    assert client.post(url + "/start", headers=owner).status_code == 202
    detail = client.get(url, headers=owner).json()
    assert detail["status"] == "completed", detail["error"]
    assert detail["layers"]["vegetation"] and detail["report_id"]
    assert len(client.get(url + "/evidence", headers=owner).json()) >= 4
    assert client.get(url + "/hypotheses", headers=owner).json()
    assert client.get(url + "/timeline", headers=owner).json()["events"]
    assert client.get(url, headers=stranger).status_code == 404
    assert client.post(url + "/cancel", headers=owner).status_code == 409

    report = f"{API}/reports/{detail['report_id']}"
    decision = {"decision": "approved", "comment": "checked"}
    assert client.post(report + "/review", json=decision, headers=owner).status_code == 403
    assert client.post(report + "/review", json=decision, headers=reviewer).status_code == 200
    assert client.get(report, headers=owner).json()["review_status"] == "approved"

    alerts = client.get(f"{API}/alerts", headers=owner).json()
    assert alerts["total"] == 1 and "decline_area_ha" in alerts["items"][0]["message"]
    updated = client.patch(f"{API}/alerts/{alerts['items'][0]['id']}", headers=owner,
                           json={"status": "acknowledged"})
    assert updated.json()["status"] == "acknowledged"
    assert client.get(f"{API}/overview", headers=owner).json()["anomalies"]

    token = owner["Authorization"].split()[1]
    with client.websocket_connect(f"/ws/investigations/{inv['id']}") as ws:
        ws.send_text(token)
        assert ws.receive_json()["status"] == "completed"


def test_ingestion_lifecycle_and_deduplication(client):
    headers, _ = signup(client)
    region = make_region(client, headers)
    body = {"region_id": region["id"], "source": "nasa_power",
            "start": "2024-01-01", "end": "2024-01-05"}
    first = client.post(f"{API}/data/ingestion", json=body, headers=headers).json()
    second = client.post(f"{API}/data/ingestion", json=body, headers=headers).json()
    a = client.get(f"{API}/data/ingestion/{first['id']}", headers=headers).json()
    b = client.get(f"{API}/data/ingestion/{second['id']}", headers=headers).json()
    assert [h["status"] for h in a["history"]] == [
        "DISCOVERED", "QUEUED", "DOWNLOADING", "VALIDATING", "PREPROCESSING", "READY"]
    assert a["records"] == 10 and b["records"] == 0 and b["duplicates"] == 5
    assert len(client.get(f"{API}/data/sources", headers=headers).json()) == 8


def test_scene_search_and_forecast(client):
    headers, _ = signup(client)
    region = make_region(client, headers)
    app.dependency_overrides[get_hls] = FakeHLS
    try:
        found = client.post(f"{API}/data/scenes/search", headers=headers, json={
            "region_id": region["id"], "start": "2024-01-01", "end": "2024-02-01"}).json()
    finally:
        app.dependency_overrides.clear()
    assert found["total"] == 2
    result = client.post(f"{API}/analysis/forecast", headers=headers,
                         json={"values": [1, 2, 3, 4, 5, 6]}).json()
    assert result["status"] == "ok"
    assert client.post(f"{API}/analysis/nonsense", headers=headers, json={
        "region_id": region["id"], "start": "2024-01-01",
        "end": "2024-02-01"}).status_code == 404


def test_monitoring_runs_only_when_new_imagery_exists(client):
    headers, _ = signup(client)
    region = make_region(client, headers)
    client.post(f"{API}/monitoring/rules", headers=headers, json={
        "region_id": region["id"], "domain": "water", "metric": "gain_area_ha",
        "operator": "gt", "threshold": 1})
    queued = []
    assert monitoring.run_due(lambda *a: queued.append(a), hls=FakeHLS()) >= 1
    assert queued
    assert monitoring.run_due(lambda *a: queued.append(a), hls=FakeHLS()) == 0


def test_profile_and_admin(client):
    admin, _ = signup(client, "admin")
    user, _ = signup(client)
    assert client.get(f"{API}/admin/users", headers=user).status_code == 403
    me = client.get(f"{API}/users/me", headers=user).json()
    assert client.get(f"{API}/admin/users", headers=admin).json()["total"] >= 2
    patched = client.patch(f"{API}/admin/users/{me['id']}", headers=admin,
                           json={"role": "viewer"})
    assert patched.json()["role"] == "viewer"
    assert client.patch(f"{API}/admin/users/not-a-uuid", headers=admin,
                        json={"role": "viewer"}).status_code == 404
    renamed = client.patch(f"{API}/users/me", headers=user, json={"full_name": "A"})
    assert renamed.json()["full_name"] == "A"
    geometry = client.post(f"{API}/regions/validate-geometry", headers=user,
                           json={"geometry": AOI})
    assert geometry.status_code == 200


def test_listing_analysis_simulation_and_catalogue(client, monkeypatch):
    from app.services import simulations

    headers, _ = signup(client)
    region = make_region(client, headers)
    handlers = {
        "investigation": lambda i: investigations.execute(i, tools_factory=toolbox),
        "simulation": lambda i: simulations.execute(i, tools_factory=toolbox),
    }
    monkeypatch.setattr(tasks, "dispatch", lambda kind, i: handlers[kind](i))
    window = {"region_id": region["id"], "start": "2024-01-01", "end": "2024-02-15"}

    started = client.post(f"{API}/analysis/vegetation", headers=headers, json=window)
    assert started.status_code == 202
    job_id = started.json()["job_id"]
    job = client.get(f"{API}/analysis/jobs/{job_id}", headers=headers).json()
    assert job["status"] == "completed", job["error"]
    assert client.get(f"{API}/investigations", headers=headers).json()["total"] == 1
    assert client.get(f"{API}/reports", headers=headers).json()["total"] == 1
    used = client.get(f"{API}/investigations/{job_id}/scenes", headers=headers).json()
    assert used and used[0]["provider_metadata"]["collection"]

    scenes = client.get(f"{API}/data/scenes", headers=headers).json()
    assert scenes["total"] >= 1
    one = client.get(f"{API}/data/scenes/{scenes['items'][0]['id']}", headers=headers)
    assert one.json()["assets"]
    assert client.get(f"{API}/data/coverage", headers=headers).json()[0]["scenes"] >= 1
    assert client.get(f"{API}/data/ingestion", headers=headers).json()["total"] == 0

    run = client.post(f"{API}/analysis/simulate", headers=headers,
                      json={**window, "scenario": "water_expansion"}).json()
    done = client.get(f"{API}/analysis/jobs/{run['id']}", headers=headers).json()
    assert done["status"] == "completed", done["result"]
    assert done["result"]["kind"] == "SIMULATION"

    rule = client.post(f"{API}/monitoring/rules", headers=headers, json={
        "region_id": region["id"], "domain": "water", "metric": "gain_area_ha",
        "operator": "gt", "threshold": 1}).json()
    assert len(client.get(f"{API}/monitoring/rules", headers=headers).json()) == 1
    off = client.patch(f"{API}/monitoring/rules/{rule['id']}", headers=headers,
                       json={"active": False})
    assert off.json()["active"] is False


def test_serverless_mode_runs_in_request_and_expires_abandoned_runs(client, monkeypatch):
    from app.models import Investigation
    from app.routers import investigations as routes

    ran = []
    monkeypatch.undo()  # use the real dispatcher
    monkeypatch.setattr(tasks.settings, "task_mode", "request")
    monkeypatch.setitem(tasks.HANDLERS, "investigation", ran.append)
    headers, _ = signup(client)
    region = make_region(client, headers)
    inv = client.post(f"{API}/investigations", headers=headers, json={
        "region_id": region["id"], "start": "2024-01-01", "end": "2024-02-01"}).json()
    client.post(f"{API}/investigations/{inv['id']}/start", headers=headers)
    assert ran == [inv["id"]]  # ran before the response was returned

    monkeypatch.setattr(routes.get_settings(), "task_mode", "request")
    with SessionLocal() as db:
        row = db.get(Investigation, uuid.UUID(inv["id"]))
        row.status = "running"
        row.timeline = [{"agent": "x", "message": "x", "at": "2020-01-01T00:00:00+00:00"}]
        db.commit()
    seen = client.get(f"{API}/investigations/{inv['id']}", headers=headers).json()
    assert seen["status"] == "failed" and "time limit" in seen["error"]
