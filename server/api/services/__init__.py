"""
IMDRS V2.0 Services Package

This package contains business logic services that implement the core
functionality of the IMDRS system. Services are organized by domain:

- database: Database connection and session management
- cache: Redis caching layer
- search: Elasticsearch integration
- user_service: User management operations
- auth_service: Authentication utilities
- skill_service: Skill CRUD and analysis
- industry_service: Industry CRUD and analysis
- company_service: Company operations
- document_service: Document ingestion and processing
- analytics_service: Gap score calculations and forecasting
- recommendation_service: Personalized recommendations
- workspace_service: Collaborative workspace management
- alert_service: Alert configuration and notifications
- resume_parser: Resume/CV parsing for skill extraction
"""

from server.api.services.database import (
    init_database,
    close_database,
    get_database,
    get_db_session,
)
from server.api.services.cache import (
    init_redis,
    close_redis,
    get_redis,
)
from server.api.services.search import (
    init_elasticsearch,
    get_elasticsearch,
)

__all__ = [
    # Database
    "init_database",
    "close_database",
    "get_database",
    "get_db_session",
    # Cache
    "init_redis",
    "close_redis",
    "get_redis",
    # Search
    "init_elasticsearch",
    "get_elasticsearch",
]
