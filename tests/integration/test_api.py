"""
IMDRS V2.0 API Integration Tests

Integration tests for API endpoints.
"""

import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
class TestHealthEndpoint:
    """Test health check endpoint."""

    async def test_health_check(self, async_client: AsyncClient):
        """Test the health check endpoint returns OK."""
        response = await async_client.get("/api/v1/health")

        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"

    async def test_health_check_contains_version(self, async_client: AsyncClient):
        """Test health check includes version info."""
        response = await async_client.get("/api/v1/health")

        data = response.json()
        assert "version" in data


@pytest.mark.asyncio
class TestAuthEndpoints:
    """Test authentication endpoints."""

    async def test_register_user(self, async_client: AsyncClient, sample_user: dict):
        """Test user registration."""
        response = await async_client.post(
            "/api/v1/auth/register",
            json=sample_user,
        )

        # Should succeed or return conflict if user exists
        assert response.status_code in [201, 409]

    async def test_login_user(self, async_client: AsyncClient, sample_user: dict):
        """Test user login."""
        # First register
        await async_client.post("/api/v1/auth/register", json=sample_user)

        # Then login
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
        """Test login with invalid credentials."""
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
    """Test skills API endpoints."""

    async def test_get_skills(self, async_client: AsyncClient, auth_headers: dict):
        """Test getting list of skills."""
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
        """Test skills pagination."""
        response = await async_client.get(
            "/api/v1/skills?page=1&limit=10",
            headers=auth_headers,
        )

        assert response.status_code == 200
        data = response.json()
        assert "page" in data
        assert "total" in data

    async def test_search_skills(self, async_client: AsyncClient, auth_headers: dict):
        """Test skill search."""
        response = await async_client.get(
            "/api/v1/skills?search=machine",
            headers=auth_headers,
        )

        assert response.status_code == 200


@pytest.mark.asyncio
class TestIndustriesEndpoints:
    """Test industries API endpoints."""

    async def test_get_industries(self, async_client: AsyncClient, auth_headers: dict):
        """Test getting list of industries."""
        response = await async_client.get(
            "/api/v1/industries",
            headers=auth_headers,
        )

        assert response.status_code == 200
        data = response.json()
        assert "items" in data


@pytest.mark.asyncio
class TestAnalyticsEndpoints:
    """Test analytics API endpoints."""

    async def test_get_gap_scores(self, async_client: AsyncClient, auth_headers: dict):
        """Test getting gap scores."""
        response = await async_client.get(
            "/api/v1/analytics/gap-scores",
            headers=auth_headers,
        )

        assert response.status_code == 200

    async def test_get_radar_data(self, async_client: AsyncClient, auth_headers: dict):
        """Test getting radar chart data."""
        response = await async_client.get(
            "/api/v1/analytics/radar",
            headers=auth_headers,
        )

        assert response.status_code == 200
