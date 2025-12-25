"""
IMDRS V2.0 Database Service

本模块使用 SQLAlchemy 提供支持异步 PostgreSQL 的数据库连接管理，主要功能包括：
- 连接池初始化
- 使用上下文管理器进行会话管理
- 优雅的连接清理

使用方法：
    # 启动时初始化
    await init_database()

    # 在路由处理函数中使用
    async with get_db_session() as session:
        result = await session.execute(query)

    # 关闭时清理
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


# 全局引擎和会话工厂
_engine: Optional[AsyncEngine] = None
_session_factory: Optional[async_sessionmaker[AsyncSession]] = None


class Base(DeclarativeBase):
    """
    所有 ORM 模型的 SQLAlchemy 声明基类。

    所有数据库模型都应该继承这个基类。

    示例：
        class User(Base):
            __tablename__ = "users"
            id = Column(Integer, primary_key=True)
            email = Column(String, unique=True)
    """

    pass


async def init_database() -> None:
    """
    初始化数据库连接池。

    创建异步引擎和会话工厂。应该在应用启动时调用一次。

    抛出异常：
        Exception: 如果连接数据库失败
    """
    global _engine, _session_factory

    logger.info(
        "Initializing database connection",
        host=settings.DB_HOST,
        database=settings.DB_NAME,
    )

    try:
        # 创建带连接池的异步引擎
        _engine = create_async_engine(
            settings.DATABASE_URL,
            echo=settings.DB_ECHO,
            pool_size=settings.DB_POOL_SIZE,
            max_overflow=settings.DB_MAX_OVERFLOW,
            pool_pre_ping=True,  # 使用前验证连接
            pool_recycle=3600,  # 1小时后回收连接
        )

        # 创建会话工厂
        _session_factory = async_sessionmaker(
            bind=_engine,
            class_=AsyncSession,
            expire_on_commit=False,
            autocommit=False,
            autoflush=False,
        )

        # 测试连接
        async with _engine.begin() as conn:
            await conn.execute("SELECT 1")

        logger.info("Database connection initialized successfully")

    except Exception as e:
        logger.error("Failed to initialize database connection", error=str(e))
        raise


async def close_database() -> None:
    """
    关闭数据库连接池。

    应该在应用关闭时调用以进行优雅清理。
    """
    global _engine, _session_factory

    if _engine is not None:
        await _engine.dispose()
        _engine = None
        _session_factory = None
        logger.info("Database connections closed")


async def get_database() -> Optional[AsyncEngine]:
    """
    获取数据库引擎。

    返回：
        如果已初始化则返回 AsyncEngine，否则返回 None
    """
    return _engine


@asynccontextmanager
async def get_db_session() -> AsyncGenerator[AsyncSession, None]:
    """
    获取数据库会话作为上下文管理器。

    提供一个会话，成功时自动提交，异常时自动回滚。

    生成：
        AsyncSession: 用于查询的数据库会话

    抛出异常：
        RuntimeError: 如果数据库未初始化

    示例：
        async with get_db_session() as session:
            user = await session.get(User, user_id)
            user.name = "New Name"
            # 上下文退出时自动提交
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
    FastAPI 依赖注入用的数据库会话。

    使用方法：
        @router.get("/items")
        async def get_items(session: AsyncSession = Depends(get_db_session_dependency)):
            ...
    """
    async with get_db_session() as session:
        yield session


# =============================================================================
# 数据库工具函数
# =============================================================================


async def execute_raw_query(query: str, params: Optional[dict] = None) -> list:
    """
    执行原始 SQL 查询并返回结果。

    参数：
        query: SQL 查询字符串
        params: 可选的查询参数

    返回：
        结果行列表

    示例：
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
    检查数据库中是否存在指定表。

    参数：
        table_name: 要检查的表名

    返回：
        如果表存在返回 True，否则返回 False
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
    获取数据库统计信息用于监控。

    返回：
        包含数据库统计信息的字典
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
# 测试数据库支持
# =============================================================================


def create_test_engine() -> AsyncEngine:
    """
    创建测试数据库引擎（使用内存 SQLite 或测试 PostgreSQL）。

    用于单元测试，不影响生产数据库。

    返回：
        用于测试的 AsyncEngine
    """
    test_url = settings.DATABASE_URL.replace(
        settings.DB_NAME,
        f"{settings.DB_NAME}_test"
    )

    return create_async_engine(
        test_url,
        echo=True,
        poolclass=NullPool,  # 测试时禁用连接池
    )


async def create_all_tables() -> None:
    """
    创建所有数据库表。

    用于初始设置和测试。
    """
    if _engine is None:
        raise RuntimeError("Database not initialized")

    async with _engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    logger.info("All database tables created")


async def drop_all_tables() -> None:
    """
    删除所有数据库表。

    警告：这是破坏性操作！仅在开发/测试环境中使用。
    """
    if _engine is None:
        raise RuntimeError("Database not initialized")

    async with _engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)

    logger.warning("All database tables dropped")
