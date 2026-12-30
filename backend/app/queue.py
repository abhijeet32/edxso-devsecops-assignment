from redis import Redis
from rq import Queue
from app.config import settings

redis_conn = Redis.from_url(settings.redis_url)
generation_queue = Queue("generation", connection=redis_conn, default_timeout=300)
