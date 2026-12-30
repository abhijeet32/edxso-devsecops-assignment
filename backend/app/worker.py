import logging
from rq import Worker
from app.queue import redis_conn
from app.logging_config import configure_logging
from app.config import settings

if __name__ == "__main__":
    configure_logging(settings.log_level)
    logging.getLogger(__name__).info("worker_starting")
    Worker(["generation"], connection=redis_conn).work()
