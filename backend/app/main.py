import logging
from pathlib import Path

from alembic.config import Config as AlembicConfig
from alembic.runtime.migration import MigrationContext
from alembic.script import ScriptDirectory
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import inspect, text
from sqlalchemy.exc import SQLAlchemyError

from .alerts import AlertNotifier, AlertService
from .config import Settings, get_settings
from .database import make_engine, make_session_factory
from .observability import AccessLogMiddleware, RequestIdMiddleware, configure_logging
from .rate_limit import RateLimitMiddleware, RateLimiter
from .routers import (
    agent,
    alerts as alerts_router,
    approvals,
    events,
    settings as settings_router,
    summary,
    vacancies,
)
from .seed import seed_demo

BACKEND_DIR = Path(__file__).resolve().parents[1]
ALEMBIC_INI = BACKEND_DIR / "alembic.ini"
ALEMBIC_SCRIPT_DIR = BACKEND_DIR / "alembic"

logger = logging.getLogger("app.main")


def _safe_seed(session_factory, engine) -> None:
    try:
        if not inspect(engine).has_table("vacancies"):
            logger.warning(
                "Seed skipped: database tables are not migrated",
                extra={"event": "seed.skipped", "reason": "schema_missing"},
            )
            return
        with session_factory() as db:
            seed_demo(db)
    except SQLAlchemyError as exc:
        logger.warning(
            "Seed skipped: database unavailable or unmigrated",
            extra={"event": "seed.skipped", "error_type": type(exc).__name__},
        )


# ADR: docs/adr/0004-002-core-alert-dedupe-delivery.md
def _safe_evaluate_rules(alert_service: AlertService, engine) -> None:
    try:
        inspector = inspect(engine)
        if not inspector.has_table("alerts") or not inspector.has_table("channels"):
            return
        alert_service.evaluate_rules()
    except Exception as exc:
        logger.warning(
            "Alert rule evaluation skipped",
            extra={"event": "alerts.evaluation_skipped", "error_type": type(exc).__name__},
        )


def _alembic_heads() -> set[str]:
    config = AlembicConfig(str(ALEMBIC_INI))
    config.set_main_option("script_location", str(ALEMBIC_SCRIPT_DIR))
    script = ScriptDirectory.from_config(config)
    return set(script.get_heads())


# ADR: docs/adr/0001-002-core-alembic-schema-migrations.md
def _database_ready(engine) -> tuple[bool, str]:
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
            current_heads = set(MigrationContext.configure(connection).get_current_heads())
            expected_heads = _alembic_heads()
        if not expected_heads or current_heads != expected_heads:
            return False, "Migrations are not up to date"
        return True, "ready"
    except Exception:
        return False, "Database is unavailable"


# ADR: docs/adr/0001-002-core-alembic-schema-migrations.md
# ADR: docs/adr/0002-002-core-in-memory-rate-limit.md
# ADR: docs/adr/0003-002-core-structured-logging.md
# ADR: docs/adr/0004-002-core-alert-dedupe-delivery.md
def create_app(settings: Settings | None = None) -> FastAPI:
    app_settings = settings or get_settings()
    configure_logging(app_settings)
    engine = make_engine(app_settings.database_url)
    session_factory = make_session_factory(engine)

    if app_settings.seed_demo:
        _safe_seed(session_factory, engine)

    notifier = AlertNotifier(app_settings)
    alert_service = AlertService(session_factory, notifier=notifier)
    _safe_evaluate_rules(alert_service, engine)
    rate_limiter = RateLimiter()

    app = FastAPI(
        title="Job Search Mini App API",
        version="0.1.0",
        description="Backend for the Telegram Mini App job search approval dashboard",
    )
    app.state.settings = app_settings
    app.state.engine = engine
    app.state.session_factory = session_factory
    app.state.rate_limiter = rate_limiter
    app.state.alert_notifier = notifier
    app.state.alert_service = alert_service

    app.add_middleware(
        RateLimitMiddleware,
        limiter=rate_limiter,
        settings=app_settings,
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=app_settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.add_middleware(AccessLogMiddleware)
    app.add_middleware(RequestIdMiddleware)

    @app.get("/healthz", tags=["health"])
    def healthz() -> dict:
        return {"status": "ok"}

    # ADR: docs/adr/0001-002-core-alembic-schema-migrations.md
    @app.get("/readyz", tags=["health"])
    def readyz() -> JSONResponse:
        ready, detail = _database_ready(engine)
        if ready:
            return JSONResponse(status_code=200, content={"status": "ready"})
        return JSONResponse(status_code=503, content={"status": "not_ready", "detail": detail})

    prefix = "/api/v1"
    app.include_router(summary.router, prefix=prefix)
    app.include_router(vacancies.router, prefix=prefix)
    app.include_router(approvals.router, prefix=prefix)
    app.include_router(agent.router, prefix=prefix)
    app.include_router(events.router, prefix=prefix)
    app.include_router(settings_router.router, prefix=prefix)
    app.include_router(alerts_router.router, prefix=prefix)

    dist_dir = Path(__file__).resolve().parents[2] / "frontend" / "dist"
    if dist_dir.exists():
        app.mount("/", StaticFiles(directory=str(dist_dir), html=True), name="frontend")

    return app


app = create_app()
