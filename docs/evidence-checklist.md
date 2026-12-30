# Visual and test evidence checklist

Capture these artifacts from the actual local run. Do not fabricate screenshots or mark a check as passed without the corresponding output.

| Evidence | Capture method | Suggested file |
|---|---|---|
| Compose stack healthy | `docker compose ps` showing API, DB, Redis, worker, dispatcher, Prometheus, Grafana and Alertmanager | `evidence/compose-healthy.png` |
| Normal job success | UI at `/` plus job status and worker success log | `evidence/job-success.png` |
| Credit settlement | SQL output for demo user's balance/reserved credits and job status | `evidence/credit-settlement.png` |
| Cross-user authorization denial | Output from `security/run-security-smoke.ps1` | `evidence/authorization-denied.png` |
| Rate-limit enforcement | 429 output from security smoke test | `evidence/rate-limit-429.png` |
| Metrics protection | 401 without token / successful scrape with token | `evidence/metrics-auth.png` |
| Grafana dashboard | Overview dashboard with request rate, latency, queue, worker, jobs and security events | `evidence/grafana-dashboard.png` |
| Alert firing | Stop worker in local test environment; wait for `NoGenerationWorker` to fire in Prometheus/Alertmanager | `evidence/alert-firing.png` |
| Frontend localhost alert | Temporarily test a fixture bundle containing localhost origin, verify metric is 0 and alert fires; restore valid asset afterwards | `evidence/frontend-config-alert.png` |
| Load test | k6 console summary, host resource measurements and queue depth | `evidence/k6-results.png` |
| CI security gates | GitHub Actions run showing tests, pip-audit, Gitleaks and Trivy results | `evidence/ci-security.png` |

Create `evidence/` only after the runs. Never include bearer tokens, passwords, customer data or full unredacted environment files in screenshots.
