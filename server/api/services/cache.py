"""
IMDRS V2.0 Cache Service

本模块提供 Redis 缓存功能，用于：
- Session 存储
- 限流计数器
- 查询结果缓存
- 计算值缓存（gap 分数、预测等）

使用方法：
    # 启动时初始化
    await init_redis()

    # 在服务中使用
    redis = await get_redis()
    await redis.set("key", "value", ex=3600)
    value = await redis.get("key")

    # 关闭时清理
    await close_redis()
"""

import json
from typing import Any, Optional, Union

import redis.asyncio as redis
import structlog

from server.config import settings

logger = structlog.get_logger(__name__)

# 全局 Redis 客户端
_redis_client: Optional[redis.Redis] = None


async def init_redis() -> None:
    """
    初始化 Redis 连接。

    创建连接池并测试连接性。
    应该在应用启动时调用一次。

    抛出异常：
        Exception: 如果连接 Redis 失败
    """
    global _redis_client

    logger.info(
        "Initializing Redis connection",
        host=settings.REDIS_HOST,
        port=settings.REDIS_PORT,
        db=settings.REDIS_DB,
    )

    try:
        # 创建带连接池的 Redis 客户端
        _redis_client = redis.Redis(
            host=settings.REDIS_HOST,
            port=settings.REDIS_PORT,
            db=settings.REDIS_DB,
            password=settings.REDIS_PASSWORD or None,
            decode_responses=True,
            socket_timeout=5,
            socket_connect_timeout=5,
            retry_on_timeout=True,
        )

        # 测试连接
        await _redis_client.ping()

        logger.info("Redis connection initialized successfully")

    except Exception as e:
        logger.warning(
            "Failed to initialize Redis connection - caching disabled",
            error=str(e),
        )
        _redis_client = None


async def close_redis() -> None:
    """
    关闭 Redis 连接。

    应该在应用关闭时调用以进行优雅清理。
    """
    global _redis_client

    if _redis_client is not None:
        await _redis_client.close()
        _redis_client = None
        logger.info("Redis connection closed")


async def get_redis() -> Optional[redis.Redis]:
    """
    获取 Redis 客户端。

    返回：
        如果可用则返回 Redis 客户端，否则返回 None
    """
    return _redis_client


# =============================================================================
# 缓存工具类
# =============================================================================


class CacheService:
    """
    高级缓存服务，提供类型化操作。

    为常见的缓存模式提供便捷方法，
    支持自动序列化/反序列化。
    """

    def __init__(self, prefix: str = "imdrs"):
        """
        初始化缓存服务。

        参数：
            prefix: 用于命名空间的键前缀
        """
        self.prefix = prefix
        self.default_ttl = settings.REDIS_CACHE_TTL

    def _make_key(self, key: str) -> str:
        """构建命名空间的缓存键。"""
        return f"{self.prefix}:{key}"

    async def get(self, key: str) -> Optional[Any]:
        """
        获取缓存值。

        参数：
            key: 缓存键

        返回：
            缓存的值，如果未找到或已过期则返回 None
        """
        redis_client = await get_redis()
        if redis_client is None:
            return None

        try:
            value = await redis_client.get(self._make_key(key))
            if value is not None:
                return json.loads(value)
            return None
        except Exception as e:
            logger.warning("Cache get failed", key=key, error=str(e))
            return None

    async def set(
        self,
        key: str,
        value: Any,
        ttl: Optional[int] = None,
    ) -> bool:
        """
        设置缓存值。

        参数：
            key: 缓存键
            value: 要缓存的值（必须可 JSON 序列化）
            ttl: 生存时间（秒），如果未指定则使用默认值

        返回：
            成功返回 True，否则返回 False
        """
        redis_client = await get_redis()
        if redis_client is None:
            return False

        try:
            serialized = json.dumps(value)
            await redis_client.set(
                self._make_key(key),
                serialized,
                ex=ttl or self.default_ttl,
            )
            return True
        except Exception as e:
            logger.warning("Cache set failed", key=key, error=str(e))
            return False

    async def delete(self, key: str) -> bool:
        """
        删除缓存值。

        参数：
            key: 缓存键

        返回：
            已删除返回 True，否则返回 False
        """
        redis_client = await get_redis()
        if redis_client is None:
            return False

        try:
            await redis_client.delete(self._make_key(key))
            return True
        except Exception as e:
            logger.warning("Cache delete failed", key=key, error=str(e))
            return False

    async def delete_pattern(self, pattern: str) -> int:
        """
        删除匹配模式的所有键。

        参数：
            pattern: 带通配符的键模式（例如："skill:*"）

        返回：
            删除的键数量
        """
        redis_client = await get_redis()
        if redis_client is None:
            return 0

        try:
            full_pattern = self._make_key(pattern)
            keys = await redis_client.keys(full_pattern)
            if keys:
                return await redis_client.delete(*keys)
            return 0
        except Exception as e:
            logger.warning("Cache delete pattern failed", pattern=pattern, error=str(e))
            return 0

    async def get_or_set(
        self,
        key: str,
        factory,
        ttl: Optional[int] = None,
    ) -> Any:
        """
        获取缓存值，如果不存在则计算并缓存。

        参数：
            key: 缓存键
            factory: 当缓存不存在时用于计算值的异步函数
            ttl: 生存时间（秒）

        返回：
            缓存的值或计算出的值
        """
        # 尝试从缓存获取
        cached = await self.get(key)
        if cached is not None:
            return cached

        # 计算值
        value = await factory()

        # 缓存它
        await self.set(key, value, ttl)

        return value

    async def increment(self, key: str, amount: int = 1) -> int:
        """
        递增计数器。

        参数：
            key: 计数器键
            amount: 递增量

        返回：
            新的计数器值
        """
        redis_client = await get_redis()
        if redis_client is None:
            return 0

        try:
            return await redis_client.incrby(self._make_key(key), amount)
        except Exception as e:
            logger.warning("Cache increment failed", key=key, error=str(e))
            return 0


# =============================================================================
# 专用缓存函数
# =============================================================================


async def cache_gap_score(
    skill_id: int,
    industry_id: Optional[int],
    score_data: dict,
    ttl: int = 3600,
) -> None:
    """
    缓存计算出的 gap 分数。

    参数：
        skill_id: 技能 ID
        industry_id: 行业 ID（整体分析时为 None）
        score_data: 要缓存的 gap 分数数据
        ttl: 缓存 TTL（秒）
    """
    cache = CacheService()
    key = f"gap_score:{skill_id}:{industry_id or 'all'}"
    await cache.set(key, score_data, ttl)


async def get_cached_gap_score(
    skill_id: int,
    industry_id: Optional[int],
) -> Optional[dict]:
    """
    获取缓存的 gap 分数。

    参数：
        skill_id: 技能 ID
        industry_id: 行业 ID（整体分析时为 None）

    返回：
        缓存的 gap 分数数据或 None
    """
    cache = CacheService()
    key = f"gap_score:{skill_id}:{industry_id or 'all'}"
    return await cache.get(key)


async def invalidate_skill_cache(skill_id: int) -> None:
    """
    使技能的所有缓存条目失效。

    当技能数据更新时调用。

    参数：
        skill_id: 要使失效的技能 ID
    """
    cache = CacheService()
    await cache.delete_pattern(f"skill:{skill_id}:*")
    await cache.delete_pattern(f"gap_score:{skill_id}:*")


async def invalidate_industry_cache(industry_id: int) -> None:
    """
    使行业的所有缓存条目失效。

    当行业数据更新时调用。

    参数：
        industry_id: 要使失效的行业 ID
    """
    cache = CacheService()
    await cache.delete_pattern(f"industry:{industry_id}:*")
    await cache.delete_pattern(f"gap_score:*:{industry_id}")
