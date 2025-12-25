"""
IMDRS V2.0 主应用程序入口点

本模块创建并配置 FastAPI 应用程序实例。
它设置了：
- CORS 中间件用于跨域请求
- 认证中间件用于 JWT 验证
- 限流中间件用于防止滥用
- 日志中间件用于请求/响应追踪
- 异常处理器用于一致的错误响应
- OpenAPI 文档配置
- 健康检查端点
- 所有 API 路由注册

使用方法：
    # 使用 uvicorn 运行
    uvicorn server.api.main:app --reload

    # 或通过程序方式运行
    from server.api.main import create_application
    app = create_application()
"""

import logging
import time
from contextlib import asynccontextmanager
from typing import AsyncGenerator, Callable

import structlog
from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import ORJSONResponse

from server.config import settings

# 配置结构化日志以提高可观测性
structlog.configure(
    processors=[
        structlog.stdlib.filter_by_level,
        structlog.stdlib.add_logger_name,
        structlog.stdlib.add_log_level,
        structlog.stdlib.PositionalArgumentsFormatter(),
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.StackInfoRenderer(),
        structlog.processors.format_exc_info,
        structlog.processors.UnicodeDecoder(),
        structlog.processors.JSONRenderer(),
    ],
    wrapper_class=structlog.stdlib.BoundLogger,
    context_class=dict,
    logger_factory=structlog.stdlib.LoggerFactory(),
    cache_logger_on_first_use=True,
)

# 为本模块创建日志记录器实例
logger = structlog.get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """
    应用程序生命周期上下文管理器，用于启动和关闭事件。

    此上下文管理器处理：
    - 启动时初始化数据库连接池
    - 启动时建立 Redis 连接
    - 启动时配置 Elasticsearch 客户端
    - 启动时加载/预热 ML 模型
    - 关闭时优雅地清理资源

    参数：
        app: FastAPI 应用程序实例

    生成：
        None - 在正常运行期间将控制权传递给应用程序
    """
    # =========================================================================
    # 启动逻辑
    # =========================================================================
    logger.info(
        "正在启动 IMDRS 应用程序",
        app_name=settings.APP_NAME,
        environment=settings.APP_ENV,
        debug=settings.DEBUG,
    )

    # 初始化数据库连接池
    try:
        from server.api.services.database import init_database, get_database

        await init_database()
        logger.info("数据库连接池初始化成功")
    except Exception as e:
        logger.error("初始化数据库失败", error=str(e))
        # 不中断启动 - 允许应用在没有数据库的情况下运行以进行健康检查

    # 初始化 Redis 连接
    try:
        from server.api.services.cache import init_redis

        await init_redis()
        logger.info("Redis 连接建立成功")
    except Exception as e:
        logger.warning("连接 Redis 失败 - 缓存已禁用", error=str(e))

    # 初始化 Elasticsearch 客户端
    try:
        from server.api.services.search import init_elasticsearch

        await init_elasticsearch()
        logger.info("Elasticsearch 客户端初始化成功")
    except Exception as e:
        logger.warning("连接 Elasticsearch 失败 - 搜索已禁用", error=str(e))

    # 预热 ML 模型（可选，用于加快首次请求）
    if not settings.DEBUG:
        try:
            from ml_models.nlp.skill_extractor import warm_up_models

            await warm_up_models()
            logger.info("ML 模型预热成功")
        except Exception as e:
            logger.warning("预热 ML 模型失败", error=str(e))

    logger.info("应用程序启动完成")

    # =========================================================================
    # 应用程序运行中
    # =========================================================================
    yield

    # =========================================================================
    # 关闭逻辑
    # =========================================================================
    logger.info("正在启动优雅关闭")

    # 关闭数据库连接
    try:
        from server.api.services.database import close_database

        await close_database()
        logger.info("数据库连接已关闭")
    except Exception as e:
        logger.error("关闭数据库连接时出错", error=str(e))

    # 关闭 Redis 连接
    try:
        from server.api.services.cache import close_redis

        await close_redis()
        logger.info("Redis 连接已关闭")
    except Exception as e:
        logger.error("关闭 Redis 连接时出错", error=str(e))

    logger.info("应用程序关闭完成")


def create_application() -> FastAPI:
    """
    创建并配置 FastAPI 应用程序实例。

    此工厂函数创建一个完整配置的 FastAPI 应用程序，包含：
    - OpenAPI 文档（Swagger UI 和 ReDoc）
    - CORS 中间件用于跨域请求
    - GZip 压缩用于响应优化
    - 自定义异常处理器
    - 所有路由注册

    返回：
        FastAPI: 一个完整配置的 FastAPI 应用程序实例

    示例：
        >>> app = create_application()
        >>> # 使用任何 ASGI 服务器运行
        >>> uvicorn.run(app, host="0.0.0.0", port=8000)
    """
    # 创建带有 OpenAPI 配置的 FastAPI 应用程序
    application = FastAPI(
        title="IMDRS API",
        description="""
## 工业数学需求雷达系统 API

此 API 提供对 IMDRS 平台的访问，用于分析数学能力与工业部门需求之间的匹配度。

### 功能特性

- **技能分析**：从各种来源提取和分析数学技能
- **需求预测**：预测未来技能需求趋势
- **知识图谱**：查询技能、行业和公司之间的关系
- **推荐系统**：获取个性化的技能和职业推荐
- **用户管理**：认证、个人资料和协作工作区

### 认证

大多数端点需要 JWT 认证。通过 `/api/v1/auth/login` 获取令牌，
并在 Authorization 头中包含它：`Bearer <token>`

### 限流

API 请求被限流以防止滥用：
- 匿名用户：30 次请求/分钟
- 已认证用户：60 次请求/分钟
- 高级用户：120 次请求/分钟
        """,
        version="2.0.0",
        openapi_url=f"{settings.API_PREFIX}/openapi.json",
        docs_url=f"{settings.API_PREFIX}/docs",
        redoc_url=f"{settings.API_PREFIX}/redoc",
        default_response_class=ORJSONResponse,  # 更快的 JSON 序列化
        lifespan=lifespan,
        license_info={
            "name": "MIT 许可证",
            "url": "https://opensource.org/licenses/MIT",
        },
        contact={
            "name": "IMDRS 技术支持",
            "email": "support@imdrs.com",
        },
    )

    # =========================================================================
    # 中间件配置
    # =========================================================================

    # CORS 中间件 - 必须首先添加
    application.add_middleware(
        CORSMiddleware,
        allow_origins=settings.CORS_ORIGINS,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
        expose_headers=["X-Request-ID", "X-Process-Time"],
    )

    # GZip 压缩用于大于 1KB 的响应
    application.add_middleware(GZipMiddleware, minimum_size=1000)

    # =========================================================================
    # 自定义中间件
    # =========================================================================

    @application.middleware("http")
    async def add_request_id_and_timing(
        request: Request, call_next: Callable
    ) -> Response:
        """
        为所有响应添加请求 ID 和处理时间头。

        此中间件：
        1. 生成用于追踪的唯一请求 ID
        2. 测量请求处理时间
        3. 将两者添加到响应头中
        4. 记录请求/响应详情

        参数：
            request: 传入的 HTTP 请求
            call_next: 链中的下一个中间件/处理器

        返回：
            带有添加头的响应
        """
        import uuid

        # 生成唯一请求 ID
        request_id = str(uuid.uuid4())
        request.state.request_id = request_id

        # 测量处理时间
        start_time = time.perf_counter()

        # 处理请求
        response = await call_next(request)

        # 计算处理时间
        process_time = time.perf_counter() - start_time

        # 添加自定义头
        response.headers["X-Request-ID"] = request_id
        response.headers["X-Process-Time"] = f"{process_time:.4f}"

        # 记录请求详情（跳过健康检查以减少噪音）
        if not request.url.path.endswith("/health"):
            logger.info(
                "请求已处理",
                request_id=request_id,
                method=request.method,
                path=request.url.path,
                status_code=response.status_code,
                process_time=f"{process_time:.4f}s",
            )

        return response

    # =========================================================================
    # 异常处理器
    # =========================================================================

    from server.api.middleware.exception_handlers import register_exception_handlers

    register_exception_handlers(application)

    # =========================================================================
    # 路由注册
    # =========================================================================

    # 导入并包含所有路由模块
    from server.api.routes import (
        auth,
        users,
        skills,
        industries,
        companies,
        documents,
        analytics,
        recommendations,
        search,
        workspaces,
        alerts,
        health,
    )

    # 健康检查路由（无前缀以兼容负载均衡器）
    application.include_router(health.router, tags=["健康检查"])

    # API v1 路由
    api_prefix = settings.API_PREFIX

    application.include_router(
        auth.router,
        prefix=f"{api_prefix}/auth",
        tags=["认证"],
    )

    application.include_router(
        users.router,
        prefix=f"{api_prefix}/users",
        tags=["用户"],
    )

    application.include_router(
        skills.router,
        prefix=f"{api_prefix}/skills",
        tags=["技能"],
    )

    application.include_router(
        industries.router,
        prefix=f"{api_prefix}/industries",
        tags=["行业"],
    )

    application.include_router(
        companies.router,
        prefix=f"{api_prefix}/companies",
        tags=["公司"],
    )

    application.include_router(
        documents.router,
        prefix=f"{api_prefix}/documents",
        tags=["文档"],
    )

    application.include_router(
        analytics.router,
        prefix=f"{api_prefix}/analytics",
        tags=["分析"],
    )

    application.include_router(
        recommendations.router,
        prefix=f"{api_prefix}/recommendations",
        tags=["推荐"],
    )

    application.include_router(
        search.router,
        prefix=f"{api_prefix}/search",
        tags=["搜索"],
    )

    application.include_router(
        workspaces.router,
        prefix=f"{api_prefix}/workspaces",
        tags=["工作区"],
    )

    application.include_router(
        alerts.router,
        prefix=f"{api_prefix}/alerts",
        tags=["提醒"],
    )

    return application


# 创建应用程序实例
app = create_application()


def run() -> None:
    """
    使用 uvicorn 运行应用程序。

    此函数是 `imdrs` 控制台脚本的入口点。
    它使用配置的主机和端口启动 uvicorn 服务器。
    """
    import uvicorn

    uvicorn.run(
        "server.api.main:app",
        host=settings.API_HOST,
        port=settings.API_PORT,
        reload=settings.DEBUG,
        log_level=settings.LOG_LEVEL.lower(),
        access_log=settings.DEBUG,
    )


if __name__ == "__main__":
    run()
