from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    database_url: str
    redis_url: str = "redis://redis:6379/0"
    generation_seconds: int = 30
    generation_credits: int = 1
    worker_lease_seconds: int = 90
    recovery_poll_seconds: int = 10
    outbox_poll_seconds: int = 2
    outbox_lock_seconds: int = 30
    log_level: str = "INFO"
    demo_user_token: str = "local-demo-token-change-me"
    second_demo_user_token: str = "local-user2-token-change-me"
    rate_limit_requests: int = 60
    rate_limit_window_seconds: int = 60
    metrics_enabled: bool = True
    metrics_token: str = "local-metrics-token-change-me"
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

settings = Settings()
