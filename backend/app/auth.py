import hashlib
import hmac
import json
import time
from dataclasses import dataclass
from urllib.parse import parse_qsl


@dataclass(frozen=True)
class TelegramUser:
    id: int
    first_name: str = ""
    username: str | None = None


class InitDataError(ValueError):
    pass


# ADR: docs/adr/0014-004-strict-runtime-auth-guard.md
FUTURE_TOLERANCE_SECONDS = 60


# ADR: docs/adr/0014-004-strict-runtime-auth-guard.md
def validate_init_data(
    init_data: str,
    bot_token: str,
    ttl_seconds: int = 3600,
    now: float | None = None,
) -> TelegramUser:
    if not init_data:
        raise InitDataError("initData is missing")
    if not bot_token:
        raise InitDataError("BOT_TOKEN is not configured")

    parsed = dict(parse_qsl(init_data, keep_blank_values=True))
    received_hash = parsed.pop("hash", None)
    if not received_hash:
        raise InitDataError("initData hash is missing")

    data_check_string = "\n".join(f"{key}={value}" for key, value in sorted(parsed.items()))
    secret_key = hmac.new(b"WebAppData", bot_token.encode("utf-8"), hashlib.sha256).digest()
    calculated = hmac.new(secret_key, data_check_string.encode("utf-8"), hashlib.sha256).hexdigest()
    if not hmac.compare_digest(calculated, received_hash):
        raise InitDataError("initData signature is invalid")

    current = time.time() if now is None else now
    try:
        auth_date = int(parsed.get("auth_date", "0"))
    except ValueError as exc:
        raise InitDataError("auth_date is invalid") from exc
    if (
        auth_date <= 0
        or current - auth_date > ttl_seconds
        or auth_date - current > FUTURE_TOLERANCE_SECONDS
    ):
        raise InitDataError("initData is expired")

    raw_user = parsed.get("user")
    if not raw_user:
        raise InitDataError("user payload is missing")
    try:
        user_payload = json.loads(raw_user)
    except json.JSONDecodeError as exc:
        raise InitDataError("user payload is invalid") from exc
    if not isinstance(user_payload, dict):
        raise InitDataError("user payload is invalid")
    user_id = user_payload.get("id")
    if isinstance(user_id, bool) or not isinstance(user_id, int) or user_id <= 0:
        raise InitDataError("user id is invalid")
    return TelegramUser(
        id=user_id,
        first_name=str(user_payload.get("first_name", "")),
        username=user_payload.get("username"),
    )
