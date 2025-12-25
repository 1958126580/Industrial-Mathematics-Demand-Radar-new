"""
IMDRS V2.0 API 集成测试

API 端点的集成测试。
"""

import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
class TestHealthEndpoint:
    """测试健康检查端点。"""

    async def test_health_check(self, async_client: AsyncClient):
        """测试健康检查端点返回正常状态。"""
        response = await async_client.get("/api/v1/health")

        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"

    async def test_health_check_contains_version(self, async_client: AsyncClient):
        """测试健康检查包含版本信息。"""
        response = await async_client.get("/api/v1/health")

        data = response.json()
        assert "version" in data


@pytest.mark.asyncio
class TestAuthEndpoints:
    """测试认证端点。"""

    async def test_register_user(self, async_client: AsyncClient, sample_user: dict):
        """测试用户注册。"""
        response = await async_client.post(
            "/api/v1/auth/register",
            json=sample_user,
        )

        # 应该成功或在用户已存在时返回冲突状态
        assert response.status_code in [201, 409]

    async def test_login_user(self, async_client: AsyncClient, sample_user: dict):
        """测试用户登录。"""
        # 首先注册
        await async_client.post("/api/v1/auth/register", json=sample_user)

        # 然后登录
        response = await async_client.post(
            "/api/v1/auth/login",
            data={
                "username": sample_user["email"],
                "password": sample_user["password"],
            },
        )

        assert response.status_code == 200
        data = response.json()
        assert "access_token" in data

    async def test_login_invalid_credentials(self, async_client: AsyncClient):
        """测试使用无效凭据登录。"""
        response = await async_client.post(
            "/api/v1/auth/login",
            data={
                "username": "nonexistent@example.com",
                "password": "wrongpassword",
            },
        )

        assert response.status_code == 401


@pytest.mark.asyncio
class TestSkillsEndpoints:
    """测试技能 API 端点。"""

    async def test_get_skills(self, async_client: AsyncClient, auth_headers: dict):
        """测试获取技能列表。"""
        response = await async_client.get(
            "/api/v1/skills",
            headers=auth_headers,
        )

        assert response.status_code == 200
        data = response.json()
        assert "items" in data

    async def test_get_skills_with_pagination(
        self, async_client: AsyncClient, auth_headers: dict
    ):
        """测试技能分页功能。"""
        response = await async_client.get(
            "/api/v1/skills?page=1&limit=10",
            headers=auth_headers,
        )

        assert response.status_code == 200
        data = response.json()
        assert "page" in data
        assert "total" in data

    async def test_search_skills(self, async_client: AsyncClient, auth_headers: dict):
        """测试技能搜索功能。"""
        response = await async_client.get(
            "/api/v1/skills?search=machine",
            headers=auth_headers,
        )

        assert response.status_code == 200


@pytest.mark.asyncio
class TestIndustriesEndpoints:
    """测试行业 API 端点。"""

    async def test_get_industries(self, async_client: AsyncClient, auth_headers: dict):
        """测试获取行业列表。"""
        response = await async_client.get(
            "/api/v1/industries",
            headers=auth_headers,
        )

        assert response.status_code == 200
        data = response.json()
        assert "items" in data


@pytest.mark.asyncio
class TestAnalyticsEndpoints:
    """测试分析 API 端点。"""

    async def test_get_gap_scores(self, async_client: AsyncClient, auth_headers: dict):
        """测试获取差距分数。"""
        response = await async_client.get(
            "/api/v1/analytics/gap-scores",
            headers=auth_headers,
        )

        assert response.status_code == 200

    async def test_get_radar_data(self, async_client: AsyncClient, auth_headers: dict):
        """测试获取雷达图数据。"""
        response = await async_client.get(
            "/api/v1/analytics/radar",
            headers=auth_headers,
        )

        assert response.status_code == 200
