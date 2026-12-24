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
from starlette.routing import Match, Mount, get_route_path
from starlette.types import Scope

from .alerts import AlertNotifier, AlertService
from .config import Settings, get_settings, validate_runtime_settings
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
    test_support,
    vacancies,
)
from .seed import seed_demo
from .security_headers import SecurityHeadersMiddleware
from .test_reset import reset_endpoint_enabled

BACKEND_DIR = Path(__file__).resolve().parents[1]
ALEMBIC_INI = BACKEND_DIR / "alembic.ini"
ALEMBIC_SCRIPT_DIR = BACKEND_DIR / "alembic"

# ADR: docs/adr/0007-003-backend-core-test-reset-endpoint.md
FRONTEND_DIST_DIR = Path(__file__).resolve().parents[2] / "frontend" / "dist"

# ADR: docs/adr/0007-003-backend-core-test-reset-endpoint.md
API_PREFIX = "/api/v1"

logger = logging.getLogger("app.main")


# ADR: docs/adr/0007-003-backend-core-test-reset-endpoint.md
class _FrontendStaticMount(Mount):
    """Static frontend mount that never shadows the API namespace."""

    def matches(self, scope: Scope) -> tuple[Match, Scope]:
        if scope["type"] in ("http", "websocket"):
            path = get_route_path(scope)
            if path == API_PREFIX or path.startswith(f"{API_PREFIX}/"):
                return Match.NONE, {}
        return super().matches(scope)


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
# ADR: docs/adr/0007-003-backend-core-test-reset-endpoint.md
# ADR: docs/adr/0014-004-strict-runtime-auth-guard.md
# ADR: docs/adr/0015-004-security-headers.md
def create_app(settings: Settings | None = None) -> FastAPI:
    app_settings = settings or get_settings()
    validate_runtime_settings(app_settings)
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
    # ADR: docs/adr/0015-004-security-headers.md
    app.add_middleware(SecurityHeadersMiddleware)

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

    prefix = API_PREFIX
    app.include_router(summary.router, prefix=prefix)
    app.include_router(vacancies.router, prefix=prefix)
    app.include_router(approvals.router, prefix=prefix)
    app.include_router(agent.router, prefix=prefix)
    app.include_router(events.router, prefix=prefix)
    app.include_router(settings_router.router, prefix=prefix)
    app.include_router(alerts_router.router, prefix=prefix)
    if reset_endpoint_enabled(app_settings):
        app.include_router(test_support.router, prefix=prefix)

    if FRONTEND_DIST_DIR.exists():
        app.router.routes.append(
            _FrontendStaticMount(
                "/",
                app=StaticFiles(directory=str(FRONTEND_DIST_DIR), html=True),
                name="frontend",
            )
        )

    return app


app = create_app()
