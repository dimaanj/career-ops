import hmac
from collections.abc import Callable
from typing import Protocol

from sqlalchemy import delete, inspect, text
from sqlalchemy.orm import Session

from .config import Settings
from .models import (
    Action,
    Alert,
    Approval,
    Artifact,
    Channel,
    Contact,
    Event,
    Run,
    Setting,
    Source,
    Vacancy,
)
from .seed import seed_demo

# ADR: docs/adr/0007-003-backend-core-test-reset-endpoint.md
_RESET_DELETE_ORDER = (
    Action,
    Approval,
    Artifact,
    Contact,
    Event,
    Vacancy,
    Run,
    Source,
    Channel,
    Setting,
    Alert,
)


# ADR: docs/adr/0007-003-backend-core-test-reset-endpoint.md
class ResettableRateLimiter(Protocol):
    def reset(self) -> None: ...


# ADR: docs/adr/0007-003-backend-core-test-reset-endpoint.md
def reset_endpoint_enabled(settings: Settings) -> bool:
    return settings.e2e_test_mode and settings.app_env.strip().lower() != "production"


# ADR: docs/adr/0007-003-backend-core-test-reset-endpoint.md
def is_valid_reset_token(provided: str | None, configured: str) -> bool:
    if not configured or not provided:
        return False
    return hmac.compare_digest(
        provided.encode("utf-8"),
        configured.encode("utf-8"),
    )


# ADR: docs/adr/0007-003-backend-core-test-reset-endpoint.md
def _reset_sqlite_sequence(db: Session) -> None:
    bind = db.get_bind()
    if bind.dialect.name != "sqlite":
        return
    if inspect(bind).has_table("sqlite_sequence"):
        db.execute(text("DELETE FROM sqlite_sequence"))


# ADR: docs/adr/0007-003-backend-core-test-reset-endpoint.md
def reset_database_state(
    session_factory: Callable[[], Session],
    rate_limiter: ResettableRateLimiter,
) -> None:
    with session_factory() as db:
        for model in _RESET_DELETE_ORDER:
            db.execute(delete(model))
        _reset_sqlite_sequence(db)
        seed_demo(db)  # commits the deletes and reseeded data in one transaction
    rate_limiter.reset()
