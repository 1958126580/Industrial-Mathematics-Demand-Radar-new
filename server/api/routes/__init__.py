"""
IMDRS V2.0 API Routes Package

This package contains all API route handlers organized by resource:
- auth: Authentication endpoints (login, register, token refresh)
- users: User management endpoints
- skills: Mathematical skill endpoints
- industries: Industry sector endpoints
- companies: Company endpoints
- documents: Document ingestion endpoints
- analytics: Analytics and forecasting endpoints
- recommendations: Personalized recommendation endpoints
- search: Full-text search endpoints
- workspaces: Collaborative workspace endpoints
- alerts: Alert management endpoints
- health: Health check endpoints
"""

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

__all__ = [
    "auth",
    "users",
    "skills",
    "industries",
    "companies",
    "documents",
    "analytics",
    "recommendations",
    "search",
    "workspaces",
    "alerts",
    "health",
]
