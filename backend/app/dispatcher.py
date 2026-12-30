import logging
import time
from datetime import datetime, timedelta, timezone
from redis.exceptions import RedisError
from rq.job import Job
from rq.exceptions import NoSuchJobError
from sqlalchemy import or_, select
from app.config import settings
from app.database import SessionLocal
from app.logging_config import configure_logging
from app.models import OutboxEvent
from app.queue import generation_queue, redis_conn
from app.services import process_generation, recover_expired_jobs

log = logging.getLogger("outbox")

def utcnow():
    return datetime.now(timezone.utc)

def dispatch_one():
    """Claim one outbox row, publish it, then mark it published.

    A crash after Redis enqueue but before the DB update can cause redelivery.
    The stable RQ job ID and worker-side DB lease make that safe.
    """
    with SessionLocal() as db:
        event = db.execute(
            select(OutboxEvent)
            .where(
                or_(
                    (OutboxEvent.status == "pending") & (OutboxEvent.available_at <= utcnow()),
                    (OutboxEvent.status == "processing") & (OutboxEvent.locked_until <= utcnow()),
                )
            )
            .order_by(OutboxEvent.created_at)
            .with_for_update(skip_locked=True)
            .limit(1)
        ).scalar_one_or_none()
        if not event:
            return False
        event.status = "processing"
        event.attempts += 1
        event.locked_until = utcnow() + timedelta(seconds=settings.outbox_lock_seconds)
        event_id = str(event.id)
        job_id = str(event.job_id)
        db.commit()

    queue_job_id = f"outbox-{event_id}"
    try:
        try:
            Job.fetch(queue_job_id, connection=redis_conn)
            # A previous dispatch already created this queue item.
        except NoSuchJobError:
            generation_queue.enqueue(
                process_generation,
                job_id,
                job_id=queue_job_id,
                result_ttl=3600,
                failure_ttl=86400,
            )
        with SessionLocal() as db:
            event = db.get(OutboxEvent, event_id)
            if event:
                event.status = "published"
                event.published_at = utcnow()
                event.locked_until = None
                event.last_error = None
                db.commit()
        log.info("outbox_event_published", extra={"job_id": job_id, "event_id": event_id})
    except Exception as exc:
        log.exception("outbox_publish_failed", extra={"job_id": job_id, "event_id": event_id})
        with SessionLocal() as db:
            event = db.get(OutboxEvent, event_id)
            if event:
                event.status = "pending"
                event.locked_until = None
                event.available_at = utcnow() + timedelta(seconds=min(60, 2 ** min(event.attempts, 6)))
                event.last_error = str(exc)[:2000]
                db.commit()
    return True

def run():
    configure_logging(settings.log_level)
    log.info("outbox_dispatcher_starting")
    while True:
        try:
            recover_expired_jobs()
            dispatched = dispatch_one()
            if not dispatched:
                time.sleep(settings.outbox_poll_seconds)
        except Exception:
            log.exception("dispatcher_loop_error")
            time.sleep(settings.outbox_poll_seconds)

if __name__ == "__main__":
    run()
