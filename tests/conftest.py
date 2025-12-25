"""
IMDRS V2.0 测试配置

为 IMDRS 应用程序测试提供 Pytest 配置和 fixtures。
提供的功能包括:
- 测试数据库设置
- API 客户端 fixtures
- Mock 数据生成器
- 认证辅助工具
"""

import asyncio
from typing import AsyncGenerator, Generator
from datetime import datetime, timedelta

import pytest
import pytest_asyncio
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker

# 测试数据库 URL（使用 SQLite 进行测试）
TEST_DATABASE_URL = "sqlite+aiosqlite:///./test.db"


@pytest.fixture(scope="session")
def event_loop() -> Generator:
    """为测试会话创建事件循环。"""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


@pytest_asyncio.fixture
async def async_client() -> AsyncGenerator[AsyncClient, None]:
    """为 API 测试创建异步 HTTP 客户端。"""
    from server.api.main import app

    async with AsyncClient(app=app, base_url="http://test") as client:
        yield client


@pytest_asyncio.fixture
async def db_session() -> AsyncGenerator[AsyncSession, None]:
    """为测试创建数据库会话。"""
    engine = create_async_engine(TEST_DATABASE_URL, echo=False)
    async_session_maker = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

    async with async_session_maker() as session:
        yield session


@pytest.fixture
def sample_user() -> dict:
    """用于测试的示例用户数据。"""
    return {
        "email": "test@example.com",
        "password": "TestPassword123!",
        "full_name": "Test User",
        "role": "analyst",
    }


@pytest.fixture
def sample_skill() -> dict:
    """用于测试的示例技能数据。"""
    return {
        "name": "Machine Learning",
        "category": "machine_learning",
        "description": "Statistical learning algorithms and neural networks",
        "aliases": ["ML", "statistical learning"],
    }


@pytest.fixture
def sample_industry() -> dict:
    """用于测试的示例行业数据。"""
    return {
        "name": "Financial Technology",
        "sector": "finance",
        "description": "Technology-driven financial services",
    }


@pytest.fixture
def sample_document() -> dict:
    """用于测试的示例文档数据。"""
    return {
        "title": "Machine Learning Engineer Position",
        "type": "job_posting",
        "content": "Looking for ML engineer with Python and TensorFlow experience",
        "source_url": "https://example.com/jobs/ml-engineer",
    }


@pytest.fixture
def auth_headers(sample_user: dict) -> dict:
    """为测试生成认证请求头。"""
    from server.api.middleware.auth import create_access_token

    token = create_access_token({"sub": sample_user["email"]})
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def sample_gap_score() -> dict:
    """用于测试的示例差距分数数据。"""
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
    """用于测试的示例预测数据。"""
    base_date = datetime.utcnow()
    return [
        {
            "date": (base_date - timedelta(days=i)).isoformat(),
            "value": 50 + i * 0.5 + (i % 7) * 2,
        }
        for i in range(90, 0, -1)
    ]


class MockRedis:
    """用于测试的 Mock Redis 客户端。"""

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
    """提供一个 Mock Redis 实例。"""
    return MockRedis()
