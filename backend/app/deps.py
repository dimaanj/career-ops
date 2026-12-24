from collections.abc import Generator
from typing import Annotated, NoReturn

from fastapi import Depends, Header, HTTPException, Request
from sqlalchemy.orm import Session

from .auth import InitDataError, TelegramUser, validate_init_data
from .rate_limit import client_ip_from_request, enforce_auth_failure_limit


# ADR: docs/adr/0002-002-core-in-memory-rate-limit.md
# ADR: docs/adr/0004-002-core-alert-dedupe-delivery.md
def _authentication_failure(request: Request, status_code: int, detail: str) -> NoReturn:
    enforce_auth_failure_limit(request)
    alert_service = getattr(request.app.state, "alert_service", None)
    if alert_service is not None:
        try:
            alert_service.record_auth_failure(client_ip_from_request(request))
        except Exception:
            # Alerting must never break authentication responses.
            pass
    raise HTTPException(status_code=status_code, detail=detail)


def get_db(request: Request) -> Generator[Session, None, None]:
    session = request.app.state.session_factory()
    try:
        yield session
    finally:
        session.close()


# ADR: docs/adr/0003-002-core-structured-logging.md
def get_current_user(
    request: Request,
    x_telegram_init_data: str | None = Header(default=None, alias="X-Telegram-Init-Data"),
) -> TelegramUser:
    settings = request.app.state.settings
    if x_telegram_init_data:
        try:
            user = validate_init_data(
                x_telegram_init_data,
                settings.bot_token,
                settings.init_data_ttl_seconds,
            )
        except InitDataError as exc:
            _authentication_failure(request, 401, str(exc))
    elif settings.dev_mode:
        user = TelegramUser(id=settings.dev_user_id, first_name="Dev User", username="dev")
    else:
        _authentication_failure(request, 401, "Missing initData")

    allowed = settings.allowed_ids
    if allowed:
        if user.id not in allowed:
            _authentication_failure(request, 403, "Telegram user is not allowed")
    elif not settings.dev_mode:
        _authentication_failure(request, 403, "ALLOWED_TELEGRAM_IDS is not configured")
    request.state.user_id = user.id
    return user


CurrentUser = Annotated[TelegramUser, Depends(get_current_user)]
DbSession = Annotated[Session, Depends(get_db)]
