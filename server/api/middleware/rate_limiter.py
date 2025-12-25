"""
IMDRS V2.0 速率限制中间件

本模块实现速率限制以防止 API 滥用并确保公平使用。
它使用 Redis 在多个服务器实例之间实现分布式速率限制。

功能特性：
- 用于平滑速率限制的 token bucket 算法
- 按用户和按 IP 的速率限制
- 针对不同用户层级的可配置限制
- 自动包含 retry-after header
"""

import time
from typing import Optional, Tuple

from fastapi import Request, HTTPException, status
import structlog

from server.config import settings
from server.api.middleware.exception_handlers import RateLimitException

logger = structlog.get_logger(__name__)


# 速率限制层级（每分钟请求数）
RATE_LIMITS = {
    "anonymous": 30,
    "basic": 60,
    "premium": 120,
    "admin": 300,
}

# 突发容量（短时间内允许的额外请求数）
BURST_ALLOWANCE = {
    "anonymous": 5,
    "basic": 10,
    "premium": 20,
    "admin": 50,
}


class RateLimiter:
    """
    使用 token bucket 算法的速率限制器。

    此类使用 Redis 作为后端实现分布式速率限制。
    支持基于用户类型的多个速率限制层级。

    属性：
        redis: 用于存储速率限制计数器的 Redis 客户端
        window_size: 用于速率计算的时间窗口（秒）
    """

    def __init__(self, window_size: int = 60):
        """
        初始化速率限制器。

        参数：
            window_size: 时间窗口（秒）（默认：60 = 1 分钟）
        """
        self.window_size = window_size
        self._redis = None

    async def _get_redis(self):
        """
        获取或创建 Redis 连接。

        返回值：
            Redis 客户端实例，如果不可用则返回 None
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
        提取客户端的唯一标识符。

        如果可用，使用已认证的用户 ID，否则回退到客户端 IP 地址。

        参数：
            request: 传入的 HTTP 请求

        返回值：
            客户端的字符串标识符
        """
        # 检查已认证的用户
        if hasattr(request.state, "user") and request.state.user:
            return f"user:{request.state.user.id}"

        # 回退到 IP 地址
        # 处理代理后面客户端的 X-Forwarded-For
        forwarded_for = request.headers.get("X-Forwarded-For")
        if forwarded_for:
            # 取第一个 IP（原始客户端）
            client_ip = forwarded_for.split(",")[0].strip()
        else:
            client_ip = request.client.host if request.client else "unknown"

        return f"ip:{client_ip}"

    def _get_user_tier(self, request: Request) -> str:
        """
        确定用户的速率限制层级。

        参数：
            request: 传入的 HTTP 请求

        返回值：
            层级名称字符串（anonymous, basic, premium, admin）
        """
        # 检查具有角色的已认证用户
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
        检查请求是否在速率限制范围内。

        使用滑动窗口算法跟踪请求计数。

        参数：
            request: 传入的 HTTP 请求
            custom_limit: 可选的速率限制覆盖值
            custom_key: 可选的自定义速率限制键

        返回值：
            元组 (allowed: bool, remaining: int, reset_time: int)
        """
        redis = await self._get_redis()

        # 如果 Redis 不可用，允许请求（失败时开放）
        if redis is None:
            return True, -1, 0

        # 构建速率限制键
        identifier = custom_key or self._get_client_identifier(request)
        tier = self._get_user_tier(request)
        key = f"ratelimit:{identifier}:{tier}"

        # 获取此层级的速率限制
        limit = custom_limit or RATE_LIMITS.get(tier, 30)
        burst = BURST_ALLOWANCE.get(tier, 5)
        total_limit = limit + burst

        # 当前时间戳
        now = int(time.time())
        window_start = now - self.window_size

        try:
            # 使用 Redis pipeline 进行原子操作
            async with redis.pipeline(transaction=True) as pipe:
                # 删除窗口外的旧条目
                await pipe.zremrangebyscore(key, 0, window_start)

                # 统计窗口内的当前请求数
                await pipe.zcard(key)

                # 添加当前请求
                await pipe.zadd(key, {str(now): now})

                # 设置键的过期时间
                await pipe.expire(key, self.window_size * 2)

                # 执行 pipeline
                results = await pipe.execute()

            # 获取计数（zcard 的结果）
            current_count = results[1]

            # 计算剩余请求数
            remaining = max(0, total_limit - current_count - 1)

            # 计算重置时间
            reset_time = now + self.window_size

            # 检查是否超过限制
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
            # 出错时失败开放
            return True, -1, 0

    async def get_rate_limit_headers(
        self,
        request: Request,
    ) -> dict[str, str]:
        """
        获取响应的速率限制 header。

        参数：
            request: 传入的 HTTP 请求

        返回值：
            速率限制 header 字典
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


# 全局速率限制器实例
rate_limiter = RateLimiter()


async def rate_limit_dependency(request: Request) -> None:
    """
    用于速率限制的 FastAPI 依赖项。

    将此项添加到路由依赖项中以执行速率限制。

    参数：
        request: 传入的 HTTP 请求

    异常：
        RateLimitException: 如果超过速率限制

    使用方法：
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
    自定义速率限制的装饰器工厂函数。

    为特定端点创建具有自定义速率限制的依赖项。

    参数：
        requests_per_minute: 每分钟允许的最大请求数

    返回值：
        用于速率限制的依赖函数

    使用方法：
        @router.get("/heavy-endpoint")
        async def heavy_endpoint(
            _: None = Depends(rate_limit(10))  # 仅 10 次请求/分钟
        ):
            pass
    """

    async def custom_rate_limit(request: Request) -> None:
        """使用指定限制进行自定义速率限制检查。"""
        allowed, remaining, reset_time = await rate_limiter.check_rate_limit(
            request, custom_limit=requests_per_minute
        )

        if not allowed:
            retry_after = max(1, reset_time - int(time.time()))
            raise RateLimitException(retry_after=retry_after)

    return custom_rate_limit
