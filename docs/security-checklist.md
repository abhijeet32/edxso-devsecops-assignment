# Security Verification Checklist

## Authentication and Authorization

- [x] Missing authentication rejected.
- [x] Cross-user job access denied.
- [x] Invalid identifiers handled safely.
- [x] Job ownership enforced in database queries.
- [ ] Privileged-role authorization reviewed.

## API Security

- [x] Redis-backed rate limiting.
- [x] Idempotency key validation.
- [x] Metrics endpoint protected by separate bearer token.
- [x] Static frontend uses same-origin API configuration.
- [ ] Browser network inspection evidence captured.
- [ ] Controlled scraping test documented.

## Database Security

- [x] PostgreSQL isolated on private Compose network.
- [x] Runtime database role separated from administrative access.
- [x] Application-level job ownership enforcement.
- [ ] Database grants independently verified.
- [ ] PostgreSQL RLS not implemented; documented limitation.

## Secrets Management

- [x] Environment-based configuration.
- [x] .env excluded from Git.
- [x] Gitleaks configured in CI.
- [ ] Final repository secret scan verified.
- [ ] .env.example checked for placeholders only.

## Container and CI/CD Security

- [x] Docker-based services.
- [x] Dependency scanning configured.
- [x] Container image scanning configured.
- [x] Secret scanning configured.
- [ ] Successful GitHub Actions execution captured.
- [ ] Release-blocking policies verified.

## Edge and Bot Protection

- [x] Application-level rate limiting.
- [ ] Cloudflare WAF not deployed.
- [ ] Distributed bot protection not implemented.
- [ ] Controlled scraping mitigation limitations documented.

## Monitoring and Incident Response

- [x] Prometheus metrics.
- [x] Grafana dashboard.
- [x] Alertmanager integration.
- [x] Worker availability alert tested.
- [x] Authentication failure alert tested.
- [x] Rate-limit alert tested.
- [x] Structured JSON worker logs.
- [ ] Final alert evidence organised.

## Remediation Evidence

- [ ] At least two findings documented with before/after evidence.
- [ ] Retest results recorded.
- [ ] Findings register includes severity, impact, owner and status.

## Final Verification

- [ ] All tests executed successfully.
- [ ] No actual secrets committed.
- [ ] Documentation reviewed.
- [ ] Repository ready for public submission.
