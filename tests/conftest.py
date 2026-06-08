import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.api.routes import get_metrics_service
from app.core.config import get_settings
from app.database.base import Base
from app.database.session import get_db
from app.main import create_app


@pytest.fixture()
def db_session():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    TestingSessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    Base.metadata.create_all(bind=engine)
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()
        Base.metadata.drop_all(bind=engine)


@pytest.fixture()
def client(db_session, monkeypatch):
    monkeypatch.setenv("TELEMETRY_COLLECTOR_ENABLED", "false")
    get_settings.cache_clear()

    app = create_app()

    def override_db():
        yield db_session

    app.dependency_overrides[get_db] = override_db

    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.clear()
    get_settings.cache_clear()


@pytest.fixture()
def sample_metrics_service():
    class Collector:
        def collect(self):
            return {
                "cpu_percent": 12.5,
                "memory_percent": 45.0,
                "disk_percent": 70.0,
                "network_bytes_sent": 100,
                "network_bytes_recv": 200,
                "gpu_percent": None,
                "gpu_memory_used_mb": None,
                "gpu_memory_total_mb": None,
                "gpu_temperature_celsius": None,
            }

    from app.services.metrics_service import MetricsService
    from app.services.node_service import NodeService

    return MetricsService(collector=Collector(), node_service=NodeService())
