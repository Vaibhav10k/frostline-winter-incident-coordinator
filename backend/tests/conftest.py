"""Pytest configuration and fixtures for Frostline backend tests."""

import asyncio
import os
import tempfile
from typing import AsyncGenerator, Generator
from uuid import uuid4

# Force all app/db paths to a temp directory BEFORE any app import, so tests never touch
# backend/frostline_local.db. See backend/app/persistence/sqlite.py fallback chain:
#   db_path or settings.db_path or "frostline_local.db"
os.environ["ENVIRONMENT"] = "local"
os.environ["AI_PROVIDER"] = "local-mock"
os.environ["DYNAMODB_ENDPOINT"] = ""  # Force SQLite
os.environ["DEBUG"] = "true"
os.environ["FROSTLINE_DB_PATH"] = os.path.join(tempfile.mkdtemp(prefix="frostline_tests_"), "frostline_local.db")

import pytest
import pytest_asyncio
from httpx import AsyncClient
from asgi_lifespan import LifespanManager

# Set test environment before importing app
os.environ["ENVIRONMENT"] = "local"
os.environ["AI_PROVIDER"] = "local-mock"
os.environ["DYNAMODB_ENDPOINT"] = ""  # Force SQLite
os.environ["DEBUG"] = "true"

from app.main import create_app
from app.models.incident import Incident, IncidentCategory, IncidentPriority, IncidentStatus
from app.models.status import StatusHistory
from app.persistence.sqlite import SQLiteIncidentRepository, SQLiteStatusHistoryRepository
from app.providers.local_mock import LocalMockProvider
from app.services.incident_service import IncidentService
from app.services.duplicate_service import DuplicateDetectionService
from app.services.priority_service import PriorityService


@pytest.fixture(scope="session")
def event_loop() -> Generator[asyncio.AbstractEventLoop, None, None]:
    """Create event loop for async tests."""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


@pytest.fixture
def temp_db() -> Generator[str, None, None]:
    """Create temporary database file."""
    with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as f:
        db_path = f.name
    yield db_path
    # Cleanup
    import os
    try:
        os.unlink(db_path)
    except OSError:
        pass


@pytest.fixture
def incident_repo(temp_db: str) -> SQLiteIncidentRepository:
    """Create SQLite incident repository for testing."""
    return SQLiteIncidentRepository(db_path=temp_db)


@pytest.fixture
def history_repo(temp_db: str) -> SQLiteStatusHistoryRepository:
    """Create SQLite status history repository for testing."""
    return SQLiteStatusHistoryRepository(db_path=temp_db)


@pytest.fixture
def ai_provider() -> LocalMockProvider:
    """Create local mock AI provider for testing."""
    return LocalMockProvider()


@pytest.fixture
def duplicate_service(ai_provider: LocalMockProvider) -> DuplicateDetectionService:
    """Create duplicate detection service for testing."""
    return DuplicateDetectionService(ai_provider=ai_provider, threshold=0.85)


@pytest.fixture
def priority_service() -> PriorityService:
    """Create priority service for testing."""
    return PriorityService()


@pytest.fixture
def incident_service(
    incident_repo: SQLiteIncidentRepository,
    history_repo: SQLiteStatusHistoryRepository,
    ai_provider: LocalMockProvider,
    duplicate_service: DuplicateDetectionService,
    priority_service: PriorityService,
) -> IncidentService:
    """Create incident service with all dependencies."""
    return IncidentService(
        incident_repo=incident_repo,
        history_repo=history_repo,
        ai_provider=ai_provider,
        duplicate_service=duplicate_service,
        priority_service=priority_service,
    )


@pytest.fixture
def sample_incident() -> Incident:
    """Create a sample incident for testing."""
    return Incident(
        id=uuid4(),
        title="Heating Failure in Library",
        description="Heating is not working in the library reading room.",
        location="Library, Reading room",
        category=IncidentCategory.HEATING,
        reporter_name="John Student",
        reporter_contact="john@campus.edu",
        ai_extracted=True,
        ai_confidence=0.9,
    )


@pytest.fixture
def sample_incident_water() -> Incident:
    """Create a sample water incident for testing."""
    return Incident(
        id=uuid4(),
        title="Water Leak in Science Building",
        description="Pipe burst in the chemistry lab causing flooding.",
        location="Science Building, Chemistry Lab",
        category=IncidentCategory.WATER,
        reporter_name="Jane Staff",
        reporter_contact="jane@campus.edu",
        ai_extracted=True,
        ai_confidence=0.85,
    )


@pytest_asyncio.fixture
async def async_client() -> AsyncGenerator[AsyncClient, None]:
    """Create async test client for API testing."""
    app = create_app()
    from httpx import ASGITransport
    async with LifespanManager(app):
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            yield client


# Test data constants
TEST_INCIDENT_DATA = {
    "description": "Heating is not working in the library reading room.",
    "location": {
        "building": "Library",
        "room": "Reading room"
    },
    "use_ai_extraction": True,
}

TEST_INCIDENT_DATA_WATER = {
    "description": "Pipe burst in the chemistry lab causing flooding.",
    "location": {
        "building": "Science Building",
        "room": "Chemistry Lab"
    },
    "use_ai_extraction": True,
}