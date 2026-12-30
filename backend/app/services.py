import logging
import time
import uuid
from datetime import datetime, timedelta, timezone
from sqlalchemy import select
from app.config import settings
from app.database import SessionLocal
from app.models import GenerationJob, OutboxEvent, User

log = logging.getLogger("generation")

def utcnow():
    return datetime.now(timezone.utc)

def process_generation(job_id: str):
    """Claim a job with a lease, execute it, and finalize only with the current fencing token."""
    token = str(uuid.uuid4())
    with SessionLocal() as db:
        job = db.execute(
            select(GenerationJob).where(GenerationJob.id == uuid.UUID(job_id)).with_for_update()
        ).scalar_one_or_none()
        if not job or job.status in ("succeeded", "failed"):
            return
        now = utcnow()
        if job.status == "processing" and job.lease_expires_at and job.lease_expires_at > now:
            log.info("duplicate_delivery_ignored", extra={"job_id": job_id})
            return
        if job.attempt_count >= job.max_attempts:
            _fail_and_release(db, job, "MAX_ATTEMPTS_EXCEEDED")
            db.commit()
            return
        job.attempt_count += 1
        job.status = "processing"
        job.execution_token = token
        job.lease_expires_at = now + timedelta(seconds=settings.worker_lease_seconds)
        job.updated_at = now
        db.commit()
        log.info("generation_started", extra={"job_id": job_id, "attempt": job.attempt_count})

    try:
        time.sleep(settings.generation_seconds)
        with SessionLocal() as db:
            job = db.execute(
                select(GenerationJob).where(GenerationJob.id == uuid.UUID(job_id)).with_for_update()
            ).scalar_one_or_none()
            if not job or job.status != "processing" or job.execution_token != token:
                log.warning("stale_worker_result_discarded", extra={"job_id": job_id})
                return
            user = db.execute(
                select(User).where(User.id == job.user_id).with_for_update()
            ).scalar_one()
            user.credits_balance -= job.credits_reserved
            user.credits_reserved -= job.credits_reserved
            job.status = "succeeded"
            job.error_code = None
            job.execution_token = None
            job.lease_expires_at = None
            job.updated_at = utcnow()
            db.commit()
            log.info("generation_succeeded", extra={"job_id": job_id})
    except Exception:
        log.exception("generation_execution_error", extra={"job_id": job_id})
        with SessionLocal() as db:
            job = db.execute(
                select(GenerationJob).where(GenerationJob.id == uuid.UUID(job_id)).with_for_update()
            ).scalar_one_or_none()
            if job and job.status == "processing" and job.execution_token == token:
                job.execution_token = None
                job.lease_expires_at = utcnow()
                job.error_code = "GENERATION_ATTEMPT_FAILED"
                job.updated_at = utcnow()
                db.commit()
        raise

def _fail_and_release(db, job, error_code):
    user = db.execute(
        select(User).where(User.id == job.user_id).with_for_update()
    ).scalar_one()
    user.credits_reserved -= job.credits_reserved
    job.status = "failed"
    job.error_code = error_code
    job.execution_token = None
    job.lease_expires_at = None
    job.updated_at = utcnow()

def recover_expired_jobs():
    """Requeue expired worker leases; release reserved credits after max attempts."""
    recovered = 0
    failed = 0
    with SessionLocal() as db:
        jobs = db.execute(
            select(GenerationJob)
            .where(
                GenerationJob.status == "processing",
                GenerationJob.lease_expires_at.is_not(None),
                GenerationJob.lease_expires_at <= utcnow(),
            )
            .with_for_update(skip_locked=True)
            .limit(100)
        ).scalars().all()

        for job in jobs:
            if job.attempt_count >= job.max_attempts:
                _fail_and_release(db, job, "MAX_ATTEMPTS_EXCEEDED")
                failed += 1
                continue

            job.status = "queued"
            job.execution_token = None
            job.lease_expires_at = None
            job.error_code = "WORKER_LEASE_EXPIRED"
            job.updated_at = utcnow()
            db.add(OutboxEvent(
                event_type="generation.requested",
                job_id=job.id,
                dedupe_key=f"generation:{job.id}:recovery:{job.attempt_count}",
                status="pending",
                available_at=utcnow(),
            ))
            recovered += 1
        db.commit()
    if recovered or failed:
        log.warning("job_recovery_sweep", extra={"recovered": recovered, "failed": failed})
    return {"recovered": recovered, "failed": failed}
