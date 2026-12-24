import hashlib
import hmac
import json
import os
import time
from pathlib import Path
from urllib.parse import urlencode

import pytest
from alembic import command
from alembic.config import Config as AlembicConfig
from fastapi.testclient import TestClient

from app.config import Settings
from app.main import create_app

BOT_TOKEN = "test-token"
ALLOWED_USER_ID = 42
BACKEND_DIR = Path(__file__).resolve().parents[1]


# ADR: docs/adr/0001-002-core-alembic-schema-migrations.md
def upgrade_database(database_url: str) -> None:
    """Apply all Alembic migrations to a temporary database."""

    previous = os.environ.get("DATABASE_URL")
    os.environ["DATABASE_URL"] = database_url
    try:
        config = AlembicConfig(str(BACKEND_DIR / "alembic.ini"))
        config.set_main_option("script_location", str(BACKEND_DIR / "alembic"))
        command.upgrade(config, "head")
    finally:
        if previous is None:
            os.environ.pop("DATABASE_URL", None)
        else:
            os.environ["DATABASE_URL"] = previous


def run_alembic(database_url: str, action: str, revision: str) -> None:
    """Run an Alembic command (upgrade/downgrade/stamp) against a database URL."""

    previous = os.environ.get("DATABASE_URL")
    os.environ["DATABASE_URL"] = database_url
    try:
        config = AlembicConfig(str(BACKEND_DIR / "alembic.ini"))
        config.set_main_option("script_location", str(BACKEND_DIR / "alembic"))
        getattr(command, action)(config, revision)
    finally:
        if previous is None:
            os.environ.pop("DATABASE_URL", None)
        else:
            os.environ["DATABASE_URL"] = previous


def make_test_app(pytest_tmp_path, *, migrate: bool = True, db_name: str = "test.db", **overrides):
    """Build an app on a temporary SQLite database, migrated unless disabled."""

    database_url = overrides.pop(
        "database_url", f"sqlite:///{pytest_tmp_path / db_name}"
    )
    if migrate:
        upgrade_database(database_url)

    settings_kwargs = {
        "bot_token": BOT_TOKEN,
        "allowed_telegram_ids": "",
        "dev_mode": True,
        "dev_user_id": 1,
        "seed_demo": True,
        "execution_mode": "simulated",
        "log_format": "json",
        "log_level": "INFO",
    }
    settings_kwargs.update(overrides)
    settings = Settings(database_url=database_url, **settings_kwargs)
    return create_app(settings)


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
    database_url = f"sqlite:///{tmp_path / 'dev.db'}"
    upgrade_database(database_url)
    settings = Settings(
        database_url=database_url,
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
    database_url = f"sqlite:///{tmp_path / 'strict.db'}"
    upgrade_database(database_url)
    settings = Settings(
        database_url=database_url,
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
