import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker
from sqlalchemy.exc import ProgrammingError

from control_plane.core.config import get_settings
from control_plane.database.base import Base
from control_plane.database.session import get_db
from control_plane.main import create_app


def setup_test_db():
    # Connect to default postgres DB to create the test DB if it doesn't exist
    admin_url = "postgresql+psycopg://control_plane:control_plane@localhost:5432/postgres"
    admin_engine = create_engine(admin_url, isolation_level="AUTOCOMMIT")
    try:
        with admin_engine.connect() as conn:
            conn.execute(text("CREATE DATABASE control_plane_test"))
    except ProgrammingError:
        # Database already exists
        pass
    finally:
        admin_engine.dispose()


@pytest.fixture()
def control_plane_db():
    setup_test_db()
    
    test_db_url = "postgresql+psycopg://control_plane:control_plane@localhost:5432/control_plane_test"
    engine = create_engine(test_db_url)
    
    # Import models to ensure they register on Base.metadata
    from control_plane.models import agent, heartbeat, metric, node  # noqa: F401
    
    Base.metadata.create_all(bind=engine)
    TestingSessionLocal = sessionmaker(bind=engine, autocommit=False, autoflush=False)
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()
        Base.metadata.drop_all(bind=engine)
        engine.dispose()


@pytest.fixture()
def control_plane_client(control_plane_db, monkeypatch):
    test_db_url = "postgresql+psycopg://control_plane:control_plane@localhost:5432/control_plane_test"
    monkeypatch.setenv("CONTROL_PLANE_DATABASE_URL", test_db_url)
    get_settings.cache_clear()

    app = create_app()

    def override_db():
        yield control_plane_db

    app.dependency_overrides[get_db] = override_db
    with TestClient(app) as client:
        yield client
    app.dependency_overrides.clear()
    get_settings.cache_clear()

