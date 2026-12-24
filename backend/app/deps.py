from collections.abc import Generator
from typing import Annotated

from fastapi import Depends, Header, HTTPException, Request
from sqlalchemy.orm import Session

from .auth import InitDataError, TelegramUser, validate_init_data


def get_db(request: Request) -> Generator[Session, None, None]:
    session = request.app.state.session_factory()
    try:
        yield session
    finally:
        session.close()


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
            raise HTTPException(status_code=401, detail=str(exc)) from exc
    elif settings.dev_mode:
        user = TelegramUser(id=settings.dev_user_id, first_name="Dev User", username="dev")
    else:
        raise HTTPException(status_code=401, detail="Missing initData")

    allowed = settings.allowed_ids
    if allowed:
        if user.id not in allowed:
            raise HTTPException(status_code=403, detail="Telegram user is not allowed")
    elif not settings.dev_mode:
        raise HTTPException(status_code=403, detail="ALLOWED_TELEGRAM_IDS is not configured")
    return user


CurrentUser = Annotated[TelegramUser, Depends(get_current_user)]
DbSession = Annotated[Session, Depends(get_db)]
