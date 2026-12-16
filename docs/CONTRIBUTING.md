# Contributing

Branch from `main`, keep changes small, and open a pull request. CI must pass: ruff, pytest,
frontend type-check, tests, build, dependency and secret scans.

New data source: subclass `DataSourceAdapter` in `earthsentinel_engine/data_sources`, state
licence, attribution and limitations, register it, and never return placeholder data.
Schema change: edit `models.py`, then `alembic -c backend/alembic.ini revision --autogenerate`,
review the file, and test upgrade and downgrade on a local database.

## Two-person responsibilities
- **Developer A, Geospatial and ML lead:** adapters, raster pipeline, analyses, evaluation, data docs.
- **Developer B, Platform and AI lead:** API, database, agents, frontend, CI/CD, security.

Each reviews the other's pull requests.

## First issues
| # | Task | Owner |
|---|---|---|
| 1 | Collect labelled change polygons and evaluate vegetation and water detectors | A |
| 2 | Add Sentinel-1 radar for flood mapping | A |
| 3 | Download GPM IMERG rainfall with Earthdata credentials | A |
| 4 | Exercise the Global Forest Watch adapter with an API key | A |
| 5 | Playwright end-to-end tests | B |
| 6 | Move refresh token to an httpOnly cookie | B |
| 7 | Shared rate limiting through Redis | B |
| 8 | Confirm or replace landing-page 3D assets | B |
| 9 | Email or webhook delivery for alerts | B |
