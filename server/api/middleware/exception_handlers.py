"""
IMDRS V2.0 Exception Handlers

This module defines custom exception classes and registers global exception
handlers for the FastAPI application. It ensures consistent error response
formatting across all API endpoints.

All error responses follow the format:
{
    "detail": "Human-readable error message",
    "error_code": "MACHINE_READABLE_CODE",
    "timestamp": "2024-01-01T00:00:00Z",
    "path": "/api/v1/endpoint",
    "request_id": "uuid-string"
}
"""

from datetime import datetime, timezone
from typing import Any, Optional

from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import ORJSONResponse
from pydantic import BaseModel
import structlog

logger = structlog.get_logger(__name__)


# =============================================================================
# Custom Exception Classes
# =============================================================================


class IMDRSException(Exception):
    """
    Base exception class for all IMDRS custom exceptions.

    This provides a consistent interface for application-specific errors
    with support for error codes, status codes, and additional details.

    Attributes:
        message: Human-readable error description
        error_code: Machine-readable error identifier
        status_code: HTTP status code to return
        details: Optional additional error information
    """

    def __init__(
        self,
        message: str,
        error_code: str = "INTERNAL_ERROR",
        status_code: int = status.HTTP_500_INTERNAL_SERVER_ERROR,
        details: Optional[dict[str, Any]] = None,
    ):
        self.message = message
        self.error_code = error_code
        self.status_code = status_code
        self.details = details or {}
        super().__init__(self.message)


class NotFoundException(IMDRSException):
    """
    Exception raised when a requested resource is not found.

    Use this for 404 errors when looking up entities by ID or other identifiers.
    """

    def __init__(
        self,
        resource: str,
        identifier: Any,
        details: Optional[dict[str, Any]] = None,
    ):
        super().__init__(
            message=f"{resource} with identifier '{identifier}' not found",
            error_code="RESOURCE_NOT_FOUND",
            status_code=status.HTTP_404_NOT_FOUND,
            details={"resource": resource, "identifier": str(identifier), **(details or {})},
        )


class DuplicateResourceException(IMDRSException):
    """
    Exception raised when attempting to create a duplicate resource.

    Use this for conflicts when creating entities that must be unique.
    """

    def __init__(
        self,
        resource: str,
        field: str,
        value: Any,
        details: Optional[dict[str, Any]] = None,
    ):
        super().__init__(
            message=f"{resource} with {field} '{value}' already exists",
            error_code="DUPLICATE_RESOURCE",
            status_code=status.HTTP_409_CONFLICT,
            details={"resource": resource, "field": field, "value": str(value), **(details or {})},
        )


class ValidationException(IMDRSException):
    """
    Exception raised for business logic validation failures.

    Use this when input passes schema validation but fails business rules.
    """

    def __init__(
        self,
        message: str,
        field: Optional[str] = None,
        details: Optional[dict[str, Any]] = None,
    ):
        super().__init__(
            message=message,
            error_code="VALIDATION_ERROR",
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            details={"field": field, **(details or {})} if field else details,
        )


class AuthenticationException(IMDRSException):
    """
    Exception raised for authentication failures.

    Use this for invalid credentials, expired tokens, etc.
    """

    def __init__(
        self,
        message: str = "Authentication failed",
        details: Optional[dict[str, Any]] = None,
    ):
        super().__init__(
            message=message,
            error_code="AUTHENTICATION_FAILED",
            status_code=status.HTTP_401_UNAUTHORIZED,
            details=details,
        )


class AuthorizationException(IMDRSException):
    """
    Exception raised for authorization failures.

    Use this when authenticated users lack permission for an action.
    """

    def __init__(
        self,
        message: str = "Access denied",
        required_permission: Optional[str] = None,
        details: Optional[dict[str, Any]] = None,
    ):
        super().__init__(
            message=message,
            error_code="ACCESS_DENIED",
            status_code=status.HTTP_403_FORBIDDEN,
            details={"required_permission": required_permission, **(details or {})}
            if required_permission
            else details,
        )


class RateLimitException(IMDRSException):
    """
    Exception raised when rate limit is exceeded.

    Includes retry-after information in details.
    """

    def __init__(
        self,
        retry_after: int = 60,
        details: Optional[dict[str, Any]] = None,
    ):
        super().__init__(
            message=f"Rate limit exceeded. Retry after {retry_after} seconds",
            error_code="RATE_LIMIT_EXCEEDED",
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            details={"retry_after": retry_after, **(details or {})},
        )


class ExternalServiceException(IMDRSException):
    """
    Exception raised when an external service call fails.

    Use this for third-party API failures, database connection issues, etc.
    """

    def __init__(
        self,
        service: str,
        message: str = "External service error",
        details: Optional[dict[str, Any]] = None,
    ):
        super().__init__(
            message=f"{service}: {message}",
            error_code="EXTERNAL_SERVICE_ERROR",
            status_code=status.HTTP_502_BAD_GATEWAY,
            details={"service": service, **(details or {})},
        )


# =============================================================================
# Error Response Schema
# =============================================================================


class ErrorResponse(BaseModel):
    """
    Standard error response schema.

    All API errors return this consistent format for easy client-side handling.
    """

    detail: str
    error_code: str
    timestamp: datetime
    path: str
    request_id: Optional[str] = None
    details: Optional[dict[str, Any]] = None

    class Config:
        json_schema_extra = {
            "example": {
                "detail": "User with identifier '123' not found",
                "error_code": "RESOURCE_NOT_FOUND",
                "timestamp": "2024-01-01T00:00:00Z",
                "path": "/api/v1/users/123",
                "request_id": "550e8400-e29b-41d4-a716-446655440000",
                "details": {"resource": "User", "identifier": "123"},
            }
        }


# =============================================================================
# Exception Handlers
# =============================================================================


def create_error_response(
    request: Request,
    message: str,
    error_code: str,
    status_code: int,
    details: Optional[dict[str, Any]] = None,
) -> ORJSONResponse:
    """
    Create a standardized error response.

    Args:
        request: The incoming request object
        message: Human-readable error message
        error_code: Machine-readable error code
        status_code: HTTP status code
        details: Optional additional error details

    Returns:
        ORJSONResponse with the error payload
    """
    # Get request ID if available
    request_id = getattr(request.state, "request_id", None)

    # Build the error response
    error_response = ErrorResponse(
        detail=message,
        error_code=error_code,
        timestamp=datetime.now(timezone.utc),
        path=str(request.url.path),
        request_id=request_id,
        details=details,
    )

    # Log the error
    logger.error(
        "API Error",
        error_code=error_code,
        message=message,
        path=str(request.url.path),
        request_id=request_id,
        status_code=status_code,
    )

    return ORJSONResponse(
        status_code=status_code,
        content=error_response.model_dump(mode="json", exclude_none=True),
    )


async def imdrs_exception_handler(
    request: Request,
    exc: IMDRSException,
) -> ORJSONResponse:
    """
    Handle IMDRS custom exceptions.

    Args:
        request: The incoming request
        exc: The IMDRS exception that was raised

    Returns:
        Formatted error response
    """
    return create_error_response(
        request=request,
        message=exc.message,
        error_code=exc.error_code,
        status_code=exc.status_code,
        details=exc.details,
    )


async def validation_exception_handler(
    request: Request,
    exc: RequestValidationError,
) -> ORJSONResponse:
    """
    Handle Pydantic validation errors.

    Transforms validation errors into a user-friendly format with
    field-specific error messages.

    Args:
        request: The incoming request
        exc: The validation exception from Pydantic

    Returns:
        Formatted error response with field errors
    """
    # Extract and format validation errors
    errors = []
    for error in exc.errors():
        # Build the field path (e.g., "body.user.email")
        field_path = ".".join(str(loc) for loc in error["loc"])
        errors.append({
            "field": field_path,
            "message": error["msg"],
            "type": error["type"],
        })

    return create_error_response(
        request=request,
        message="Validation error in request data",
        error_code="VALIDATION_ERROR",
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        details={"errors": errors},
    )


async def http_exception_handler(
    request: Request,
    exc: Exception,
) -> ORJSONResponse:
    """
    Handle generic HTTP exceptions from FastAPI.

    Args:
        request: The incoming request
        exc: The HTTP exception

    Returns:
        Formatted error response
    """
    from fastapi import HTTPException

    if isinstance(exc, HTTPException):
        return create_error_response(
            request=request,
            message=str(exc.detail),
            error_code="HTTP_ERROR",
            status_code=exc.status_code,
        )

    # Shouldn't reach here, but handle gracefully
    return create_error_response(
        request=request,
        message="An unexpected error occurred",
        error_code="INTERNAL_ERROR",
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
    )


async def generic_exception_handler(
    request: Request,
    exc: Exception,
) -> ORJSONResponse:
    """
    Handle unexpected exceptions as a catch-all.

    This handler catches any unhandled exceptions and returns a generic
    error response. In debug mode, it includes the exception details.

    Args:
        request: The incoming request
        exc: The unhandled exception

    Returns:
        Formatted error response
    """
    from server.config import settings

    # Log the full exception for debugging
    logger.exception(
        "Unhandled exception",
        exception_type=type(exc).__name__,
        exception_message=str(exc),
        path=str(request.url.path),
    )

    # Include details in debug mode only
    details = None
    if settings.DEBUG:
        details = {
            "exception_type": type(exc).__name__,
            "exception_message": str(exc),
        }

    return create_error_response(
        request=request,
        message="An internal server error occurred",
        error_code="INTERNAL_ERROR",
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        details=details,
    )


def register_exception_handlers(app: FastAPI) -> None:
    """
    Register all exception handlers with the FastAPI application.

    This function should be called during application startup to ensure
    all custom exceptions are properly handled.

    Args:
        app: The FastAPI application instance
    """
    from fastapi import HTTPException

    # Register handlers in order of specificity (most specific first)
    app.add_exception_handler(IMDRSException, imdrs_exception_handler)
    app.add_exception_handler(RequestValidationError, validation_exception_handler)
    app.add_exception_handler(HTTPException, http_exception_handler)
    app.add_exception_handler(Exception, generic_exception_handler)

    logger.info("Exception handlers registered")
