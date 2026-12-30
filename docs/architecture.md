# System architecture

```mermaid
flowchart LR
  U[Authenticated user / browser] --> E[Edge security boundary]
  E --> A[FastAPI API]
  A --> DB[(PostgreSQL)]
  A --> R[(Redis rate limiter + RQ broker)]
  DB --> D[Outbox dispatcher]
  D --> R
  R --> W[Generation worker]
  W --> DB
  A --> P[Prometheus metrics]
  P --> G[Grafana dashboard]
  P --> AM[Alertmanager]
  A --> L[Structured JSON logs]
  W --> L
  D --> L
```

## Trust boundaries
- Local Compose binds API, Prometheus, Grafana and Alertmanager to loopback only.
- API bearer tokens map to server-side user IDs; callers cannot select arbitrary `X-User-ID` values.
- PostgreSQL and Redis are private to the Compose network.
- Worker and dispatcher are private services without published host ports.
- Prometheus scrapes `/metrics` using a separate bearer token stored in an ignored local file. The scrape also exports a frontend bundle check; `FrontendApiConfigInvalid` fires if the shipped JavaScript contains a localhost API origin.

This is a local assessment architecture, not a production internet deployment. Production should use managed identity (OIDC), managed secrets, TLS, a real WAF, database migrations, network policies and durable external alert delivery.
