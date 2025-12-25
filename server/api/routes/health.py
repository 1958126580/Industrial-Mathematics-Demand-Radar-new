"""
IMDRS V2.0 健康检查路由

本模块提供健康检查 endpoint，用于监控和负载均衡器集成。
这些 endpoint 不需要身份验证，设计为可被基础设施组件频繁调用。

Endpoints:
- GET /health: 基本健康检查
- GET /health/ready: 就绪探针（检查依赖项）
- GET /health/live: 存活探针（简单存活检查）
"""

import time
from datetime import datetime, timezone

from fastapi import APIRouter, Response, status
import structlog

from server.config import settings
from server.api.schemas.common import HealthResponse

logger = structlog.get_logger(__name__)

# 创建 router，不带前缀（在 main.py 中添加）
router = APIRouter()


@router.get(
    "/health",
    response_model=HealthResponse,
    summary="健康检查",
    description="包括依赖项状态的综合健康检查",
    responses={
        200: {"description": "服务健康"},
        503: {"description": "服务不健康"},
    },
)
async def health_check() -> HealthResponse:
    """
    执行所有系统组件的综合健康检查。

    此 endpoint 检查以下组件的健康状态：
    - 数据库连接
    - Redis 连接
    - Elasticsearch 连接

    Returns:
        包含总体状态和各个服务状态的 HealthResponse
    """
    services = {}
    overall_healthy = True

    # 检查数据库连接
    db_status = await check_database_health()
    services["database"] = db_status
    if db_status["status"] != "healthy":
        overall_healthy = False

    # 检查 Redis 连接
    redis_status = await check_redis_health()
    services["redis"] = redis_status
    if redis_status["status"] != "healthy":
        # Redis 不可用属于降级，而非不健康
        if db_status["status"] == "healthy":
            overall_healthy = True  # 仍可运行

    # 检查 Elasticsearch 连接
    es_status = await check_elasticsearch_health()
    services["elasticsearch"] = es_status
    # Elasticsearch 不可用属于降级，非致命

    # 确定总体状态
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
    summary="就绪探针",
    description="Kubernetes 就绪探针 - 检查服务是否可以接受流量",
    responses={
        200: {"description": "服务就绪"},
        503: {"description": "服务未就绪"},
    },
)
async def readiness_probe(response: Response) -> dict:
    """
    Kubernetes 就绪探针。

    检查服务是否准备好接受流量。如果关键依赖项（数据库）
    不可用，返回 503。

    Args:
        response: FastAPI response 对象，用于设置状态码

    Returns:
        包含就绪状态的字典
    """
    # 检查数据库 - 就绪所必需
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
    summary="存活探针",
    description="Kubernetes 存活探针 - 检查服务是否运行中",
    responses={
        200: {"description": "服务存活"},
    },
)
async def liveness_probe() -> dict:
    """
    Kubernetes 存活探针。

    简单检查服务是否正在运行并且可以响应请求。
    除非进程完全卡死，否则应该始终返回 200。

    Returns:
        包含存活状态的字典
    """
    return {
        "alive": True,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


@router.get(
    "/health/version",
    summary="版本信息",
    description="获取应用程序版本和构建信息",
)
async def version_info() -> dict:
    """
    获取应用程序版本和构建信息。

    Returns:
        包含版本详情的字典
    """
    return {
        "name": settings.APP_NAME,
        "version": "2.0.0",
        "environment": settings.APP_ENV,
        "python_version": "3.11+",
        "api_version": settings.API_VERSION,
    }


# =============================================================================
# 健康检查辅助函数
# =============================================================================


async def check_database_health() -> dict:
    """
    检查 PostgreSQL 数据库连接性和延迟。

    Returns:
        包含状态、延迟和任何错误详情的字典
    """
    try:
        from server.api.services.database import get_database

        start_time = time.perf_counter()

        # 尝试获取数据库连接并运行简单查询
        db = await get_database()
        if db is not None:
            # 执行简单查询验证连接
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
    检查 Redis 连接性和延迟。

    Returns:
        包含状态、延迟和任何错误详情的字典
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
    检查 Elasticsearch 连接性和集群健康。

    Returns:
        包含状态、集群健康和任何错误详情的字典
    """
    try:
        from server.api.services.search import get_elasticsearch

        start_time = time.perf_counter()

        es = await get_elasticsearch()
        if es is not None:
            # 检查集群健康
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
