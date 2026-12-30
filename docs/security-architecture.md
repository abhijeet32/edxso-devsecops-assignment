# Security architecture and assessment scope

## Assets, threats, controls and evidence

| Asset | Threat | Primary control | Evidence |
|---|---|---|---|
| User/job records | IDOR / cross-tenant disclosure | Bearer identity mapping + owner-scoped SQL query | `backend/tests/test_api_security.py` |
| API write capacity | Automated abuse | Redis fixed-window per-user rate limit | `edxso_rate_limit_hits_total` |
| Credentials | Accidental source disclosure | `.env` ignored, Gitleaks CI scan | CI Gitleaks job |
| Internal metrics | Operational metadata disclosure | Separate metrics bearer token | Metrics integration test |
| Queue and database | Direct external access | Private Compose network; no host ports | `compose.yaml` |
| Business logic | Reverse engineering / scraping | Server-side worker; no prompt/result listing endpoint | Route inspection |

## Attack surface
- `GET /`: minimal same-origin generation demo UI; token is held in page memory.
- `GET /static/{asset}`: allowlisted static assets with a restrictive CSP.
- `GET /health`, `GET /ready`: health information only.
- `POST /api/generate`: authenticated; validates prompt; rate limited; requires idempotency key.
- `GET /api/jobs/{id}`: authenticated; owner-scoped; returns 404 for another user's job.
- `GET /metrics`: requires a separate monitoring token; hidden from OpenAPI. It also checks the shipped frontend asset for a hard-coded localhost API origin and exports `edxso_frontend_api_config_valid`.
- PostgreSQL and Redis: internal Compose services, no published host ports.
- Grafana, Prometheus and Alertmanager: loopback-only host bindings for local assessment.

## Security limitations
- Demo bearer tokens are static synthetic credentials, not a production identity provider. Use OIDC/JWT validation, short-lived tokens, rotation and MFA for privileged identities in production.
- The Redis limiter is per authenticated user, not a full bot-management system. It does not identify distributed botnets or prevent low-and-slow scraping.
- A minimal same-origin demo UI is included. It does not embed tokens and uses `window.location.origin`; the asset scan checks for hard-coded localhost origins and obvious credential literals. Browser network inspection and an AI-agent interaction test still need to be captured as evidence.
- No Supabase is used. The app connects through a separately provisioned non-superuser runtime role with table/sequence grants; API ownership is enforced in SQLAlchemy. PostgreSQL row-level security is not enabled in this local baseline. Production multi-tenant deployment should add RLS or equivalent database-enforced tenant isolation.
- Cloudflare is not provisioned in this local-only stack. Put the API behind Cloudflare WAF / rate limiting only when a domain and authorized zone are available. Do not claim Cloudflare controls are active in local Compose.

## Safe retest
Run `security/run-security-smoke.ps1` against the local stack using only synthetic tokens. It checks missing authentication, cross-user job access and metrics access. Do not point it at EDXSO production or any third-party target.
