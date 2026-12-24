import logging

import pytest

from app.config import Settings


FAKE_TOKEN = "e2e-bot-token"


def _validate_bot_config(settings: Settings):
    from app.config import validate_bot_config

    return validate_bot_config(settings)


def _run_bot(settings: Settings, **kwargs):
    from app.bot import run_bot

    return run_bot(settings, **kwargs)


def _enabled_settings(**overrides) -> Settings:
    values = {
        "telegram_bot_enabled": True,
        "bot_token": FAKE_TOKEN,
        "allowed_telegram_ids": "42",
        "app_base_url": "https://app.example.test",
        "bot_polling_timeout_seconds": 25,
        "telegram_notify_approvals": False,
        "admin_chat_id": "",
        "dev_mode": False,
        "app_env": "development",
        "database_url": "sqlite://",
    }
    values.update(overrides)
    return Settings(**values)


def _factory_recorder():
    calls = []

    def factory(settings):
        calls.append(settings)
        raise AssertionError("api factory must not be called")

    return factory, calls


def _events(caplog) -> list[str | None]:
    return [getattr(record, "event", None) for record in caplog.records]


def test_validate_bot_config_noop_when_disabled():
    settings = _enabled_settings(
        telegram_bot_enabled=False,
        bot_token="",
        allowed_telegram_ids="",
        app_base_url="http://not-https.example.test",
        bot_polling_timeout_seconds=999,
        telegram_notify_approvals=True,
        admin_chat_id="",
    )

    assert _validate_bot_config(settings) is None


def test_validate_bot_config_rejects_missing_token():
    with pytest.raises(RuntimeError):
        _validate_bot_config(_enabled_settings(bot_token=""))


@pytest.mark.parametrize("allowlist", ["", " , "])
def test_validate_bot_config_rejects_empty_allowlist(allowlist):
    with pytest.raises(RuntimeError):
        _validate_bot_config(_enabled_settings(allowed_telegram_ids=allowlist))


@pytest.mark.parametrize(
    "app_base_url",
    ["http://app.example.test", "", "app.example.test", "https://"],
)
def test_validate_bot_config_rejects_non_https_app_base_url(app_base_url):
    with pytest.raises(RuntimeError):
        _validate_bot_config(_enabled_settings(app_base_url=app_base_url))

    assert (
        _validate_bot_config(
            _enabled_settings(app_base_url="https://app.example.test")
        )
        is None
    )


@pytest.mark.parametrize("timeout", [0, -1, 61, 3600])
def test_validate_bot_config_rejects_polling_timeout_out_of_range(timeout):
    with pytest.raises(RuntimeError):
        _validate_bot_config(
            _enabled_settings(bot_polling_timeout_seconds=timeout)
        )

    for valid_timeout in (1, 60):
        assert (
            _validate_bot_config(
                _enabled_settings(bot_polling_timeout_seconds=valid_timeout)
            )
            is None
        )


def test_validate_bot_config_rejects_notifications_without_admin_chat_id():
    with pytest.raises(RuntimeError):
        _validate_bot_config(
            _enabled_settings(
                telegram_notify_approvals=True,
                admin_chat_id="",
            )
        )

    assert (
        _validate_bot_config(
            _enabled_settings(
                telegram_notify_approvals=True,
                admin_chat_id="123456",
            )
        )
        is None
    )


def test_run_bot_disabled_exits_without_polling(tmp_path, caplog):
    db_path = tmp_path / "bot-disabled.db"
    settings = _enabled_settings(
        telegram_bot_enabled=False,
        database_url=f"sqlite:///{db_path}",
    )
    factory, factory_calls = _factory_recorder()

    with caplog.at_level(logging.INFO):
        code = _run_bot(settings, api_factory=factory)

    assert code == 0
    assert factory_calls == []
    assert not db_path.exists()
    assert "bot.disabled" in _events(caplog)


def test_run_bot_config_error_logs_without_token(tmp_path, caplog):
    db_path = tmp_path / "bot-invalid-config.db"
    settings = _enabled_settings(
        database_url=f"sqlite:///{db_path}",
        bot_token=FAKE_TOKEN,
        allowed_telegram_ids="42",
        app_base_url="http://insecure.example.test",
    )
    factory, factory_calls = _factory_recorder()

    with caplog.at_level(logging.INFO):
        code = _run_bot(settings, api_factory=factory)

    assert code == 1
    assert factory_calls == []
    assert not db_path.exists()
    assert "bot.config_invalid" in _events(caplog)
    assert FAKE_TOKEN not in caplog.text
    assert FAKE_TOKEN not in "\n".join(
        str(record.__dict__) for record in caplog.records
    )
