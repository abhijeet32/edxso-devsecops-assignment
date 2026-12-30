# Blameless incident postmortem — fictional video generation outage

> This report analyzes only the fictional incident supplied in the EDXSO assignment. No real EDXSO systems or customer data were accessed.

## Executive summary
A manually deployed frontend release caused the Generate Video journey to fail because the production frontend called `http://localhost:8000/api`. In a customer's browser, `localhost` refers to the customer's own device, not the hosted API. Sign-ups continued while generation requests failed and credits were deducted. The supplied incident timeline states that 312 generations failed and credits remained unrefunded when the old frontend was restored.

## Impact
- 312 fictional generation attempts failed.
- Credits were deducted without successful generation.
- Customers experienced a broken core workflow and delayed support response.
- The incident exposed gaps in deployment validation, end-to-end monitoring, credit settlement and release governance.
- Exact affected account count and total credit liability must be determined from authoritative job and ledger records; they must not be inferred from the generation count alone.

## Timeline (IST, supplied)
| Time | Event |
|---|---|
| 10:05 | New frontend version deployed manually on Friday morning. |
| 10:20 | Sign-ups continue; Generate Video fails while credits are deducted. |
| 12:40 | First customer complaint arrives through WhatsApp. |
| 13:30 | Developer identifies production frontend calling `http://localhost:8000/api`. |
| 14:10 | Previous version restored manually; 312 generations failed and refunds remain outstanding. |

## Root cause and contributing conditions
**Root cause:** the deployed frontend artifact contained an environment-specific localhost API URL rather than the production API origin.

**Contributing conditions:**
1. No build-time configuration validation rejected localhost in a production artifact.
2. No post-deployment synthetic transaction exercised the complete generate journey.
3. Monitoring did not detect the sudden rise in failed generation journeys within five minutes.
4. Credit deduction was not coupled to successful generation or a reliable reconciliation process.
5. Manual deployment and rollback lacked an approved, repeatable release process.
6. Customer support was the first effective detection channel.

This is a systems analysis, not an attribution of individual fault.

## Credit reconciliation and customer recovery
1. Freeze further credit debits for failed or uncertain jobs until the reconciliation query is validated.
2. Export affected job IDs, user IDs, creation timestamps, terminal statuses, attempt counts and credit ledger entries for the incident window.
3. Join failed jobs to ledger transactions using immutable job IDs and idempotency keys; identify duplicate debits and already-refunded entries.
4. Classify each record as succeeded, failed, pending/unknown, refunded or duplicate. Do not refund pending jobs until their final state is established.
5. For every confirmed failed generation with a debit and no prior refund, issue one compensating credit transaction with a unique idempotency reference.
6. Reconcile aggregate debits, refunds and outstanding liability; require a second-person review before posting bulk adjustments.
7. Notify affected customers with the incident summary, credit adjustment and support contact.
8. Retain an auditable export of the before/after balances and adjustment IDs.

Example investigation query (adapt column names to the production ledger schema; this is not executable against the supplied demo schema without a ledger table):

```sql
SELECT user_id, job_id, transaction_type, amount, created_at
FROM credit_ledger
WHERE created_at >= :incident_start
  AND created_at < :incident_end
ORDER BY user_id, job_id, created_at;
```

## Corrective and preventive actions

| Priority | Action | Owner |
|---|---|---|
| P0 | Reject production frontend builds containing localhost API origins | Frontend lead |
| P0 | Add post-deployment synthetic generation and status polling | DevOps |
| P0 | Make credit debit/refund idempotent and reconcile failed jobs | Backend lead |
| P1 | Alert on generation failures and missing successful jobs within five minutes | SRE |
| P1 | Deploy through reviewed CI/CD with health checks and automatic rollback | DevOps |
| P1 | Add an end-to-end test using the production-like built frontend | QA |
| P2 | Add customer-impact dashboard and incident communication template | Product / Support |

## Controls that would have prevented or shortened the incident
- Build-time URL allowlist and production artifact scan.
- Automated integration test against the built frontend.
- Canary deployment and automatic rollback on synthetic transaction failure.
- Alert on failed-generation ratio, API 5xx rate and abnormal credit/job mismatch.
- Transactional credit reservation and success-only settlement, with reconciliation of abandoned jobs.
- Correlation IDs from browser request through API, queue, worker and database.

## Follow-up verification
Each action is closed only after a test or deployment artifact demonstrates the control. The incident figures above are fictional inputs from the assignment, not measurements from this repository.
