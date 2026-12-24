from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from .config import Settings, get_settings
from .database import Base, make_engine, make_session_factory
from .routers import agent, approvals, events, settings as settings_router, summary, vacancies
from .seed import seed_demo


def create_app(settings: Settings | None = None) -> FastAPI:
    app_settings = settings or get_settings()
    engine = make_engine(app_settings.database_url)
    Base.metadata.create_all(engine)
    session_factory = make_session_factory(engine)

    if app_settings.seed_demo:
        with session_factory() as db:
            seed_demo(db)

    app = FastAPI(
        title="Job Search Mini App API",
        version="0.1.0",
        description="Backend for the Telegram Mini App job search approval dashboard",
    )
    app.state.settings = app_settings
    app.state.engine = engine
    app.state.session_factory = session_factory

    app.add_middleware(
        CORSMiddleware,
        allow_origins=app_settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.get("/healthz", tags=["health"])
    def healthz() -> dict:
        return {"status": "ok"}

    prefix = "/api/v1"
    app.include_router(summary.router, prefix=prefix)
    app.include_router(vacancies.router, prefix=prefix)
    app.include_router(approvals.router, prefix=prefix)
    app.include_router(agent.router, prefix=prefix)
    app.include_router(events.router, prefix=prefix)
    app.include_router(settings_router.router, prefix=prefix)

    dist_dir = Path(__file__).resolve().parents[2] / "frontend" / "dist"
    if dist_dir.exists():
        app.mount("/", StaticFiles(directory=str(dist_dir), html=True), name="frontend")

    return app


app = create_app()
