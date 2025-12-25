"""
IMDRS V2.0 Test Configuration

Pytest configuration and fixtures for testing the IMDRS application.
Provides:
- Test database setup
- API client fixtures
- Mock data generators
- Authentication helpers
"""

import asyncio
from typing import AsyncGenerator, Generator
from datetime import datetime, timedelta

import pytest
import pytest_asyncio
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker

# Test database URL (use SQLite for testing)
TEST_DATABASE_URL = "sqlite+aiosqlite:///./test.db"


@pytest.fixture(scope="session")
def event_loop() -> Generator:
    """Create an event loop for the test session."""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


@pytest_asyncio.fixture
async def async_client() -> AsyncGenerator[AsyncClient, None]:
    """Create an async HTTP client for API testing."""
    from server.api.main import app

    async with AsyncClient(app=app, base_url="http://test") as client:
        yield client


@pytest_asyncio.fixture
async def db_session() -> AsyncGenerator[AsyncSession, None]:
    """Create a database session for testing."""
    engine = create_async_engine(TEST_DATABASE_URL, echo=False)
    async_session_maker = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

    async with async_session_maker() as session:
        yield session


@pytest.fixture
def sample_user() -> dict:
    """Sample user data for testing."""
    return {
        "email": "test@example.com",
        "password": "TestPassword123!",
        "full_name": "Test User",
        "role": "analyst",
    }


@pytest.fixture
def sample_skill() -> dict:
    """Sample skill data for testing."""
    return {
        "name": "Machine Learning",
        "category": "machine_learning",
        "description": "Statistical learning algorithms and neural networks",
        "aliases": ["ML", "statistical learning"],
    }


@pytest.fixture
def sample_industry() -> dict:
    """Sample industry data for testing."""
    return {
        "name": "Financial Technology",
        "sector": "finance",
        "description": "Technology-driven financial services",
    }


@pytest.fixture
def sample_document() -> dict:
    """Sample document data for testing."""
    return {
        "title": "Machine Learning Engineer Position",
        "type": "job_posting",
        "content": "Looking for ML engineer with Python and TensorFlow experience",
        "source_url": "https://example.com/jobs/ml-engineer",
    }


@pytest.fixture
def auth_headers(sample_user: dict) -> dict:
    """Generate authentication headers for testing."""
    from server.api.middleware.auth import create_access_token

    token = create_access_token({"sub": sample_user["email"]})
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def sample_gap_score() -> dict:
    """Sample gap score data for testing."""
    return {
        "skill_id": 1,
        "industry_id": 1,
        "demand_level": 85.0,
        "supply_level": 60.0,
        "gap_score": 41.7,
        "components": {
            "job_posting_demand": 0.85,
            "academic_supply": 0.60,
            "industry_growth": 0.15,
            "skill_complexity": 0.70,
        },
    }


@pytest.fixture
def sample_forecast_data() -> list:
    """Sample forecast data for testing."""
    base_date = datetime.utcnow()
    return [
        {
            "date": (base_date - timedelta(days=i)).isoformat(),
            "value": 50 + i * 0.5 + (i % 7) * 2,
        }
        for i in range(90, 0, -1)
    ]


class MockRedis:
    """Mock Redis client for testing."""

    def __init__(self):
        self._data = {}

    async def get(self, key: str) -> str | None:
        return self._data.get(key)

    async def set(self, key: str, value: str, ex: int = None) -> None:
        self._data[key] = value

    async def delete(self, key: str) -> None:
        self._data.pop(key, None)

    async def exists(self, key: str) -> int:
        return 1 if key in self._data else 0


@pytest.fixture
def mock_redis() -> MockRedis:
    """Provide a mock Redis instance."""
    return MockRedis()
