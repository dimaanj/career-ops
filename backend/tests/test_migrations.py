from fastapi.testclient import TestClient
from sqlalchemy import create_engine, inspect, text

from conftest import make_test_app, run_alembic, upgrade_database

APP_TABLES = {
    "vacancies",
    "contacts",
    "artifacts",
    "approvals",
    "actions",
    "events",
    "runs",
    "sources",
    "channels",
    "settings",
    "alerts",
}


def _tables(database_url: str) -> set[str]:
    engine = create_engine(database_url)
    try:
        return set(inspect(engine).get_table_names())
    finally:
        engine.dispose()


def _alembic_version(database_url: str) -> str:
    engine = create_engine(database_url)
    try:
        with engine.connect() as connection:
            return str(
                connection.execute(
                    text("SELECT version_num FROM alembic_version")
                ).scalar_one()
            )
    finally:
        engine.dispose()


def test_upgrade_head_on_empty_database_creates_schema_and_app_serves_summary(tmp_path):
    database_url = f"sqlite:///{tmp_path / 'migrated.db'}"
    upgrade_database(database_url)

    assert APP_TABLES <= _tables(database_url)
    assert _alembic_version(database_url) == "0002_alerts"

    app = make_test_app(tmp_path, migrate=False, db_name="migrated.db")
    with TestClient(app) as client:
        response = client.get("/api/v1/summary")
        assert response.status_code == 200
        data = response.json()
        assert data["counts"]["draft_ready"] == 3
        assert data["counts"]["sent"] == 1
        assert data["approvals_pending"] == 3
        assert isinstance(data["alerts"], list) and data["alerts"]
        assert client.get("/readyz").status_code == 200


def test_upgrade_downgrade_upgrade_cycle_on_temp_database(tmp_path):
    database_url = f"sqlite:///{tmp_path / 'cycle.db'}"
    upgrade_database(database_url)
    assert APP_TABLES <= _tables(database_url)
    assert "alerts" in _tables(database_url)
    assert _alembic_version(database_url) == "0002_alerts"

    run_alembic(database_url, "downgrade", "-1")
    after_last_downgrade = _tables(database_url)
    assert "alerts" not in after_last_downgrade
    assert {"vacancies", "approvals", "settings"} <= after_last_downgrade
    assert _alembic_version(database_url) == "0001_initial"

    run_alembic(database_url, "upgrade", "head")
    assert APP_TABLES <= _tables(database_url)
    assert _alembic_version(database_url) == "0002_alerts"

    run_alembic(database_url, "downgrade", "base")
    assert APP_TABLES.isdisjoint(_tables(database_url))

    run_alembic(database_url, "upgrade", "head")
    assert APP_TABLES <= _tables(database_url)
    assert _alembic_version(database_url) == "0002_alerts"


def test_readyz_is_503_before_migrations_and_200_after(tmp_path):
    unmigrated_url = f"sqlite:///{tmp_path / 'unmigrated.db'}"
    unmigrated_app = make_test_app(
        tmp_path, migrate=False, database_url=unmigrated_url
    )
    with TestClient(unmigrated_app) as client:
        response = client.get("/readyz")
        assert response.status_code == 503
        assert response.json()["status"] == "not_ready"
        assert "migration" in response.json()["detail"].lower()
        assert client.get("/healthz").status_code == 200

    migrated_url = f"sqlite:///{tmp_path / 'ready.db'}"
    migrated_app = make_test_app(tmp_path, migrate=False, database_url=migrated_url)
    upgrade_database(migrated_url)
    with TestClient(migrated_app) as client:
        response = client.get("/readyz")
        assert response.status_code == 200
        assert response.json() == {"status": "ready"}


def test_readyz_is_503_when_migrations_are_behind_head_then_200_after_upgrade(tmp_path):
    database_url = f"sqlite:///{tmp_path / 'behind.db'}"
    upgrade_database(database_url)
    run_alembic(database_url, "downgrade", "-1")

    app = make_test_app(tmp_path, migrate=False, database_url=database_url)
    with TestClient(app) as client:
        response = client.get("/readyz")
        assert response.status_code == 503
        assert response.json()["detail"] == "Migrations are not up to date"

    run_alembic(database_url, "upgrade", "head")
    with TestClient(app) as client:
        response = client.get("/readyz")
        assert response.status_code == 200
        assert response.json() == {"status": "ready"}


def test_readyz_is_503_when_database_is_unavailable(tmp_path):
    broken_db = tmp_path / "not-a-database"
    broken_db.mkdir()
    database_url = f"sqlite:///{broken_db}"
    app = make_test_app(tmp_path, migrate=False, database_url=database_url)

    with TestClient(app) as client:
        response = client.get("/readyz")
        assert response.status_code == 503
        assert response.json() == {
            "status": "not_ready",
            "detail": "Database is unavailable",
        }
        assert client.get("/healthz").status_code == 200
