"""
IMDRS V2.0 Rate Limiting Middleware

This module implements rate limiting to prevent API abuse and ensure fair usage.
It uses Redis for distributed rate limiting across multiple server instances.

Features:
- Token bucket algorithm for smooth rate limiting
- Per-user and per-IP rate limits
- Configurable limits for different user tiers
- Automatic retry-after header inclusion
"""

import time
from typing import Optional, Tuple

from fastapi import Request, HTTPException, status
import structlog

from server.config import settings
from server.api.middleware.exception_handlers import RateLimitException

logger = structlog.get_logger(__name__)


# Rate limit tiers (requests per minute)
RATE_LIMITS = {
    "anonymous": 30,
    "basic": 60,
    "premium": 120,
    "admin": 300,
}

# Burst allowance (additional requests allowed in short bursts)
BURST_ALLOWANCE = {
    "anonymous": 5,
    "basic": 10,
    "premium": 20,
    "admin": 50,
}


class RateLimiter:
    """
    Rate limiter using the token bucket algorithm.

    This class implements distributed rate limiting using Redis as a backend.
    It supports multiple rate limit tiers based on user type.

    Attributes:
        redis: Redis client for storing rate limit counters
        window_size: Time window in seconds for rate calculation
    """

    def __init__(self, window_size: int = 60):
        """
        Initialize the rate limiter.

        Args:
            window_size: Time window in seconds (default: 60 = 1 minute)
        """
        self.window_size = window_size
        self._redis = None

    async def _get_redis(self):
        """
        Get or create Redis connection.

        Returns:
            Redis client instance or None if unavailable
        """
        if self._redis is None:
            try:
                from server.api.services.cache import get_redis

                self._redis = await get_redis()
            except Exception as e:
                logger.warning("Redis unavailable for rate limiting", error=str(e))
                return None
        return self._redis

    def _get_client_identifier(self, request: Request) -> str:
        """
        Extract a unique identifier for the client.

        Uses the authenticated user ID if available, otherwise falls back
        to the client IP address.

        Args:
            request: The incoming HTTP request

        Returns:
            String identifier for the client
        """
        # Check for authenticated user
        if hasattr(request.state, "user") and request.state.user:
            return f"user:{request.state.user.id}"

        # Fall back to IP address
        # Handle X-Forwarded-For for clients behind proxies
        forwarded_for = request.headers.get("X-Forwarded-For")
        if forwarded_for:
            # Take the first IP (original client)
            client_ip = forwarded_for.split(",")[0].strip()
        else:
            client_ip = request.client.host if request.client else "unknown"

        return f"ip:{client_ip}"

    def _get_user_tier(self, request: Request) -> str:
        """
        Determine the user's rate limit tier.

        Args:
            request: The incoming HTTP request

        Returns:
            String tier name (anonymous, basic, premium, admin)
        """
        # Check for authenticated user with role
        if hasattr(request.state, "user") and request.state.user:
            user = request.state.user
            if hasattr(user, "role"):
                if user.role in ["admin", "superadmin"]:
                    return "admin"
                elif user.role == "premium":
                    return "premium"
                else:
                    return "basic"
            return "basic"

        return "anonymous"

    async def check_rate_limit(
        self,
        request: Request,
        custom_limit: Optional[int] = None,
        custom_key: Optional[str] = None,
    ) -> Tuple[bool, int, int]:
        """
        Check if a request is within rate limits.

        Uses a sliding window algorithm to track request counts.

        Args:
            request: The incoming HTTP request
            custom_limit: Optional override for the rate limit
            custom_key: Optional custom key for rate limiting

        Returns:
            Tuple of (allowed: bool, remaining: int, reset_time: int)
        """
        redis = await self._get_redis()

        # If Redis is unavailable, allow the request (fail open)
        if redis is None:
            return True, -1, 0

        # Build the rate limit key
        identifier = custom_key or self._get_client_identifier(request)
        tier = self._get_user_tier(request)
        key = f"ratelimit:{identifier}:{tier}"

        # Get the rate limit for this tier
        limit = custom_limit or RATE_LIMITS.get(tier, 30)
        burst = BURST_ALLOWANCE.get(tier, 5)
        total_limit = limit + burst

        # Current timestamp
        now = int(time.time())
        window_start = now - self.window_size

        try:
            # Use Redis pipeline for atomic operations
            async with redis.pipeline(transaction=True) as pipe:
                # Remove old entries outside the window
                await pipe.zremrangebyscore(key, 0, window_start)

                # Count current requests in window
                await pipe.zcard(key)

                # Add current request
                await pipe.zadd(key, {str(now): now})

                # Set expiry on the key
                await pipe.expire(key, self.window_size * 2)

                # Execute pipeline
                results = await pipe.execute()

            # Get the count (result of zcard)
            current_count = results[1]

            # Calculate remaining requests
            remaining = max(0, total_limit - current_count - 1)

            # Calculate reset time
            reset_time = now + self.window_size

            # Check if over limit
            if current_count >= total_limit:
                logger.warning(
                    "Rate limit exceeded",
                    identifier=identifier,
                    tier=tier,
                    count=current_count,
                    limit=total_limit,
                )
                return False, 0, reset_time

            return True, remaining, reset_time

        except Exception as e:
            logger.error("Rate limit check failed", error=str(e))
            # Fail open on errors
            return True, -1, 0

    async def get_rate_limit_headers(
        self,
        request: Request,
    ) -> dict[str, str]:
        """
        Get rate limit headers for the response.

        Args:
            request: The incoming HTTP request

        Returns:
            Dictionary of rate limit headers
        """
        tier = self._get_user_tier(request)
        limit = RATE_LIMITS.get(tier, 30)
        burst = BURST_ALLOWANCE.get(tier, 5)

        allowed, remaining, reset_time = await self.check_rate_limit(request)

        return {
            "X-RateLimit-Limit": str(limit + burst),
            "X-RateLimit-Remaining": str(max(0, remaining)),
            "X-RateLimit-Reset": str(reset_time),
        }


# Global rate limiter instance
rate_limiter = RateLimiter()


async def rate_limit_dependency(request: Request) -> None:
    """
    FastAPI dependency for rate limiting.

    Add this to route dependencies to enforce rate limits.

    Args:
        request: The incoming HTTP request

    Raises:
        RateLimitException: If rate limit is exceeded

    Usage:
        @router.get("/endpoint", dependencies=[Depends(rate_limit_dependency)])
        async def endpoint():
            pass
    """
    allowed, remaining, reset_time = await rate_limiter.check_rate_limit(request)

    if not allowed:
        retry_after = max(1, reset_time - int(time.time()))
        raise RateLimitException(retry_after=retry_after)


def rate_limit(requests_per_minute: int = 60):
    """
    Decorator factory for custom rate limits.

    Creates a dependency with a custom rate limit for specific endpoints.

    Args:
        requests_per_minute: Maximum requests allowed per minute

    Returns:
        Dependency function for rate limiting

    Usage:
        @router.get("/heavy-endpoint")
        async def heavy_endpoint(
            _: None = Depends(rate_limit(10))  # Only 10 requests/minute
        ):
            pass
    """

    async def custom_rate_limit(request: Request) -> None:
        """Custom rate limit check with specified limit."""
        allowed, remaining, reset_time = await rate_limiter.check_rate_limit(
            request, custom_limit=requests_per_minute
        )

        if not allowed:
            retry_after = max(1, reset_time - int(time.time()))
            raise RateLimitException(retry_after=retry_after)

    return custom_rate_limit
