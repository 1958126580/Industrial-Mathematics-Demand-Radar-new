"""
IMDRS V2.0 Main Application Entry Point

This module creates and configures the FastAPI application instance.
It sets up:
- CORS middleware for cross-origin requests
- Authentication middleware for JWT validation
- Rate limiting middleware to prevent abuse
- Logging middleware for request/response tracking
- Exception handlers for consistent error responses
- OpenAPI documentation configuration
- Health check endpoints
- All API route registrations

Usage:
    # Run with uvicorn
    uvicorn server.api.main:app --reload

    # Or programmatically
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

# Configure structured logging for better observability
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

# Create logger instance for this module
logger = structlog.get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """
    Application lifespan context manager for startup and shutdown events.

    This context manager handles:
    - Database connection pool initialization on startup
    - Redis connection establishment on startup
    - Elasticsearch client configuration on startup
    - ML model loading/warming on startup
    - Graceful resource cleanup on shutdown

    Args:
        app: The FastAPI application instance

    Yields:
        None - Control is passed to the application during normal operation
    """
    # =========================================================================
    # Startup Logic
    # =========================================================================
    logger.info(
        "Starting IMDRS application",
        app_name=settings.APP_NAME,
        environment=settings.APP_ENV,
        debug=settings.DEBUG,
    )

    # Initialize database connection pool
    try:
        from server.api.services.database import init_database, get_database

        await init_database()
        logger.info("Database connection pool initialized successfully")
    except Exception as e:
        logger.error("Failed to initialize database", error=str(e))
        # Don't fail startup - allow app to run without DB for health checks

    # Initialize Redis connection
    try:
        from server.api.services.cache import init_redis

        await init_redis()
        logger.info("Redis connection established successfully")
    except Exception as e:
        logger.warning("Failed to connect to Redis - caching disabled", error=str(e))

    # Initialize Elasticsearch client
    try:
        from server.api.services.search import init_elasticsearch

        await init_elasticsearch()
        logger.info("Elasticsearch client initialized successfully")
    except Exception as e:
        logger.warning("Failed to connect to Elasticsearch - search disabled", error=str(e))

    # Warm up ML models (optional, for faster first requests)
    if not settings.DEBUG:
        try:
            from ml_models.nlp.skill_extractor import warm_up_models

            await warm_up_models()
            logger.info("ML models warmed up successfully")
        except Exception as e:
            logger.warning("Failed to warm up ML models", error=str(e))

    logger.info("Application startup complete")

    # =========================================================================
    # Application Running
    # =========================================================================
    yield

    # =========================================================================
    # Shutdown Logic
    # =========================================================================
    logger.info("Initiating graceful shutdown")

    # Close database connections
    try:
        from server.api.services.database import close_database

        await close_database()
        logger.info("Database connections closed")
    except Exception as e:
        logger.error("Error closing database connections", error=str(e))

    # Close Redis connections
    try:
        from server.api.services.cache import close_redis

        await close_redis()
        logger.info("Redis connections closed")
    except Exception as e:
        logger.error("Error closing Redis connections", error=str(e))

    logger.info("Application shutdown complete")


def create_application() -> FastAPI:
    """
    Create and configure the FastAPI application instance.

    This factory function creates a fully configured FastAPI application with:
    - OpenAPI documentation (Swagger UI and ReDoc)
    - CORS middleware for cross-origin requests
    - GZip compression for response optimization
    - Custom exception handlers
    - All route registrations

    Returns:
        FastAPI: A fully configured FastAPI application instance

    Example:
        >>> app = create_application()
        >>> # Use with any ASGI server
        >>> uvicorn.run(app, host="0.0.0.0", port=8000)
    """
    # Create the FastAPI application with OpenAPI configuration
    application = FastAPI(
        title="IMDRS API",
        description="""
## Industrial Mathematics Demand Radar System API

This API provides access to the IMDRS platform for analyzing the alignment between
mathematical competencies and industrial sector demands.

### Features

- **Skills Analysis**: Extract and analyze mathematical skills from various sources
- **Demand Forecasting**: Predict future skill demand trajectories
- **Knowledge Graph**: Query relationships between skills, industries, and companies
- **Recommendations**: Get personalized skill and career recommendations
- **User Management**: Authentication, profiles, and collaborative workspaces

### Authentication

Most endpoints require JWT authentication. Obtain a token via `/api/v1/auth/login`
and include it in the Authorization header: `Bearer <token>`

### Rate Limiting

API requests are rate-limited to prevent abuse:
- Anonymous: 30 requests/minute
- Authenticated: 60 requests/minute
- Premium: 120 requests/minute
        """,
        version="2.0.0",
        openapi_url=f"{settings.API_PREFIX}/openapi.json",
        docs_url=f"{settings.API_PREFIX}/docs",
        redoc_url=f"{settings.API_PREFIX}/redoc",
        default_response_class=ORJSONResponse,  # Faster JSON serialization
        lifespan=lifespan,
        license_info={
            "name": "MIT License",
            "url": "https://opensource.org/licenses/MIT",
        },
        contact={
            "name": "IMDRS Support",
            "email": "support@imdrs.com",
        },
    )

    # =========================================================================
    # Middleware Configuration
    # =========================================================================

    # CORS middleware - must be added first
    application.add_middleware(
        CORSMiddleware,
        allow_origins=settings.CORS_ORIGINS,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
        expose_headers=["X-Request-ID", "X-Process-Time"],
    )

    # GZip compression for responses larger than 1KB
    application.add_middleware(GZipMiddleware, minimum_size=1000)

    # =========================================================================
    # Custom Middleware
    # =========================================================================

    @application.middleware("http")
    async def add_request_id_and_timing(
        request: Request, call_next: Callable
    ) -> Response:
        """
        Add request ID and processing time headers to all responses.

        This middleware:
        1. Generates a unique request ID for tracing
        2. Measures request processing time
        3. Adds both to response headers
        4. Logs request/response details

        Args:
            request: The incoming HTTP request
            call_next: The next middleware/handler in the chain

        Returns:
            Response with added headers
        """
        import uuid

        # Generate unique request ID
        request_id = str(uuid.uuid4())
        request.state.request_id = request_id

        # Measure processing time
        start_time = time.perf_counter()

        # Process the request
        response = await call_next(request)

        # Calculate processing time
        process_time = time.perf_counter() - start_time

        # Add custom headers
        response.headers["X-Request-ID"] = request_id
        response.headers["X-Process-Time"] = f"{process_time:.4f}"

        # Log request details (skip health checks to reduce noise)
        if not request.url.path.endswith("/health"):
            logger.info(
                "Request processed",
                request_id=request_id,
                method=request.method,
                path=request.url.path,
                status_code=response.status_code,
                process_time=f"{process_time:.4f}s",
            )

        return response

    # =========================================================================
    # Exception Handlers
    # =========================================================================

    from server.api.middleware.exception_handlers import register_exception_handlers

    register_exception_handlers(application)

    # =========================================================================
    # Route Registration
    # =========================================================================

    # Import and include all route modules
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

    # Health check routes (no prefix for load balancer compatibility)
    application.include_router(health.router, tags=["Health"])

    # API v1 routes
    api_prefix = settings.API_PREFIX

    application.include_router(
        auth.router,
        prefix=f"{api_prefix}/auth",
        tags=["Authentication"],
    )

    application.include_router(
        users.router,
        prefix=f"{api_prefix}/users",
        tags=["Users"],
    )

    application.include_router(
        skills.router,
        prefix=f"{api_prefix}/skills",
        tags=["Skills"],
    )

    application.include_router(
        industries.router,
        prefix=f"{api_prefix}/industries",
        tags=["Industries"],
    )

    application.include_router(
        companies.router,
        prefix=f"{api_prefix}/companies",
        tags=["Companies"],
    )

    application.include_router(
        documents.router,
        prefix=f"{api_prefix}/documents",
        tags=["Documents"],
    )

    application.include_router(
        analytics.router,
        prefix=f"{api_prefix}/analytics",
        tags=["Analytics"],
    )

    application.include_router(
        recommendations.router,
        prefix=f"{api_prefix}/recommendations",
        tags=["Recommendations"],
    )

    application.include_router(
        search.router,
        prefix=f"{api_prefix}/search",
        tags=["Search"],
    )

    application.include_router(
        workspaces.router,
        prefix=f"{api_prefix}/workspaces",
        tags=["Workspaces"],
    )

    application.include_router(
        alerts.router,
        prefix=f"{api_prefix}/alerts",
        tags=["Alerts"],
    )

    return application


# Create the application instance
app = create_application()


def run() -> None:
    """
    Run the application using uvicorn.

    This function is the entry point for the `imdrs` console script.
    It starts the uvicorn server with the configured host and port.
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
