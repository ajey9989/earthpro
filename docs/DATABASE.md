# Database

PostgreSQL with PostGIS. UUID primary keys, JSONB for structured results, GiST indexes on all
geometry. Migrations: `backend/alembic`. Full SQL: [schema.sql](schema.sql). Models:
`backend/app/models.py`. API schemas: `backend/app/schemas.py`.

```mermaid
erDiagram
  users ||--o{ regions : owns
  users ||--o{ refresh_tokens : has
  users ||--o{ audit_logs : causes
  regions ||--o{ investigations : studied_in
  regions ||--o| monitored_regions : watched
  regions ||--o{ ingestion_jobs : ingests
  regions ||--o{ alert_rules : has
  data_sources ||--o{ satellite_scenes : provides
  satellite_scenes ||--o{ dataset_assets : has
  investigations ||--o{ agent_runs : records
  investigations ||--o{ evidence_items : has
  investigations ||--o{ hypotheses : has
  hypotheses ||--o{ hypothesis_evidence : links
  evidence_items ||--o{ hypothesis_evidence : links
  investigations ||--o{ change_events : detects
  investigations ||--o{ habitat_patches : maps
  investigations ||--o| reports : produces
  reports ||--o{ report_reviews : reviewed_by
  alert_rules ||--o{ alerts : raises
  alerts ||--o{ notification_deliveries : delivered_by
  model_registry ||--o{ model_predictions : produces
```

Also: `processing_runs`, `species_observations`, `environmental_measurements`.
