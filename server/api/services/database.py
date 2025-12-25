"""
IMDRS V2.0 Database Service

This module provides database connection management using SQLAlchemy
with async PostgreSQL support. It handles:
- Connection pool initialization
- Session management with context managers
- Graceful connection cleanup

Usage:
    # Initialize at startup
    await init_database()

    # Use in route handlers
    async with get_db_session() as session:
        result = await session.execute(query)

    # Cleanup at shutdown
    await close_database()
"""

from contextlib import asynccontextmanager
from typing import AsyncGenerator, Optional

from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
    AsyncEngine,
)
from sqlalchemy.orm import DeclarativeBase
from sqlalchemy.pool import NullPool
import structlog

from server.config import settings

logger = structlog.get_logger(__name__)


# Global engine and session factory
_engine: Optional[AsyncEngine] = None
_session_factory: Optional[async_sessionmaker[AsyncSession]] = None


class Base(DeclarativeBase):
    """
    SQLAlchemy declarative base for all ORM models.

    All database models should inherit from this base class.

    Example:
        class User(Base):
            __tablename__ = "users"
            id = Column(Integer, primary_key=True)
            email = Column(String, unique=True)
    """

    pass


async def init_database() -> None:
    """
    Initialize the database connection pool.

    Creates the async engine and session factory. Should be called
    once at application startup.

    Raises:
        Exception: If connection to database fails
    """
    global _engine, _session_factory

    logger.info(
        "Initializing database connection",
        host=settings.DB_HOST,
        database=settings.DB_NAME,
    )

    try:
        # Create async engine with connection pooling
        _engine = create_async_engine(
            settings.DATABASE_URL,
            echo=settings.DB_ECHO,
            pool_size=settings.DB_POOL_SIZE,
            max_overflow=settings.DB_MAX_OVERFLOW,
            pool_pre_ping=True,  # Verify connections before use
            pool_recycle=3600,  # Recycle connections after 1 hour
        )

        # Create session factory
        _session_factory = async_sessionmaker(
            bind=_engine,
            class_=AsyncSession,
            expire_on_commit=False,
            autocommit=False,
            autoflush=False,
        )

        # Test the connection
        async with _engine.begin() as conn:
            await conn.execute("SELECT 1")

        logger.info("Database connection initialized successfully")

    except Exception as e:
        logger.error("Failed to initialize database connection", error=str(e))
        raise


async def close_database() -> None:
    """
    Close the database connection pool.

    Should be called at application shutdown for graceful cleanup.
    """
    global _engine, _session_factory

    if _engine is not None:
        await _engine.dispose()
        _engine = None
        _session_factory = None
        logger.info("Database connections closed")


async def get_database() -> Optional[AsyncEngine]:
    """
    Get the database engine.

    Returns:
        AsyncEngine if initialized, None otherwise
    """
    return _engine


@asynccontextmanager
async def get_db_session() -> AsyncGenerator[AsyncSession, None]:
    """
    Get a database session as a context manager.

    Provides a session that automatically commits on success and
    rolls back on exception.

    Yields:
        AsyncSession: Database session for queries

    Raises:
        RuntimeError: If database is not initialized

    Example:
        async with get_db_session() as session:
            user = await session.get(User, user_id)
            user.name = "New Name"
            # Automatically commits on context exit
    """
    if _session_factory is None:
        raise RuntimeError(
            "Database not initialized. Call init_database() first."
        )

    session = _session_factory()

    try:
        yield session
        await session.commit()
    except Exception as e:
        await session.rollback()
        logger.error("Database session error, rolled back", error=str(e))
        raise
    finally:
        await session.close()


async def get_db_session_dependency() -> AsyncGenerator[AsyncSession, None]:
    """
    FastAPI dependency for database sessions.

    Usage:
        @router.get("/items")
        async def get_items(session: AsyncSession = Depends(get_db_session_dependency)):
            ...
    """
    async with get_db_session() as session:
        yield session


# =============================================================================
# Database Utilities
# =============================================================================


async def execute_raw_query(query: str, params: Optional[dict] = None) -> list:
    """
    Execute a raw SQL query and return results.

    Args:
        query: SQL query string
        params: Optional query parameters

    Returns:
        List of result rows

    Example:
        results = await execute_raw_query(
            "SELECT * FROM users WHERE email = :email",
            {"email": "user@example.com"}
        )
    """
    async with get_db_session() as session:
        result = await session.execute(query, params or {})
        return result.fetchall()


async def check_table_exists(table_name: str) -> bool:
    """
    Check if a table exists in the database.

    Args:
        table_name: Name of the table to check

    Returns:
        True if table exists, False otherwise
    """
    query = """
        SELECT EXISTS (
            SELECT FROM information_schema.tables
            WHERE table_name = :table_name
        )
    """
    async with get_db_session() as session:
        result = await session.execute(query, {"table_name": table_name})
        return result.scalar()


async def get_database_stats() -> dict:
    """
    Get database statistics for monitoring.

    Returns:
        Dict with database statistics
    """
    if _engine is None:
        return {"status": "not_initialized"}

    pool = _engine.pool

    return {
        "status": "connected",
        "pool_size": pool.size() if hasattr(pool, "size") else "N/A",
        "checked_in": pool.checkedin() if hasattr(pool, "checkedin") else "N/A",
        "checked_out": pool.checkedout() if hasattr(pool, "checkedout") else "N/A",
        "overflow": pool.overflow() if hasattr(pool, "overflow") else "N/A",
    }


# =============================================================================
# Test Database Support
# =============================================================================


def create_test_engine() -> AsyncEngine:
    """
    Create a test database engine with in-memory SQLite or test PostgreSQL.

    Used for unit testing without affecting the production database.

    Returns:
        AsyncEngine for testing
    """
    test_url = settings.DATABASE_URL.replace(
        settings.DB_NAME,
        f"{settings.DB_NAME}_test"
    )

    return create_async_engine(
        test_url,
        echo=True,
        poolclass=NullPool,  # Disable pooling for tests
    )


async def create_all_tables() -> None:
    """
    Create all database tables.

    Used for initial setup and testing.
    """
    if _engine is None:
        raise RuntimeError("Database not initialized")

    async with _engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    logger.info("All database tables created")


async def drop_all_tables() -> None:
    """
    Drop all database tables.

    WARNING: This is destructive! Only use in development/testing.
    """
    if _engine is None:
        raise RuntimeError("Database not initialized")

    async with _engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)

    logger.warning("All database tables dropped")
