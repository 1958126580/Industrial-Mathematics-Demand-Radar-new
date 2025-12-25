"""
IMDRS V2.0 Common Schemas

This module defines common Pydantic models used across multiple API endpoints:
- Pagination parameters and responses
- Sorting parameters
- Health check responses
- Generic wrapper models

These schemas ensure consistent behavior for common patterns throughout the API.
"""

from datetime import datetime
from typing import Any, Generic, List, Optional, TypeVar

from pydantic import BaseModel, Field, field_validator


# Generic type variable for paginated responses
T = TypeVar("T")


class PaginationParams(BaseModel):
    """
    Pagination query parameters.

    Used to control pagination in list endpoints via query parameters.

    Attributes:
        page: Current page number (1-indexed)
        page_size: Number of items per page
        offset: Calculated offset for database queries (read-only)
    """

    page: int = Field(
        default=1,
        ge=1,
        description="Page number (1-indexed)",
        examples=[1],
    )
    page_size: int = Field(
        default=20,
        ge=1,
        le=100,
        description="Number of items per page (max 100)",
        examples=[20],
    )

    @property
    def offset(self) -> int:
        """Calculate the offset for database queries."""
        return (self.page - 1) * self.page_size

    @property
    def limit(self) -> int:
        """Alias for page_size for database queries."""
        return self.page_size


class SortParams(BaseModel):
    """
    Sorting query parameters.

    Used to control sorting in list endpoints via query parameters.

    Attributes:
        sort_by: Field name to sort by
        sort_order: Sort direction (asc or desc)
    """

    sort_by: Optional[str] = Field(
        default=None,
        description="Field to sort by",
        examples=["created_at", "name"],
    )
    sort_order: str = Field(
        default="desc",
        pattern="^(asc|desc)$",
        description="Sort order (asc or desc)",
        examples=["desc"],
    )

    @field_validator("sort_order")
    @classmethod
    def validate_sort_order(cls, v: str) -> str:
        """Ensure sort order is lowercase."""
        return v.lower()


class PaginatedResponse(BaseModel, Generic[T]):
    """
    Generic paginated response wrapper.

    Wraps a list of items with pagination metadata for list endpoints.

    Type Parameters:
        T: The type of items in the response

    Attributes:
        items: List of response items
        total: Total number of items (across all pages)
        page: Current page number
        page_size: Number of items per page
        total_pages: Total number of pages
        has_next: Whether there are more pages after this one
        has_prev: Whether there are pages before this one
    """

    items: List[T] = Field(
        description="List of items for the current page",
    )
    total: int = Field(
        ge=0,
        description="Total number of items across all pages",
        examples=[100],
    )
    page: int = Field(
        ge=1,
        description="Current page number",
        examples=[1],
    )
    page_size: int = Field(
        ge=1,
        description="Number of items per page",
        examples=[20],
    )
    total_pages: int = Field(
        ge=0,
        description="Total number of pages",
        examples=[5],
    )
    has_next: bool = Field(
        description="Whether there are more pages",
        examples=[True],
    )
    has_prev: bool = Field(
        description="Whether there are previous pages",
        examples=[False],
    )

    @classmethod
    def create(
        cls,
        items: List[T],
        total: int,
        page: int,
        page_size: int,
    ) -> "PaginatedResponse[T]":
        """
        Factory method to create a paginated response.

        Automatically calculates pagination metadata from the provided values.

        Args:
            items: List of items for the current page
            total: Total number of items
            page: Current page number
            page_size: Items per page

        Returns:
            PaginatedResponse with calculated metadata
        """
        total_pages = (total + page_size - 1) // page_size if total > 0 else 0

        return cls(
            items=items,
            total=total,
            page=page,
            page_size=page_size,
            total_pages=total_pages,
            has_next=page < total_pages,
            has_prev=page > 1,
        )

    class Config:
        json_schema_extra = {
            "example": {
                "items": [],
                "total": 100,
                "page": 1,
                "page_size": 20,
                "total_pages": 5,
                "has_next": True,
                "has_prev": False,
            }
        }


class HealthResponse(BaseModel):
    """
    Health check endpoint response.

    Provides information about the service health and its dependencies.

    Attributes:
        status: Overall health status
        timestamp: Time of the health check
        version: Application version
        services: Health status of individual services
    """

    status: str = Field(
        description="Overall health status",
        examples=["healthy", "degraded", "unhealthy"],
    )
    timestamp: datetime = Field(
        description="Time of the health check",
    )
    version: str = Field(
        description="Application version",
        examples=["2.0.0"],
    )
    services: dict[str, dict[str, Any]] = Field(
        description="Health status of individual services",
        examples=[
            {
                "database": {"status": "healthy", "latency_ms": 5},
                "redis": {"status": "healthy", "latency_ms": 1},
                "elasticsearch": {"status": "degraded", "error": "High latency"},
            }
        ],
    )

    class Config:
        json_schema_extra = {
            "example": {
                "status": "healthy",
                "timestamp": "2024-01-01T00:00:00Z",
                "version": "2.0.0",
                "services": {
                    "database": {"status": "healthy", "latency_ms": 5},
                    "redis": {"status": "healthy", "latency_ms": 1},
                    "elasticsearch": {"status": "healthy", "latency_ms": 10},
                },
            }
        }


class MessageResponse(BaseModel):
    """
    Simple message response for operations that don't return data.

    Used for delete operations, status updates, etc.

    Attributes:
        message: Human-readable status message
        success: Whether the operation was successful
    """

    message: str = Field(
        description="Status message",
        examples=["Resource deleted successfully"],
    )
    success: bool = Field(
        default=True,
        description="Whether the operation was successful",
    )

    class Config:
        json_schema_extra = {
            "example": {
                "message": "Resource deleted successfully",
                "success": True,
            }
        }


class BulkOperationResponse(BaseModel):
    """
    Response for bulk operations (create, update, delete many).

    Provides summary of successful and failed operations.

    Attributes:
        total_requested: Total number of items requested
        successful: Number of successful operations
        failed: Number of failed operations
        errors: List of error details for failed items
    """

    total_requested: int = Field(
        description="Total number of items in the request",
        examples=[10],
    )
    successful: int = Field(
        description="Number of successful operations",
        examples=[8],
    )
    failed: int = Field(
        description="Number of failed operations",
        examples=[2],
    )
    errors: Optional[List[dict[str, Any]]] = Field(
        default=None,
        description="Error details for failed items",
        examples=[[{"index": 3, "error": "Duplicate entry"}]],
    )

    class Config:
        json_schema_extra = {
            "example": {
                "total_requested": 10,
                "successful": 8,
                "failed": 2,
                "errors": [
                    {"index": 3, "error": "Duplicate entry"},
                    {"index": 7, "error": "Invalid data"},
                ],
            }
        }


class DateRangeFilter(BaseModel):
    """
    Date range filter for temporal queries.

    Used to filter results within a specific time period.

    Attributes:
        start_date: Start of the date range (inclusive)
        end_date: End of the date range (inclusive)
    """

    start_date: Optional[datetime] = Field(
        default=None,
        description="Start date for filtering (inclusive)",
    )
    end_date: Optional[datetime] = Field(
        default=None,
        description="End date for filtering (inclusive)",
    )

    @field_validator("end_date")
    @classmethod
    def validate_date_range(cls, v: Optional[datetime], info) -> Optional[datetime]:
        """Ensure end_date is after start_date."""
        if v is not None and info.data.get("start_date") is not None:
            if v < info.data["start_date"]:
                raise ValueError("end_date must be after start_date")
        return v


class SearchQuery(BaseModel):
    """
    Full-text search query parameters.

    Used for search endpoints with advanced filtering options.

    Attributes:
        query: The search query string
        fields: Specific fields to search in
        fuzzy: Enable fuzzy matching for typo tolerance
        highlight: Include highlighted snippets in results
    """

    query: str = Field(
        min_length=1,
        max_length=500,
        description="Search query string",
        examples=["machine learning optimization"],
    )
    fields: Optional[List[str]] = Field(
        default=None,
        description="Specific fields to search in",
        examples=[["title", "description"]],
    )
    fuzzy: bool = Field(
        default=True,
        description="Enable fuzzy matching for typo tolerance",
    )
    highlight: bool = Field(
        default=True,
        description="Include highlighted snippets in results",
    )


class IDList(BaseModel):
    """
    List of IDs for bulk operations.

    Used for batch delete, batch update, etc.

    Attributes:
        ids: List of resource IDs
    """

    ids: List[int] = Field(
        min_length=1,
        max_length=100,
        description="List of resource IDs (max 100)",
        examples=[[1, 2, 3, 4, 5]],
    )
