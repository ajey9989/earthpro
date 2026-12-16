# Architecture

```mermaid
flowchart LR
  UI[React app] -->|REST /api/v1, WebSocket| API[FastAPI]
  API --> DB[(PostgreSQL + PostGIS)]
  API -->|inline threads or Celery| W[Worker]
  W --> E[earthsentinel_engine]
  E --> P[(HLS COGs, NASA POWER, Copernicus DEM, GBIF, OSM)]
  W --> DB
  W --> S[(Reports: local disk or S3/MinIO)]
  B[Scheduler] --> W
```

- The engine has no web or database dependency, so analyses are testable on their own.
- Imagery is read on demand from cloud-optimised GeoTIFFs for the region only. No scenes are
  downloaded or stored.
- Analyses run on a common UTM grid (30 m, coarsened for very large regions); geometry is stored
  in EPSG:4326.
- `TASK_MODE=inline` runs jobs in the API process; `celery` uses Redis, a worker and beat.

## Investigation sequence

```mermaid
sequenceDiagram
  participant U as User
  participant A as API
  participant J as Job
  participant G as Agent graph
  U->>A: POST /investigations/{id}/start
  A->>J: dispatch (status queued)
  J->>G: run
  loop each planned domain
    G->>G: tool call -> typed result or missing data
    G-->>A: timeline event (WebSocket)
  end
  G->>G: evidence -> hypotheses -> report
  J->>A: persist, status completed, evaluate alert rules
```
