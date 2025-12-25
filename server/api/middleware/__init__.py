"""
IMDRS V2.0 Middleware Package

This package contains middleware components for the FastAPI application:
- Authentication: JWT token validation and user extraction
- Rate Limiting: Request throttling to prevent abuse
- Exception Handlers: Consistent error response formatting
- Logging: Request/response logging and tracing
"""

from server.api.middleware.auth import (
    get_current_user,
    get_current_active_user,
    get_optional_user,
    oauth2_scheme,
)
from server.api.middleware.exception_handlers import register_exception_handlers

__all__ = [
    "get_current_user",
    "get_current_active_user",
    "get_optional_user",
    "oauth2_scheme",
    "register_exception_handlers",
]
