# Security incident response runbook

1. **Triage:** record alert name, timestamp, affected service, request IDs, job IDs, user scope and severity. Confirm whether the signal is a test or a real incident.
2. **Contain:** rate-limit or temporarily disable the affected endpoint; revoke/rotate exposed credentials; isolate compromised workloads. Avoid deleting containers or volumes before preserving evidence.
3. **Preserve evidence:** export structured logs, Prometheus alert state, CI run IDs, image digests and relevant database audit/job records. Restrict access and record chain of custody.
4. **Investigate:** determine initial access, affected identities, data accessed, job/credit impact and persistence. Use read-only queries first.
5. **Remediate:** patch the vulnerable code/configuration, rotate credentials, rebuild images and run unit, integration and security regression tests.
6. **Recover:** deploy a verified artifact, confirm health and synthetic end-to-end generation, reconcile credits and monitor elevated alerts.
7. **Communicate:** provide timely factual updates to the incident lead, affected users and required stakeholders. State known impact and uncertainty; do not speculate.
8. **Learn:** write a blameless postmortem with owners, priorities, deadlines and evidence required for closure.

## Severity guide
- Critical: confirmed unauthorized access, secret compromise or broad tenant data exposure.
- High: exploitable authorization bypass or sustained service/credit abuse.
- Medium: limited exposure or a control failure requiring additional conditions.
- Low: hardening gap without demonstrated exploitability.

Only test against the supplied local demo environment or systems with written authorization.
