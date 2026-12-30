import logging
import hmac
from pathlib import Path
import re
from rq import Worker
import time
import uuid
from contextlib import asynccontextmanager
from fastapi import Depends, FastAPI, Header, HTTPException, Request, Response
from fastapi.responses import FileResponse
from prometheus_client import Counter, Histogram, Gauge, generate_latest, CONTENT_TYPE_LATEST
from sqlalchemy import func
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from redis.exceptions import RedisError
from app.auth import DEMO_USER_ID, SECOND_DEMO_USER_ID, authenticate
from app.config import settings
from app.database import Base, SessionLocal, engine
from app.logging_config import configure_logging
from app.models import GenerationJob, OutboxEvent, User
from app.queue import redis_conn, generation_queue
from app.schemas import GenerateRequest, GenerateResponse, JobResponse

configure_logging(settings.log_level)
log = logging.getLogger("api")
STATIC_DIR = Path(__file__).resolve().parent.parent / "static"
REQUESTS = Counter("edxso_http_requests_total", "HTTP requests", ["method", "path", "status"])
LATENCY = Histogram("edxso_http_request_duration_seconds", "HTTP request latency", ["method", "path"])
AUTH_FAILURES = Counter("edxso_auth_failures_total", "Authentication failures")
RATE_LIMIT_HITS = Counter("edxso_rate_limit_hits_total", "Rate limit rejections")
QUEUE_DEPTH = Gauge("edxso_generation_queue_depth", "Queued RQ generation jobs")
WORKER_COUNT = Gauge("edxso_rq_workers", "Connected RQ workers")
JOBS_BY_STATUS = Gauge("edxso_generation_jobs", "Generation jobs by status", ["status"])
FAILED_JOBS_5M = Gauge("edxso_generation_failed_jobs_5m", "Generation jobs failed in the last five minutes")
FRONTEND_CONFIG_VALID = Gauge("edxso_frontend_api_config_valid", "Frontend API origin is not hard-coded to localhost")

@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        for uid, email in ((DEMO_USER_ID, "demo@example.test"), (SECOND_DEMO_USER_ID, "demo2@example.test")):
            if not db.get(User, uid):
                db.add(User(id=uid, email=email, credits_balance=10, credits_reserved=0))
        db.commit()
    log.info("demo_users_ready", extra={"user_id": str(DEMO_USER_ID)})
    yield

app = FastAPI(title="EDXSO Async Generation API", version="1.0.0", lifespan=lifespan)

@app.middleware("http")
async def request_context(request: Request, call_next):
    request_id = request.headers.get("X-Request-ID", str(uuid.uuid4()))[:128]
    request.state.request_id = request_id
    started = time.perf_counter()
    status_code = 500
    try:
        response = await call_next(request)
        status_code = response.status_code
        response.headers["X-Request-ID"] = request_id
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Referrer-Policy"] = "no-referrer"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Content-Security-Policy"] = "default-src 'self'; script-src 'self'; style-src 'self'; connect-src 'self'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'"
        return response
    finally:
        route = request.scope.get("route")
        path = getattr(route, "path", request.url.path)
        REQUESTS.labels(request.method, path, str(status_code)).inc()
        LATENCY.labels(request.method, path).observe(time.perf_counter() - started)
        log.info("http_request_completed", extra={"request_id": request_id,
                 "method": request.method, "path": path, "status_code": status_code})

@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    if exc.status_code == 401:
        AUTH_FAILURES.inc()
    from fastapi.responses import JSONResponse
    return JSONResponse(status_code=exc.status_code, content={"detail": exc.detail},
                        headers=exc.headers)

@app.get("/", include_in_schema=False)
def frontend():
    return FileResponse(STATIC_DIR / "index.html")

@app.get("/static/{asset_name}", include_in_schema=False)
def static_asset(asset_name: str):
    if asset_name not in {"app.js", "styles.css"}:
        raise HTTPException(status_code=404, detail="Asset not found")

    return FileResponse(STATIC_DIR / asset_name)

@app.get("/health")
def health():
    try:
        redis_conn.ping()
        with engine.connect() as conn:
            conn.exec_driver_sql("SELECT 1")
        return {"status": "ok", "dependencies": {"database": "ok", "redis": "ok"}}
    except Exception:
        raise HTTPException(status_code=503, detail="Dependency unavailable")

@app.get("/ready")
def ready():
    return health()


@app.get("/metrics", include_in_schema=False)
def metrics(authorization: str | None = Header(default=None)):
    if not settings.metrics_enabled:
        raise HTTPException(status_code=404, detail="Not found")

    if (
        not authorization
        or not authorization.startswith("Bearer ")
        or not hmac.compare_digest(
            authorization[7:].strip(),
            settings.metrics_token
        )
    ):
        raise HTTPException(
            status_code=401,
            detail="Metrics credentials required"
        )

    # 1. Frontend configuration metrics
    try:
        static_dir = Path(__file__).resolve().parent.parent / "static"

        frontend_assets = (
            (static_dir / "app.js").read_text(encoding="utf-8")
            + (static_dir / "index.html").read_text(encoding="utf-8")
        )

        has_localhost = bool(
            re.search(
                r"https?://(?:localhost|127[.]0[.]0[.]1)",
                frontend_assets,
                re.I
            )
        )

        FRONTEND_CONFIG_VALID.set(0 if has_localhost else 1)

    except Exception:
        FRONTEND_CONFIG_VALID.set(0)

    # 2. Generation queue depth
    try:
        QUEUE_DEPTH.set(generation_queue.count)
    except Exception:
        QUEUE_DEPTH.set(-1)

    # 3. Connected RQ workers
    try:
        workers = Worker.all(connection=redis_conn)

        generation_workers = [
            worker
            for worker in workers
            if any(
                queue.name == generation_queue.name
                for queue in worker.queues
            )
        ]

        WORKER_COUNT.set(len(generation_workers))

    except Exception:
        WORKER_COUNT.set(-1)

    # 4. Database job status metrics
    try:
        with SessionLocal() as db:
            rows = (
                db.query(
                    GenerationJob.status,
                    func.count(GenerationJob.id)
                )
                .group_by(GenerationJob.status)
                .all()
            )

            for state in ("queued", "processing", "succeeded", "failed"):
                JOBS_BY_STATUS.labels(state).set(0)

            for state, count in rows:
                JOBS_BY_STATUS.labels(state).set(count)

            from datetime import datetime, timedelta, timezone

            cutoff = datetime.now(timezone.utc) - timedelta(minutes=5)

            failed_count = (
                db.query(func.count(GenerationJob.id))
                .filter(
                    GenerationJob.status == "failed",
                    GenerationJob.updated_at >= cutoff
                )
                .scalar()
                or 0
            )

            FAILED_JOBS_5M.set(failed_count)

    except Exception:
        pass

    return Response(
        generate_latest(),
        media_type=CONTENT_TYPE_LATEST
    )



def enforce_rate_limit(user_id: uuid.UUID, request: Request):
    key = f"ratelimit:{user_id}:{int(time.time()) // settings.rate_limit_window_seconds}"
    try:
        count = redis_conn.incr(key)
        if count == 1:
            redis_conn.expire(key, settings.rate_limit_window_seconds + 1)
    except RedisError:
        # Fail closed for write operations if the shared limiter is unavailable.
        raise HTTPException(status_code=503, detail="Rate limiter unavailable")
    if count > settings.rate_limit_requests:
        RATE_LIMIT_HITS.inc()
        raise HTTPException(status_code=429, detail="Rate limit exceeded")

@app.post("/api/generate", response_model=GenerateResponse, status_code=202)
def create_generation(
    payload: GenerateRequest,
    request: Request,
    user_id: uuid.UUID = Depends(authenticate),
    idempotency_key: str = Header(alias="Idempotency-Key"),
):
    enforce_rate_limit(user_id, request)
    if not idempotency_key or len(idempotency_key) > 128:
        raise HTTPException(status_code=400, detail="A valid Idempotency-Key is required")
    with SessionLocal() as db:
        existing = db.execute(select(GenerationJob).where(
            GenerationJob.user_id == user_id,
            GenerationJob.idempotency_key == idempotency_key
        )).scalar_one_or_none()
        if existing:
            if existing.prompt != payload.prompt:
                raise HTTPException(status_code=409, detail="Idempotency-Key was already used with a different request")
            return GenerateResponse(job_id=str(existing.id), status=existing.status)
        user = db.execute(select(User).where(User.id == user_id).with_for_update()).scalar_one_or_none()
        if not user:
            raise HTTPException(status_code=404, detail="User not found")
        if user.credits_balance - user.credits_reserved < settings.generation_credits:
            raise HTTPException(status_code=402, detail="Insufficient credits")
        user.credits_reserved += settings.generation_credits
        job = GenerationJob(user_id=user_id, idempotency_key=idempotency_key,
            prompt=payload.prompt, status="queued", credits_reserved=settings.generation_credits,
            max_attempts=3)
        db.add(job)
        db.flush()
        db.add(OutboxEvent(event_type="generation.requested", job_id=job.id,
            dedupe_key=f"generation:{job.id}:initial", status="pending"))
        try:
            db.commit()
        except IntegrityError:
            db.rollback()
            existing = db.execute(select(GenerationJob).where(
                GenerationJob.user_id == user_id,
                GenerationJob.idempotency_key == idempotency_key)).scalar_one()
            if existing.prompt != payload.prompt:
                raise HTTPException(status_code=409, detail="Idempotency-Key was already used with a different request")
            return GenerateResponse(job_id=str(existing.id), status=existing.status)
        job_id = str(job.id)
    log.info("generation_accepted", extra={"job_id": job_id, "user_id": str(user_id),
             "request_id": getattr(request.state, "request_id", "")})
    return GenerateResponse(job_id=job_id, status="queued")

@app.get("/api/jobs/{job_id}", response_model=JobResponse)
def get_job(job_id: str, request: Request, user_id: uuid.UUID = Depends(authenticate)):
    enforce_rate_limit(user_id, request)
    try:
        jid = uuid.UUID(job_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid identifier")
    with SessionLocal() as db:
        job = db.execute(select(GenerationJob).where(
            GenerationJob.id == jid, GenerationJob.user_id == user_id
        )).scalar_one_or_none()
        if not job:
            # 404 avoids confirming that another user's identifier exists.
            raise HTTPException(status_code=404, detail="Job not found")
        return JobResponse(job_id=str(job.id), status=job.status, error_code=job.error_code)
