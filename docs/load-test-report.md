# Load-test report

## Status
**Not yet measured.** This repository includes `load-tests/k6-generation.js`; no performance result is claimed until it is run against the local Compose environment.

## Test configuration
- Tool: k6
- Scenario: 50 virtual users, one concurrent create-and-poll iteration each (60-second maximum)
- Operation: authenticated `POST /api/generate`, followed by owner-authorized `GET /api/jobs/{id}`
- Test data: synthetic prompts and two local demo identities
- Target: `http://127.0.0.1:8000`
- Generation simulation: configured in `.env` (default 30 seconds)
- Infrastructure: record CPU, memory, Docker Desktop version, OS, and worker count at execution time.

## Prepare and run
Only run this against the local synthetic environment, when no other test jobs are active. It resets the two synthetic demo users to 1,000 credits each:
```powershell
.\scripts\prepare-load-test.ps1
$env:DEMO_USER_TOKEN = (Get-Content .env | Where-Object { $_ -match '^DEMO_USER_TOKEN=' }) -replace '^DEMO_USER_TOKEN=',''
$env:SECOND_DEMO_USER_TOKEN = (Get-Content .env | Where-Object { $_ -match '^SECOND_DEMO_USER_TOKEN=' }) -replace '^SECOND_DEMO_USER_TOKEN=',''
k6 run load-tests/k6-generation.js
```

Save the actual console output to `load-tests/results/` and record:
- requests/second (throughput)
- p50, p90 and p95 request latency
- HTTP failure rate
- accepted jobs and terminal job outcomes
- maximum queue depth and worker count
- CPU/memory and the first observed bottleneck.

## Before/after table
| Measure | Baseline | After tuning |
|---|---:|---:|
| Throughput | Not measured | Not measured |
| p95 API latency | Not measured | Not measured |
| HTTP failure rate | Not measured | Not measured |
| Peak queue depth | Not measured | Not measured |
| Worker capacity | Not measured | Not measured |

Do not fill these fields with estimates. Run the same script, duration, test data and host configuration for both measurements. Document each tuning change and repeat the test.
