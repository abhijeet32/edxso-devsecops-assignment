# Local deployment and rollback runbook

## Prerequisites
- Docker Desktop with Compose v2
- PowerShell 7 or Windows PowerShell 5.1
- k6 for load testing (optional)
- Git

## First-time setup
```powershell
.\scripts\bootstrap.ps1
docker compose config
docker compose up -d db
.\scripts\provision-db-role.ps1
docker compose up --build -d
docker compose ps
docker compose logs --tail=100 api dispatcher worker
```
The bootstrap script creates `.env` if absent and generates synthetic demo tokens, a Grafana password and the Prometheus scrape-token file. The database provisioning script creates or updates a separate non-superuser runtime role, grants only application table/sequence access and updates `DATABASE_URL`. Existing PostgreSQL administrator credentials are preserved. Keep `.env` private.

## API access
Read local synthetic tokens from `.env` into your terminal environment. Never paste the token values into issue trackers or screenshots.
```powershell
$env:DEMO_USER_TOKEN = (Get-Content .env | Where-Object { $_ -match '^DEMO_USER_TOKEN=' }) -replace '^DEMO_USER_TOKEN=',''
$env:SECOND_DEMO_USER_TOKEN = (Get-Content .env | Where-Object { $_ -match '^SECOND_DEMO_USER_TOKEN=' }) -replace '^SECOND_DEMO_USER_TOKEN=',''
$env:METRICS_TOKEN = (Get-Content .env | Where-Object { $_ -match '^METRICS_TOKEN=' }) -replace '^METRICS_TOKEN=',''
```
Create a job:
```powershell
$headers = @{ Authorization = "Bearer $env:DEMO_USER_TOKEN"; "Idempotency-Key" = [guid]::NewGuid().ToString() }
$job = Invoke-RestMethod -Method Post -Uri http://localhost:8000/api/generate -Headers $headers -ContentType "application/json" -Body '{"prompt":"A fictional product advertisement"}'
$job
Invoke-RestMethod -Uri "http://localhost:8000/api/jobs/$($job.job_id)" -Headers @{ Authorization = "Bearer $env:DEMO_USER_TOKEN" }
```

## Observability
- Grafana: http://localhost:3000
- Prometheus: http://localhost:9090
- Alertmanager: http://localhost:9093
- API health: http://localhost:8000/health
- Metrics are protected; Prometheus has the separate scrape credential.

## Rollback
1. Stop the stack: `docker compose down` (do not use `-v`).
2. Check out the previously verified Git commit or restore the prior image tag.
3. Rebuild and start: `docker compose up --build -d`.
4. Verify `docker compose ps`, `/health`, job creation and polling.
5. Confirm queue depth, worker count and error rate in Grafana.
6. Preserve logs and database state until incident impact is understood.

## Data reset warning
`docker compose down -v` permanently deletes local PostgreSQL, Redis, Prometheus and Grafana volumes. Use only when intentionally resetting synthetic assessment data.

## Production caveats
This Compose stack is a reproducible local assessment environment. Before internet exposure, add OIDC/JWT auth, TLS, managed secrets, Alembic migrations, DB least-privilege roles/RLS, a real edge WAF, backup/restore testing and a durable alert receiver.
