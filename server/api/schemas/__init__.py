"""
IMDRS V2.0 API Schemas Package

This package contains Pydantic models for request/response validation.
All schemas follow consistent naming conventions:
- *Create: For POST request bodies
- *Update: For PUT/PATCH request bodies
- *Response: For response payloads
- *Filter: For query parameters

The schemas ensure type safety and automatic documentation generation.
"""

from server.api.schemas.auth import (
    LoginRequest,
    TokenResponse,
    TokenPayload,
    RefreshTokenRequest,
)
from server.api.schemas.user import (
    UserCreate,
    UserUpdate,
    UserResponse,
    UserProfile,
)
from server.api.schemas.skill import (
    SkillCreate,
    SkillUpdate,
    SkillResponse,
    SkillFilter,
    SkillWithGapScore,
)
from server.api.schemas.industry import (
    IndustryCreate,
    IndustryUpdate,
    IndustryResponse,
    IndustryFilter,
)
from server.api.schemas.document import (
    DocumentCreate,
    DocumentResponse,
    DocumentFilter,
    DocumentType,
)
from server.api.schemas.analytics import (
    GapScoreResponse,
    TrendDataPoint,
    ForecastResponse,
    DemandSupplyAnalysis,
)
from server.api.schemas.common import (
    PaginatedResponse,
    PaginationParams,
    SortParams,
    HealthResponse,
)

__all__ = [
    # Auth
    "LoginRequest",
    "TokenResponse",
    "TokenPayload",
    "RefreshTokenRequest",
    # User
    "UserCreate",
    "UserUpdate",
    "UserResponse",
    "UserProfile",
    # Skill
    "SkillCreate",
    "SkillUpdate",
    "SkillResponse",
    "SkillFilter",
    "SkillWithGapScore",
    # Industry
    "IndustryCreate",
    "IndustryUpdate",
    "IndustryResponse",
    "IndustryFilter",
    # Document
    "DocumentCreate",
    "DocumentResponse",
    "DocumentFilter",
    "DocumentType",
    # Analytics
    "GapScoreResponse",
    "TrendDataPoint",
    "ForecastResponse",
    "DemandSupplyAnalysis",
    # Common
    "PaginatedResponse",
    "PaginationParams",
    "SortParams",
    "HealthResponse",
]
