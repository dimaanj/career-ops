import hashlib
import hmac
import json
import os
import socket
import threading
import time
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlencode

import httpx
import pytest
import uvicorn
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


@pytest.fixture
def live_server():
    """Run an app on a real uvicorn port so streaming and disconnects use TCP."""

    servers: list[uvicorn.Server] = []
    threads: list[threading.Thread] = []

    def start(app) -> str:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
            probe.bind(("127.0.0.1", 0))
            port = probe.getsockname()[1]
        config = uvicorn.Config(
            app,
            host="127.0.0.1",
            port=port,
            log_level="warning",
            log_config=None,
            access_log=False,
            lifespan="off",
            timeout_graceful_shutdown=1,
        )
        server = uvicorn.Server(config)
        thread = threading.Thread(target=server.run, daemon=True)
        thread.start()
        deadline = time.monotonic() + 5.0
        while not server.started:
            if not thread.is_alive():
                raise RuntimeError("uvicorn server exited before startup")
            if time.monotonic() >= deadline:
                raise RuntimeError("uvicorn server did not start in time")
            time.sleep(0.01)
        servers.append(server)
        threads.append(thread)
        return f"http://127.0.0.1:{port}"

    yield start

    for server in servers:
        server.should_exit = True
    for thread in threads:
        thread.join(timeout=5.0)


@dataclass
class SSEFrame:
    id: str | None = None
    event: str | None = None
    data: str = ""
    comments: tuple[str, ...] = ()

    def json_data(self) -> dict:
        return json.loads(self.data)

    @property
    def is_heartbeat(self) -> bool:
        return self.event is None and "heartbeat" in self.comments


def iter_sse_frames(response: httpx.Response):
    """Parse text/event-stream lines from a live HTTP response into frames."""

    frame_id: str | None = None
    event_name: str | None = None
    data_lines: list[str] = []
    comments: list[str] = []

    def flush() -> SSEFrame | None:
        if frame_id is None and event_name is None and not data_lines and not comments:
            return None
        return SSEFrame(
            id=frame_id,
            event=event_name,
            data="\n".join(data_lines),
            comments=tuple(comments),
        )

    try:
        for line in response.iter_lines():
            if line == "":
                frame = flush()
                if frame is not None:
                    yield frame
                frame_id = None
                event_name = None
                data_lines = []
                comments = []
                continue
            if line.startswith(":"):
                comments.append(line[1:].strip())
                continue
            name, separator, value = line.partition(":")
            if not separator:
                continue
            if value.startswith(" "):
                value = value[1:]
            if name == "id":
                frame_id = value
            elif name == "event":
                event_name = value
            elif name == "data":
                data_lines.append(value)
    except httpx.ReadTimeout:
        return


def read_connected_frame(frames) -> dict:
    try:
        frame = next(frames)
    except StopIteration as exc:
        raise AssertionError("SSE stream closed before stream.connected") from exc
    assert frame.event == "stream.connected", frame
    payload = frame.json_data()
    assert isinstance(payload.get("last_event_id"), int), payload
    return payload


def wait_for_sse_event(
    frames,
    event_type: str,
    *,
    timeout: float = 2.0,
) -> tuple[SSEFrame, list[SSEFrame]]:
    deadline = time.monotonic() + timeout
    seen: list[SSEFrame] = []
    for frame in frames:
        seen.append(frame)
        if frame.event == event_type:
            return frame, seen
        if time.monotonic() >= deadline:
            break
    raise AssertionError(
        f"SSE event {event_type!r} not received within {timeout}s; frames={seen!r}"
    )
