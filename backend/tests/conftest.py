import hashlib
import hmac
import json
import time
from urllib.parse import urlencode

import pytest
from fastapi.testclient import TestClient

from app.config import Settings
from app.main import create_app

BOT_TOKEN = "test-token"
ALLOWED_USER_ID = 42


def make_init_data(
    bot_token: str = BOT_TOKEN,
    user_id: int = ALLOWED_USER_ID,
    auth_date: int | None = None,
    first_name: str = "Test",
    username: str = "tester",
) -> str:
    params = {
        "auth_date": str(int(time.time() if auth_date is None else auth_date)),
        "query_id": "AAHdF6IQAAAAAN0XohDhrOrc",
        "user": json.dumps(
            {"id": user_id, "first_name": first_name, "username": username},
            separators=(",", ":"),
        ),
    }
    data_check_string = "\n".join(f"{key}={value}" for key, value in sorted(params.items()))
    secret_key = hmac.new(b"WebAppData", bot_token.encode("utf-8"), hashlib.sha256).digest()
    params["hash"] = hmac.new(secret_key, data_check_string.encode("utf-8"), hashlib.sha256).hexdigest()
    return urlencode(params)


@pytest.fixture
def dev_app(tmp_path):
    settings = Settings(
        database_url=f"sqlite:///{tmp_path / 'dev.db'}",
        bot_token=BOT_TOKEN,
        allowed_telegram_ids="",
        dev_mode=True,
        dev_user_id=1,
        seed_demo=True,
        execution_mode="simulated",
    )
    return create_app(settings)


@pytest.fixture
def client(dev_app):
    with TestClient(dev_app) as test_client:
        yield test_client


@pytest.fixture
def strict_app(tmp_path):
    settings = Settings(
        database_url=f"sqlite:///{tmp_path / 'strict.db'}",
        bot_token=BOT_TOKEN,
        allowed_telegram_ids=str(ALLOWED_USER_ID),
        dev_mode=False,
        seed_demo=True,
        execution_mode="simulated",
    )
    return create_app(settings)


@pytest.fixture
def strict_client(strict_app):
    with TestClient(strict_app) as test_client:
        yield test_client


@pytest.fixture
def auth_headers():
    return {"X-Telegram-Init-Data": make_init_data()}
