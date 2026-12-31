# Load-test report

## Status

**Measured successfully.** The local Docker Compose environment completed
50 concurrent generation workflows with 100% successful checks and zero
HTTP failures.

## Test configuration

- Tool: Grafana k6 (Docker)
- Scenario: 50 virtual users
- Iterations: 50
- Operation: authenticated POST /api/generate followed by owner-authorized
  GET /api/jobs/{id}
- Test data: two synthetic demo identities
- Target: http://host.docker.internal:8000
- Infrastructure: Docker Compose, one worker container
- Execution environment: Windows with Docker Desktop

## Latest measured results

| Metric | Result |
|---|---:|
| Virtual users | 50 |
| Completed iterations | 50 |
| HTTP requests | 100 |
| Successful checks | 100/100 |
| HTTP failures | 0% |
| Average job creation latency | 398.10 ms |
| Median job creation latency | 380.71 ms |
| p90 job creation latency | 638.76 ms |
| p95 job creation latency | 687.23 ms |
| Maximum job creation latency | 711.87 ms |
| HTTP request rate | 56.98 req/s |

## Threshold evaluation

| Threshold | Requirement | Actual | Result |
|---|---|---|---|
| HTTP failure rate | < 5% | 0% | PASS |
| Job creation p95 | < 1500 ms | 687.23 ms | PASS |

Both thresholds passed according to the k6 console output.
The process exited with code 0.

## Baseline comparison

| Measure | Baseline | Latest run |
|---|---:|---:|
| HTTP request rate | 50.77 req/s | 56.98 req/s |
| Average job creation latency | 535.75 ms | 398.10 ms |
| p95 job creation latency | 910.30 ms | 687.23 ms |
| HTTP failure rate | 0% | 0% |
| Completed iterations | 50 | 50 |
| Successful checks | 100% | 100% |

The latest observed run had approximately 25.7% lower average
job creation latency and 24.5% lower p95 job creation latency
than the recorded baseline.

These are observed run-to-run differences, not proof of a specific
optimization, since no controlled tuning comparison has been established.

## Infrastructure observations and limitations

- One worker container was running during environment verification.
- Peak queue depth during the load test was not recorded.
- CPU and memory utilization during execution were not recorded.
- Maximum sustainable worker capacity has not been established.
- The test validates 50 concurrent workflows, not sustained production-scale capacity.

## Evidence

- load-tests/results/baseline-load-test.txt
- load-tests/results/current-load-test.txt
- Raw JSON summary retained locally; excluded from Git because its threshold flags conflict with the successful k6 console output.

## Reproducibility

Use scripts/prepare-load-test.ps1 to reset synthetic demo-user credits
before running the test.

Run load-tests/k6-generation.js using the Grafana k6 Docker image.
Keep the baseline intact and save subsequent results separately.

## Verification note

The saved JSON summary contains threshold flags inconsistent with the
console output. The console reported both thresholds passing and exit
code 0. The discrepancy should be investigated before relying on
the JSON threshold flags for automated reporting.
