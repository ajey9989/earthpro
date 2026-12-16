# EarthSentinel

Geospatial change investigation: draw a region, pick a period, and get measured changes,
the evidence behind them, competing explanations and what is missing.

Research software. It does not issue official warnings, and support scores are not probabilities.

## Run it (Windows PowerShell, from this folder)

```powershell
python -m venv $env:LOCALAPPDATA\earthsentinel\venv
& $env:LOCALAPPDATA\earthsentinel\venv\Scripts\Activate.ps1
pip install -r requirements.txt -r requirements-dev.txt
copy .env.example .env          # set DATABASE_URL (Neon) and JWT_SECRET
alembic -c backend/alembic.ini upgrade head
$env:PYTHONPATH = ".;backend"
uvicorn app.main:app --port 8000
```

Second terminal:

```powershell
cd frontend
npm ci
npm run dev                     # http://localhost:5173
```

API docs: http://localhost:8000/api/v1/docs. The first account you register is a researcher;
promote it with `python -m app.cli set-role you@example.com admin`.

With Docker instead: `docker compose up --build`, then http://localhost:8080.

## Database

Any PostgreSQL with PostGIS. For Neon, see [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md#neon-free-plan).

## Tests

```powershell
docker run -d --name es-dev-db -p 127.0.0.1:55432:5432 -e POSTGRES_USER=earthsentinel `
  -e POSTGRES_PASSWORD=earthsentinel -e POSTGRES_DB=earthsentinel postgis/postgis:16-3.4
ruff check .
pytest -q
cd frontend; npm test; npm run build
```

Tests always use a local or CI database and refuse hosted ones. They use clearly labelled
synthetic fixtures (`tests/synthetic.py`), which application code never imports.

## Layout

| Folder | Contents |
|---|---|
| `earthsentinel_engine/` | Data adapters, raster processing, analyses, evidence, agents, reports |
| `backend/` | FastAPI app, SQLAlchemy models, Alembic migrations, Celery tasks |
| `frontend/` | React control centre and landing page |
| `tests/` | Engine and API tests |
| `infrastructure/` | Dockerfiles and nginx |
| `docs/` | Design and operating documents |

`ml_models/` and `data/` are intentionally absent: no trained model ships, and local data is git-ignored.

## Documents

[Specification](docs/PROJECT_SPECIFICATION.md) · [Architecture](docs/ARCHITECTURE.md) ·
[Database](docs/DATABASE.md) · [API](docs/API.md) · [Data sources](docs/DATA_SOURCES.md) ·
[Algorithms](docs/ALGORITHMS.md) · [Model evaluation](docs/MODEL_EVALUATION.md) ·
[Agents](docs/AGENT_DESIGN.md) · [Security](docs/SECURITY.md) · [Deployment](docs/DEPLOYMENT.md) ·
[Contributing](docs/CONTRIBUTING.md) · [Limitations](docs/LIMITATIONS.md) ·
[Progress](docs/PROGRESS.md) · [Decisions](docs/adr)
