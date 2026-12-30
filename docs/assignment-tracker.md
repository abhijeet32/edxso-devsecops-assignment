# Assignment 1 implementation tracker

This tracker separates code added in this repository from checks that still require execution or external assets. It is not a claim that the assignment is fully complete.

| Task | Weight | Current state | Remaining acceptance evidence |
|---|---:|---|---|
| 1. Background jobs and safe credits | 20% | Core implemented in existing backend | Re-run end-to-end success, duplicate idempotency, failure/refund and worker lease recovery tests; capture DB evidence |
| 2. Reproducible infrastructure | Included in DevOps 20% | Compose stack and bootstrap added | Run clean setup on a fresh volume; verify rollback; confirm no secrets tracked |
| 3. Monitoring and alerts | 10% | Prometheus, Grafana dashboard and five alert rules added | Run stack; verify scrape, dashboard and at least one firing alert; a bundle-origin alert now checks the shipped frontend asset for localhost API URLs |
| 4. Load testing | Included in DevOps 20% | 50-VU k6 script and report template added | Run baseline and optimized tests; record actual throughput, p95, failures and queue behaviour |
| 5. Incident postmortem | Included in visual/documentation 10% | Blameless postmortem drafted from supplied fictional timeline | Review assumptions and complete owner/date fields if requested |
| 6. App/API/database/bot security | 50% combined | Bearer auth, ownership check, rate limiting and metrics protection added | Run security tests; verify runtime-role provisioning; RLS remains a defense-in-depth limitation; inspect real frontend bundle/network; configure real edge/WAF and run controlled scraping test |
| 7. DevSecOps automation | 10% | CI workflow includes tests, pip-audit, Gitleaks and Trivy | Push to GitHub and resolve actual scan findings; verify release gate behaviour and capture run evidence |

## Current known limitations
- A minimal same-origin frontend is now included. Browser network inspection and a controlled AI-agent interaction capture still need to be performed. No public domain or authorized Cloudflare zone was supplied, so live edge/WAF configuration remains blocked.
- PostgreSQL is used rather than Supabase. API-level tenant ownership checks exist, but database RLS and a separate least-privilege runtime role are not yet applied.
- Alertmanager is configured for local alert state; an email/chat receiver is not configured.
- No load-test measurements, dashboard screenshots or alert-firing screenshots have been generated. They must come from actual runs.
- The demo identity uses static synthetic bearer tokens. This is an assessment fixture, not production authentication.

## Completion rule
A task is marked complete only when its implementation, execution result and evidence artifact are present. If a requirement depends on missing frontend or external infrastructure, document it as blocked rather than claiming completion.
