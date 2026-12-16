# Deployment

## Docker Compose
`docker compose up --build` starts frontend, backend and local PostGIS. With `DATABASE_URL` set
in `.env`, the backend uses that database instead. `--profile full` adds Redis, MinIO, worker and
scheduler (set `TASK_MODE=celery`, `S3_ENDPOINT=http://minio:9000`).

Terminate TLS in front of the frontend for any non-local deployment and set
`ENVIRONMENT=production`.

## Neon (free plan)
Set `DATABASE_URL` to the pooled connection string. The app converts it for psycopg, disables
prepared statements for the pooler, and runs migrations on the direct endpoint.

Staying inside the free allowance (check current limits in the Neon console):
- Only metadata, vectors and results are stored; imagery is never written to the database.
- `/health` does not query the database, so probes do not keep compute awake.
- The scheduler runs daily (`MONITOR_INTERVAL_SECONDS`); the UI polls only while jobs run.
- Tests use a local database only.
- Delete old regions to reclaim space; this cascades to their investigations.

## Health
`/health` liveness, `/health/ready` database and PostGIS.

## Backup and restore
`pg_dump --format=custom --file backups/es.dump "$DIRECT_DATABASE_URL"` and
`pg_restore --clean --if-exists -d "$DIRECT_DATABASE_URL" backups/es.dump`.
Use the non-pooler host. Neon also offers point-in-time restore within its retention window.
