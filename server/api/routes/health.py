"""
IMDRS V2.0 Health Check Routes

This module provides health check endpoints for monitoring and load balancer
integration. These endpoints are unauthenticated and designed to be called
frequently by infrastructure components.

Endpoints:
- GET /health: Basic health check
- GET /health/ready: Readiness probe (checks dependencies)
- GET /health/live: Liveness probe (simple alive check)
"""

import time
from datetime import datetime, timezone

from fastapi import APIRouter, Response, status
import structlog

from server.config import settings
from server.api.schemas.common import HealthResponse

logger = structlog.get_logger(__name__)

# Create router without prefix (added in main.py)
router = APIRouter()


@router.get(
    "/health",
    response_model=HealthResponse,
    summary="Health Check",
    description="Comprehensive health check including dependency status",
    responses={
        200: {"description": "Service is healthy"},
        503: {"description": "Service is unhealthy"},
    },
)
async def health_check() -> HealthResponse:
    """
    Perform a comprehensive health check of all system components.

    This endpoint checks the health of:
    - Database connection
    - Redis connection
    - Elasticsearch connection

    Returns:
        HealthResponse with overall status and individual service statuses
    """
    services = {}
    overall_healthy = True

    # Check database connection
    db_status = await check_database_health()
    services["database"] = db_status
    if db_status["status"] != "healthy":
        overall_healthy = False

    # Check Redis connection
    redis_status = await check_redis_health()
    services["redis"] = redis_status
    if redis_status["status"] != "healthy":
        # Redis being down is degraded, not unhealthy
        if db_status["status"] == "healthy":
            overall_healthy = True  # Still operational

    # Check Elasticsearch connection
    es_status = await check_elasticsearch_health()
    services["elasticsearch"] = es_status
    # Elasticsearch being down is degraded, not critical

    # Determine overall status
    if overall_healthy:
        overall_status = "healthy"
    elif services["database"]["status"] == "healthy":
        overall_status = "degraded"
    else:
        overall_status = "unhealthy"

    return HealthResponse(
        status=overall_status,
        timestamp=datetime.now(timezone.utc),
        version="2.0.0",
        services=services,
    )


@router.get(
    "/health/ready",
    summary="Readiness Probe",
    description="Kubernetes readiness probe - checks if service can accept traffic",
    responses={
        200: {"description": "Service is ready"},
        503: {"description": "Service is not ready"},
    },
)
async def readiness_probe(response: Response) -> dict:
    """
    Kubernetes readiness probe.

    Checks if the service is ready to accept traffic. Returns 503 if
    critical dependencies (database) are unavailable.

    Args:
        response: FastAPI response object for setting status code

    Returns:
        Dict with ready status
    """
    # Check database - required for readiness
    db_status = await check_database_health()

    if db_status["status"] != "healthy":
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
        return {
            "ready": False,
            "reason": "Database unavailable",
            "details": db_status,
        }

    return {
        "ready": True,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


@router.get(
    "/health/live",
    summary="Liveness Probe",
    description="Kubernetes liveness probe - checks if service is running",
    responses={
        200: {"description": "Service is alive"},
    },
)
async def liveness_probe() -> dict:
    """
    Kubernetes liveness probe.

    Simple check that the service is running and can respond to requests.
    This should always return 200 unless the process is completely stuck.

    Returns:
        Dict with alive status
    """
    return {
        "alive": True,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


@router.get(
    "/health/version",
    summary="Version Information",
    description="Get application version and build information",
)
async def version_info() -> dict:
    """
    Get application version and build information.

    Returns:
        Dict with version details
    """
    return {
        "name": settings.APP_NAME,
        "version": "2.0.0",
        "environment": settings.APP_ENV,
        "python_version": "3.11+",
        "api_version": settings.API_VERSION,
    }


# =============================================================================
# Health Check Helper Functions
# =============================================================================


async def check_database_health() -> dict:
    """
    Check PostgreSQL database connectivity and latency.

    Returns:
        Dict with status, latency, and any error details
    """
    try:
        from server.api.services.database import get_database

        start_time = time.perf_counter()

        # Attempt to get database connection and run a simple query
        db = await get_database()
        if db is not None:
            # Execute a simple query to verify connection
            await db.execute("SELECT 1")

            latency_ms = (time.perf_counter() - start_time) * 1000

            return {
                "status": "healthy",
                "latency_ms": round(latency_ms, 2),
            }
        else:
            return {
                "status": "unhealthy",
                "error": "Database connection not available",
            }

    except Exception as e:
        logger.error("Database health check failed", error=str(e))
        return {
            "status": "unhealthy",
            "error": str(e),
        }


async def check_redis_health() -> dict:
    """
    Check Redis connectivity and latency.

    Returns:
        Dict with status, latency, and any error details
    """
    try:
        from server.api.services.cache import get_redis

        start_time = time.perf_counter()

        redis = await get_redis()
        if redis is not None:
            # Ping Redis
            await redis.ping()

            latency_ms = (time.perf_counter() - start_time) * 1000

            return {
                "status": "healthy",
                "latency_ms": round(latency_ms, 2),
            }
        else:
            return {
                "status": "unavailable",
                "error": "Redis connection not configured",
            }

    except Exception as e:
        logger.warning("Redis health check failed", error=str(e))
        return {
            "status": "unavailable",
            "error": str(e),
        }


async def check_elasticsearch_health() -> dict:
    """
    Check Elasticsearch connectivity and cluster health.

    Returns:
        Dict with status, cluster health, and any error details
    """
    try:
        from server.api.services.search import get_elasticsearch

        start_time = time.perf_counter()

        es = await get_elasticsearch()
        if es is not None:
            # Check cluster health
            health = await es.cluster.health()

            latency_ms = (time.perf_counter() - start_time) * 1000

            cluster_status = health.get("status", "unknown")

            return {
                "status": "healthy" if cluster_status in ["green", "yellow"] else "degraded",
                "cluster_status": cluster_status,
                "latency_ms": round(latency_ms, 2),
            }
        else:
            return {
                "status": "unavailable",
                "error": "Elasticsearch connection not configured",
            }

    except Exception as e:
        logger.warning("Elasticsearch health check failed", error=str(e))
        return {
            "status": "unavailable",
            "error": str(e),
        }
