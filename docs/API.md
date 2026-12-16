# API

Base path `/api/v1`. Bearer access token on everything except register, login, refresh.
Errors: `{"error": {"status", "message", "details"}}`. Lists: `limit`, `offset` → `{items,total,limit,offset}`.
Interactive schemas: `/api/v1/docs`.

WebSocket `/ws/investigations/{id}`: send the access token as the first message; receives
`{status, events}` until the job finishes.

Geometry check for a saved region is `POST /regions/{id}/validate`.
Analysis kinds: vegetation, water, climate, flood, habitat, change-detection.

| Path | Methods |
|---|---|
| `/health` | GET |
| `/health/ready` | GET |
| `/api/v1/auth/register` | POST |
| `/api/v1/auth/login` | POST |
| `/api/v1/auth/refresh` | POST |
| `/api/v1/users/me` | GET, PATCH |
| `/api/v1/admin/users` | GET |
| `/api/v1/admin/users/{user_id}` | PATCH |
| `/api/v1/regions/validate-geometry` | POST |
| `/api/v1/regions` | POST, GET |
| `/api/v1/regions/{region_id}` | GET, PATCH, DELETE |
| `/api/v1/regions/{region_id}/validate` | POST |
| `/api/v1/data/scenes/search` | POST |
| `/api/v1/data/scenes` | GET |
| `/api/v1/data/scenes/{scene_id}` | GET |
| `/api/v1/data/ingestion` | POST, GET |
| `/api/v1/data/ingestion/{job_id}` | GET |
| `/api/v1/data/sources` | GET |
| `/api/v1/data/coverage` | GET |
| `/api/v1/analysis/forecast` | POST |
| `/api/v1/analysis/simulate` | POST |
| `/api/v1/analysis/jobs/{job_id}` | GET |
| `/api/v1/analysis/{kind}` | POST |
| `/api/v1/investigations` | POST, GET |
| `/api/v1/investigations/{investigation_id}` | GET |
| `/api/v1/investigations/{investigation_id}/start` | POST |
| `/api/v1/investigations/{investigation_id}/cancel` | POST |
| `/api/v1/investigations/{investigation_id}/timeline` | GET |
| `/api/v1/investigations/{investigation_id}/evidence` | GET |
| `/api/v1/investigations/{investigation_id}/hypotheses` | GET |
| `/api/v1/investigations/{investigation_id}/scenes` | GET |
| `/api/v1/reports` | GET |
| `/api/v1/reports/{report_id}` | GET |
| `/api/v1/reports/{report_id}/review` | POST |
| `/api/v1/monitoring/rules` | GET, POST |
| `/api/v1/monitoring/rules/{rule_id}` | PATCH |
| `/api/v1/alerts` | GET |
| `/api/v1/alerts/{alert_id}` | PATCH |
| `/api/v1/overview` | GET |
