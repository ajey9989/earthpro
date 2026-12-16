# Progress (17 December 2026)

## Completed and verified
| Area | Evidence |
|---|---|
| Engine, API, agents, evidence, reports | 42 pytest tests against PostGIS; ruff clean |
| Migration | upgrade, downgrade, upgrade, drift check; applied to Neon (26 app tables) |
| Real-data investigation on Neon | ~1,086 ha in Wayanad, Jan–Feb 2024: completed in 228 s, all seven domains, no missing data |
| Docker images | both build; backend container migrated and answered `/health/ready` |
| CI | all four GitHub Actions jobs passed on the first push |
| Dependencies | `pip-audit` and `npm audit` report no known vulnerabilities |
| Frontend | type-check, unit tests, build; landing, overview, investigation detail exercised in headless Edge |

## Written but not verified
Full Compose stack, Celery worker and beat, MinIO storage, LLM summary,
GFW and Wildlife Insights adapters, ingestion against live GBIF.

## Pending
See the issue list in [CONTRIBUTING.md](CONTRIBUTING.md#first-issues) and [LIMITATIONS.md](LIMITATIONS.md).

## Phases
| Phase | State |
|---|---|
| 0 Planning and repository | done |
| Data layer and database | done |
| Geospatial analyses | done, unvalidated scientifically |
| Agents, evidence, reports | done |
| API, monitoring, alerts | done |
| Frontend | done |
| ML models | tooling only; needs labelled data |
| Infrastructure and CI | CI passing; full Compose stack not run |

## Next task
Collect labelled data for evaluation.
