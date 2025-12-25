"""
IMDRS V2.0 Cache Service

This module provides Redis caching functionality for:
- Session storage
- Rate limiting counters
- Query result caching
- Computed value caching (gap scores, forecasts)

Usage:
    # Initialize at startup
    await init_redis()

    # Use in services
    redis = await get_redis()
    await redis.set("key", "value", ex=3600)
    value = await redis.get("key")

    # Cleanup at shutdown
    await close_redis()
"""

import json
from typing import Any, Optional, Union

import redis.asyncio as redis
import structlog

from server.config import settings

logger = structlog.get_logger(__name__)

# Global Redis client
_redis_client: Optional[redis.Redis] = None


async def init_redis() -> None:
    """
    Initialize the Redis connection.

    Creates a connection pool and tests connectivity.
    Should be called once at application startup.

    Raises:
        Exception: If connection to Redis fails
    """
    global _redis_client

    logger.info(
        "Initializing Redis connection",
        host=settings.REDIS_HOST,
        port=settings.REDIS_PORT,
        db=settings.REDIS_DB,
    )

    try:
        # Create Redis client with connection pool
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

        # Test the connection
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
    Close the Redis connection.

    Should be called at application shutdown for graceful cleanup.
    """
    global _redis_client

    if _redis_client is not None:
        await _redis_client.close()
        _redis_client = None
        logger.info("Redis connection closed")


async def get_redis() -> Optional[redis.Redis]:
    """
    Get the Redis client.

    Returns:
        Redis client if available, None otherwise
    """
    return _redis_client


# =============================================================================
# Caching Utilities
# =============================================================================


class CacheService:
    """
    High-level caching service with typed operations.

    Provides convenient methods for common caching patterns with
    automatic serialization/deserialization.
    """

    def __init__(self, prefix: str = "imdrs"):
        """
        Initialize the cache service.

        Args:
            prefix: Key prefix for namespacing
        """
        self.prefix = prefix
        self.default_ttl = settings.REDIS_CACHE_TTL

    def _make_key(self, key: str) -> str:
        """Build a namespaced cache key."""
        return f"{self.prefix}:{key}"

    async def get(self, key: str) -> Optional[Any]:
        """
        Get a cached value.

        Args:
            key: Cache key

        Returns:
            Cached value or None if not found/expired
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
        Set a cached value.

        Args:
            key: Cache key
            value: Value to cache (must be JSON serializable)
            ttl: Time-to-live in seconds (uses default if not specified)

        Returns:
            True if successful, False otherwise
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
        Delete a cached value.

        Args:
            key: Cache key

        Returns:
            True if deleted, False otherwise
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
        Delete all keys matching a pattern.

        Args:
            pattern: Key pattern with wildcards (e.g., "skill:*")

        Returns:
            Number of keys deleted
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
        Get a cached value or compute and cache it.

        Args:
            key: Cache key
            factory: Async function to compute the value if not cached
            ttl: Time-to-live in seconds

        Returns:
            The cached or computed value
        """
        # Try to get from cache
        cached = await self.get(key)
        if cached is not None:
            return cached

        # Compute the value
        value = await factory()

        # Cache it
        await self.set(key, value, ttl)

        return value

    async def increment(self, key: str, amount: int = 1) -> int:
        """
        Increment a counter.

        Args:
            key: Counter key
            amount: Amount to increment by

        Returns:
            New counter value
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
# Specialized Cache Functions
# =============================================================================


async def cache_gap_score(
    skill_id: int,
    industry_id: Optional[int],
    score_data: dict,
    ttl: int = 3600,
) -> None:
    """
    Cache a computed gap score.

    Args:
        skill_id: Skill ID
        industry_id: Industry ID (None for overall)
        score_data: Gap score data to cache
        ttl: Cache TTL in seconds
    """
    cache = CacheService()
    key = f"gap_score:{skill_id}:{industry_id or 'all'}"
    await cache.set(key, score_data, ttl)


async def get_cached_gap_score(
    skill_id: int,
    industry_id: Optional[int],
) -> Optional[dict]:
    """
    Get a cached gap score.

    Args:
        skill_id: Skill ID
        industry_id: Industry ID (None for overall)

    Returns:
        Cached gap score data or None
    """
    cache = CacheService()
    key = f"gap_score:{skill_id}:{industry_id or 'all'}"
    return await cache.get(key)


async def invalidate_skill_cache(skill_id: int) -> None:
    """
    Invalidate all cache entries for a skill.

    Called when skill data is updated.

    Args:
        skill_id: Skill ID to invalidate
    """
    cache = CacheService()
    await cache.delete_pattern(f"skill:{skill_id}:*")
    await cache.delete_pattern(f"gap_score:{skill_id}:*")


async def invalidate_industry_cache(industry_id: int) -> None:
    """
    Invalidate all cache entries for an industry.

    Called when industry data is updated.

    Args:
        industry_id: Industry ID to invalidate
    """
    cache = CacheService()
    await cache.delete_pattern(f"industry:{industry_id}:*")
    await cache.delete_pattern(f"gap_score:*:{industry_id}")
