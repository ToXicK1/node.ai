from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api.routes import router
from app.core.config import get_settings
from app.core.logging import configure_logging
from app.database.session import init_database
from app.services.metrics_service import MetricsService
from app.services.scheduler import MetricsScheduler


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    configure_logging(settings.log_level)
    init_database()

    scheduler = MetricsScheduler(
        metrics_service=MetricsService(),
        interval_seconds=settings.collector_interval_seconds,
    )
    if settings.collector_enabled:
        scheduler.start()
    app.state.metrics_scheduler = scheduler

    try:
        yield
    finally:
        scheduler.stop()


def create_app() -> FastAPI:
    app = FastAPI(
        title="Infrastructure Telemetry Agent",
        version="0.1.0",
        description="Enterprise-grade infrastructure telemetry agent MVP.",
        lifespan=lifespan,
    )
    app.include_router(router)
    return app


app = create_app()
