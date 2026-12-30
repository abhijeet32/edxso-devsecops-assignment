# EDXSO DevSecOps & Product Security — Assignment 1

A local, reproducible demonstration of asynchronous generation, credit reservation, queue recovery, API authorization, monitoring and DevSecOps checks. All users and prompts are synthetic.

## Current implementation
- Minimal same-origin web UI at `/` plus FastAPI API: `POST /api/generate`, `GET /api/jobs/{id}`
- Redis + RQ worker and separate transactional-outbox dispatcher
- PostgreSQL job persistence, idempotency and credit reservation/settlement
- Separate non-superuser runtime database role provisioned by script
- Worker leases, fencing tokens and expired-job recovery
- Bearer-token demo authentication; server-side user identity mapping
- Owner-scoped job reads (cross-user requests return 404)
- Redis fixed-window per-user write rate limiting
- Structured JSON logs and request IDs
- Prometheus metrics, provisioned Grafana dashboard and Prometheus alert rules
- k6 50-VU load-test script
- GitHub Actions unit, dependency, secret and container scans

## Prerequisites
- Docker Desktop / Docker Compose
- PowerShell
- Optional: k6 for load tests

## Start locally
```powershell
.\scripts\bootstrap.ps1
docker compose config
docker compose up -d db
.\scripts\provision-db-role.ps1
docker compose up --build -d
docker compose ps
```
The bootstrap script creates `.env` if absent and generates synthetic demo tokens, a Grafana password and the Prometheus metrics credential. Existing `.env` files are preserved; set any remaining placeholder values manually. Never commit `.env`.

## Endpoints
- API: http://localhost:8000
- Swagger: http://localhost:8000/docs
- Health: http://localhost:8000/health
- Grafana: http://localhost:3000
- Prometheus: http://localhost:9090
- Alertmanager: http://localhost:9093

Read the local bearer tokens from `.env` into PowerShell variables:
```powershell
$env:DEMO_USER_TOKEN = (Get-Content .env | Where-Object { $_ -match '^DEMO_USER_TOKEN=' }) -replace '^DEMO_USER_TOKEN=',''
$env:SECOND_DEMO_USER_TOKEN = (Get-Content .env | Where-Object { $_ -match '^SECOND_DEMO_USER_TOKEN=' }) -replace '^SECOND_DEMO_USER_TOKEN=',''
$env:METRICS_TOKEN = (Get-Content .env | Where-Object { $_ -match '^METRICS_TOKEN=' }) -replace '^METRICS_TOKEN=',''
```

Create and poll a job:
```powershell
$headers = @{ Authorization = "Bearer $env:DEMO_USER_TOKEN"; "Idempotency-Key" = [guid]::NewGuid().ToString() }
$job = Invoke-RestMethod -Method Post -Uri http://localhost:8000/api/generate -Headers $headers -ContentType "application/json" -Body '{"prompt":"A fictional product advertisement"}'
Invoke-RestMethod -Uri "http://localhost:8000/api/jobs/$($job.job_id)" -Headers @{ Authorization = "Bearer $env:DEMO_USER_TOKEN" }
```

## Verification
```powershell
docker compose logs --tail=100 api dispatcher worker
docker compose ps
$env:DEMO_USER_TOKEN = (Get-Content .env | Where-Object { $_ -match '^DEMO_USER_TOKEN=' }) -replace '^DEMO_USER_TOKEN=',''
$env:SECOND_DEMO_USER_TOKEN = (Get-Content .env | Where-Object { $_ -match '^SECOND_DEMO_USER_TOKEN=' }) -replace '^SECOND_DEMO_USER_TOKEN=',''
.\security
un-security-smoke.ps1
```
Run unit tests:
```powershell
docker compose exec api pytest -m "not integration" -q
```
Run integration tests:
```powershell
docker compose exec api pytest -m integration -q
```
Check frontend assets:
```powershell
.\security\check-frontend-bundle.ps1
```

Prepare synthetic credits and run k6:
```powershell
.\scripts\prepare-load-test.ps1
k6 run load-tests/k6-generation.js
```

## Repository guide
- `backend/`: API, authentication, worker, dispatcher and data models
- `monitoring/`: Prometheus, Alertmanager and Grafana provisioning
- `load-tests/`: k6 test and measured report template
- `security/`: safe local security smoke test and findings register
- `docs/`: architecture, postmortem, deployment and incident runbooks
- `diagrams/`: Mermaid source for architecture visuals
- `.github/workflows/`: CI and security scanning

## Important limitations
This is a local assessment baseline, not an internet-facing production service. Demo tokens are static synthetic credentials; replace them with OIDC/JWT identity in production. PostgreSQL RLS is not enabled; API-level ownership checks are present but production should add database-enforced tenant isolation and least-privilege roles. No frontend bundle or authorized Cloudflare zone was included, so frontend bundle inspection and Cloudflare WAF configuration remain external evidence tasks. Alertmanager currently exposes firing state locally; external notification delivery needs a configured receiver. Performance figures and alert screenshots must be captured from actual runs, not invented.

See `docs/` for deployment, incident response, architecture, postmortem, security assessment and load-test methodology.
