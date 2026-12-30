# Implementation notes

## Background jobs and credit safety
- The API writes the generation job, credit reservation and outbox event in one PostgreSQL transaction.
- The dispatcher publishes pending outbox events to Redis/RQ using stable RQ job IDs.
- Workers claim jobs under a PostgreSQL row lock and receive a unique execution token plus a lease expiry.
- Duplicate deliveries are ignored while a valid processing lease exists.
- Recovery detects expired worker leases and requeues a subsequent attempt through a new outbox event, or releases reserved credits on terminal failure.
- A stale worker cannot finalize after a newer attempt claims the job because its execution token no longer matches.
- Credits remain reserved during retries. They are deducted once on success or released once on terminal failure.

## Security changes
- `X-User-ID` is no longer trusted. A bearer token maps to a server-side synthetic user ID.
- Job lookups always include both job ID and authenticated user ID.
- Reusing an idempotency key with a different prompt returns HTTP 409.
- Generation requests use a Redis fixed-window per-user rate limit.
- `/metrics` requires a separate monitoring bearer token.
- API, worker and dispatcher remain on a private Compose network; host ports bind to loopback.

## Deployment
Use `scripts/bootstrap.ps1`, then `docker compose up --build -d`. See `docs/deployment-runbook.md`.

## Important limitations
- Lease renewal/heartbeats are not implemented. The configured lease must exceed the maximum generation duration.
- `create_all` is a development bootstrap, not a production migration strategy; use Alembic for schema evolution.
- Demo tokens are static synthetic credentials. Replace with OIDC/JWT validation before production.
- PostgreSQL RLS and a separate least-privilege application role are not yet applied.
- The generator is simulated with a sleep; no external video provider is integrated.
- No frontend source was included in the supplied ZIP, so client bundle inspection and the localhost-URL release check remain blocked.
