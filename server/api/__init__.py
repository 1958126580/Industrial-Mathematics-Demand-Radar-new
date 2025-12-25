"""
IMDRS V2.0 API Package

This package contains the FastAPI application implementation including:
- Route handlers for all API endpoints
- Middleware for authentication, logging, and error handling
- Pydantic schemas for request/response validation
- Business logic services

The API follows RESTful conventions and uses OpenAPI for documentation.
"""

from server.api.main import app, create_application

__all__ = ["app", "create_application"]
