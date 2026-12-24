from functools import lru_cache
from urllib.parse import urlparse

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    bot_token: str = ""
    allowed_telegram_ids: str = ""
    dev_mode: bool = False
    dev_user_id: int = 1
    init_data_ttl_seconds: int = 3600
    database_url: str = "sqlite:///./data/app.db"
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173,http://127.0.0.1:8000"
    seed_demo: bool = True
    execution_mode: str = "simulated"

    # Application environment, SSE stream contract and test-only reset
    # ADR: docs/adr/0006-003-backend-core-sse-last-event-id-heartbeat.md
    # ADR: docs/adr/0007-003-backend-core-test-reset-endpoint.md
    app_env: str = "development"
    sse_poll_seconds: float = Field(default=1.0, gt=0)
    sse_heartbeat_seconds: float = Field(default=15.0, gt=0)
    e2e_test_mode: bool = False
    e2e_reset_token: str = ""

    # Structured logging
    # ADR: docs/adr/0003-002-core-structured-logging.md
    log_format: str = "json"
    log_level: str = "INFO"

    # Rate limiting (requests per minute unless noted)
    # ADR: docs/adr/0002-002-core-in-memory-rate-limit.md
    rate_limit_default: int = 120
    rate_limit_decisions: int = 30
    rate_limit_artifact_edit: int = 60
    rate_limit_settings: int = 10
    rate_limit_auth_fail: int = 20
    rate_limit_sse_connections: int = 5

    # Alert delivery (disabled by default)
    # ADR: docs/adr/0004-002-core-alert-dedupe-delivery.md
    telegram_bot_enabled: bool = False
    admin_chat_id: str = ""
    alert_webhook_url: str = ""

    # Public HTTPS Mini App URL and bot process settings
    # ADR: docs/adr/0014-004-strict-runtime-auth-guard.md
    # ADR: docs/adr/0016-004-telegram-bot-process-port.md
    app_base_url: str = ""
    bot_polling_timeout_seconds: int = 25
    telegram_notify_approvals: bool = False

    @property
    def allowed_ids(self) -> list[int]:
        result: list[int] = []
        for part in self.allowed_telegram_ids.split(","):
            part = part.strip()
            if not part:
                continue
            try:
                result.append(int(part))
            except ValueError:
                continue
        return result

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


# ADR: docs/adr/0014-004-strict-runtime-auth-guard.md
def validate_runtime_settings(settings: Settings) -> None:
    """Fail fast on unsafe or unknown runtime environments."""

    if settings.app_env not in {"development", "staging", "production"}:
        raise RuntimeError("APP_ENV must be one of development, staging, production")
    if settings.app_env == "production" and settings.dev_mode:
        raise RuntimeError("DEV_MODE must be false when APP_ENV=production")


# ADR: docs/adr/0014-004-strict-runtime-auth-guard.md
# ADR: docs/adr/0016-004-telegram-bot-process-port.md
def validate_bot_config(settings: Settings) -> None:
    """Fail fast when the enabled bot process has incomplete or unsafe config."""

    if not settings.telegram_bot_enabled:
        return
    if not settings.bot_token.strip():
        raise RuntimeError("BOT_TOKEN is required when TELEGRAM_BOT_ENABLED=true")
    if not settings.allowed_ids:
        raise RuntimeError(
            "ALLOWED_TELEGRAM_IDS must contain at least one id when TELEGRAM_BOT_ENABLED=true"
        )
    base_url = settings.app_base_url.strip()
    if not base_url.startswith("https://") or not urlparse(base_url).hostname:
        raise RuntimeError(
            "APP_BASE_URL must be an https URL with a host when TELEGRAM_BOT_ENABLED=true"
        )
    if not 1 <= settings.bot_polling_timeout_seconds <= 60:
        raise RuntimeError(
            "BOT_POLLING_TIMEOUT_SECONDS must be between 1 and 60 when TELEGRAM_BOT_ENABLED=true"
        )
    if settings.telegram_notify_approvals and not settings.admin_chat_id.strip():
        raise RuntimeError(
            "ADMIN_CHAT_ID is required when TELEGRAM_NOTIFY_APPROVALS=true"
        )


@lru_cache
def get_settings() -> Settings:
    return Settings()
