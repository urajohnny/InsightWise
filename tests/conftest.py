import pytest
from fastapi.testclient import TestClient
from sqlalchemy import StaticPool, create_engine
from sqlalchemy.orm import sessionmaker

from app.core.database import Base, get_db
from app.main import app

# In-memory SQLite for tests
TEST_ENGINE = create_engine(
    "sqlite://",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestSession = sessionmaker(autocommit=False, autoflush=False, bind=TEST_ENGINE)


def _override_get_db():
    db = TestSession()
    try:
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = _override_get_db

AUTH_HEADER = {"Authorization": "Bearer test-token"}


@pytest.fixture(autouse=True)
def reset_tables():
    """Re-create tables before every test so tests are fully isolated."""
    Base.metadata.create_all(bind=TEST_ENGINE)
    yield
    Base.metadata.drop_all(bind=TEST_ENGINE)


@pytest.fixture()
def client():
    return TestClient(app)


@pytest.fixture()
def sample_item_payload():
    """Minimal valid item payload (camelCase keys)."""
    return {
        "name": "Alice",
        "postcode": "90210",
        "title": "Sample item",
        "users": ["Alice", "Bob"],
        "startDate": "2026-12-31",
    }
