import logging

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.config import Settings
from app.main import create_app
from conftest import ALLOWED_USER_ID, BOT_TOKEN, make_test_app


def test_create_app_refuses_production_with_dev_mode(tmp_path):
    db_path = tmp_path / "production-dev-mode.db"
    settings = Settings(
        database_url=f"sqlite:///{db_path}",
        bot_token=BOT_TOKEN,
        allowed_telegram_ids=str(ALLOWED_USER_ID),
        dev_mode=True,
        app_env="production",
        seed_demo=False,
    )

    with pytest.raises(RuntimeError):
        create_app(settings)

    assert not db_path.exists()


@pytest.mark.parametrize("unknown_env", ["prod", "qa"])
def test_create_app_refuses_unknown_app_env(tmp_path, unknown_env):
    db_path = tmp_path / f"unknown-env-{unknown_env}.db"
    settings = Settings(
        database_url=f"sqlite:///{db_path}",
        bot_token=BOT_TOKEN,
        allowed_telegram_ids=str(ALLOWED_USER_ID),
        dev_mode=False,
        app_env=unknown_env,
        seed_demo=False,
    )

    with pytest.raises(RuntimeError):
        create_app(settings)

    assert not db_path.exists()


def test_create_app_allows_production_strict_mode(tmp_path):
    app = make_test_app(
        tmp_path,
        db_name="production-strict.db",
        migrate=False,
        seed_demo=False,
        app_env="production",
        dev_mode=False,
    )

    assert isinstance(app, FastAPI)
    with TestClient(app) as client:
        assert client.get("/healthz").status_code == 200


def test_create_app_does_not_start_bot_process(tmp_path, caplog):
    with caplog.at_level(logging.INFO):
        app = make_test_app(
            tmp_path,
            db_name="api-no-bot.db",
            migrate=False,
            seed_demo=False,
            telegram_bot_enabled=True,
            bot_token="",
            allowed_telegram_ids="",
            app_base_url="http://not-https.example.test",
            dev_mode=True,
            app_env="development",
        )

    assert isinstance(app, FastAPI)
    bot_events = [
        getattr(record, "event", None)
        for record in caplog.records
        if str(getattr(record, "event", "")).startswith("bot.")
    ]
    assert bot_events == []
    with TestClient(app) as client:
        assert client.get("/healthz").status_code == 200
