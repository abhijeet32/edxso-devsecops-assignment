# Security findings register

Status is intentionally marked **implemented / retest pending** until the local smoke test and CI runs have produced evidence.

| ID | Severity | Asset | Finding / evidence | Business impact | Recommended fix / current control | Owner | Retest |
|---|---|---|---|---|---|---|---|
| SEC-01 | High | Job API | Original `X-User-ID` was caller-controlled | Cross-user job lookup risk | Replaced with server-side bearer-token identity mapping | Backend | Pending local integration test |
| SEC-02 | High | Job API | Job lookup must be tenant-scoped | IDOR / job metadata disclosure | Query filters by both job ID and authenticated user; returns 404 | Backend | Pending cross-user test |
| SEC-03 | Medium | API write endpoint | Unbounded generation requests could consume worker capacity | Queue and credit abuse | Redis fixed-window per-user rate limiter | Backend | Pending rate-limit test |
| SEC-04 | Medium | Metrics | Operational metrics could expose internal state | Reconnaissance | Separate metrics bearer token | DevOps | Pending metrics access test |
| SEC-05 | High | Repository | `.env` was present in the uploaded ZIP | Accidental credential exposure if pushed | `.env` excluded from clean package and Git; Gitleaks CI scan | Repository owner | Verify `git ls-files .env` returns no output |
| SEC-06 | Medium | Database | API ownership check is not database RLS | Defense-in-depth gap | Non-superuser runtime role provisioned; add PostgreSQL RLS for production tenant isolation | Database | Runtime role script pending execution; RLS not implemented |
| SEC-07 | Medium | Edge / scraping | No Cloudflare zone or public frontend was supplied | Bot and bundle exposure cannot be fully assessed | Local per-user rate limiter; document WAF and frontend inspection requirements | DevOps | Not applicable locally; external setup required |

## Before/after evidence to capture
1. Before: request with missing bearer token or caller-selected `X-User-ID` was accepted by the original local baseline. After: unauthenticated requests return 401 and caller-supplied identity is ignored.
2. Before: no separate metrics authentication. After: `/metrics` returns 401 without the metrics token and succeeds with the configured monitoring token.

Capture actual terminal output and screenshots after retesting. Do not mark findings closed until evidence is attached.
