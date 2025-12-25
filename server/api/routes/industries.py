"""
IMDRS V2.0 Industries Routes

This module provides endpoints for industry sector management and analysis.

Endpoints:
- GET /industries: List industries with filtering
- POST /industries: Create new industry
- GET /industries/{id}: Get industry details
- PUT /industries/{id}: Update industry
- DELETE /industries/{id}: Delete industry
- GET /industries/{id}/skills: Get skills demanded in industry
- GET /industries/{id}/trends: Get industry demand trends
- GET /industries/compare: Compare multiple industries
"""

from typing import List, Optional

from fastapi import APIRouter, Depends, Query, status
import structlog

from server.api.middleware.auth import get_current_active_user, require_admin
from server.api.schemas.industry import (
    IndustryCreate,
    IndustryUpdate,
    IndustryResponse,
    IndustryFilter,
    IndustryDetailResponse,
    IndustrySkillDemand,
    IndustrySector,
    IndustryComparisonRequest,
)
from server.api.schemas.common import PaginatedResponse, MessageResponse
from server.api.schemas.user import UserResponse

logger = structlog.get_logger(__name__)

router = APIRouter()


@router.get(
    "",
    response_model=PaginatedResponse[IndustryResponse],
    summary="List Industries",
    description="Get a paginated list of industries with optional filtering",
    responses={
        200: {"description": "Industries retrieved successfully"},
    },
)
async def list_industries(
    page: int = Query(1, ge=1, description="Page number"),
    page_size: int = Query(20, ge=1, le=100, description="Items per page"),
    sector: Optional[IndustrySector] = Query(None, description="Filter by sector"),
    min_company_count: Optional[int] = Query(None, ge=0, description="Minimum company count"),
    search: Optional[str] = Query(None, description="Search in name and description"),
    sort_by: Optional[str] = Query("job_posting_count", description="Field to sort by"),
    sort_order: Optional[str] = Query("desc", description="Sort order"),
) -> PaginatedResponse[IndustryResponse]:
    """
    List industries with filtering and pagination.

    Args:
        page: Page number (1-indexed)
        page_size: Number of items per page
        sector: Optional sector filter
        min_company_count: Minimum number of companies
        search: Optional text search
        sort_by: Field to sort by
        sort_order: Sort direction

    Returns:
        Paginated list of industries
    """
    from server.api.services.industry_service import IndustryService

    industry_service = IndustryService()

    filters = IndustryFilter(
        sector=sector,
        min_company_count=min_company_count,
        search_query=search,
    )

    industries, total = await industry_service.list_industries(
        filters=filters,
        page=page,
        page_size=page_size,
        sort_by=sort_by,
        sort_order=sort_order,
    )

    return PaginatedResponse.create(
        items=industries,
        total=total,
        page=page,
        page_size=page_size,
    )


@router.post(
    "",
    response_model=IndustryResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create Industry",
    description="Add a new industry sector to the system",
    dependencies=[Depends(require_admin)],
    responses={
        201: {"description": "Industry created"},
        409: {"description": "Industry already exists"},
    },
)
async def create_industry(
    industry_data: IndustryCreate,
    current_user: UserResponse = Depends(get_current_active_user),
) -> IndustryResponse:
    """
    Create a new industry sector.

    Admin-only endpoint for adding industries to the taxonomy.

    Args:
        industry_data: Industry creation data
        current_user: The authenticated admin user

    Returns:
        The created industry
    """
    from server.api.services.industry_service import IndustryService
    from server.api.middleware.exception_handlers import DuplicateResourceException

    industry_service = IndustryService()

    existing = await industry_service.get_industry_by_name(industry_data.name)
    if existing:
        raise DuplicateResourceException(
            resource="Industry",
            field="name",
            value=industry_data.name,
        )

    industry = await industry_service.create_industry(industry_data)

    logger.info(
        "Industry created",
        industry_id=industry.id,
        industry_name=industry.name,
        created_by=current_user.id,
    )

    return industry


@router.get(
    "/sectors",
    response_model=List[dict],
    summary="List Industry Sectors",
    description="Get all available industry sectors with counts",
    responses={
        200: {"description": "Sectors retrieved"},
    },
)
async def list_industry_sectors() -> List[dict]:
    """
    Get all industry sectors with their industry counts.

    Returns:
        List of sectors with names and counts
    """
    from server.api.services.industry_service import IndustryService

    industry_service = IndustryService()
    sectors = await industry_service.get_sectors_with_counts()

    return sectors


@router.post(
    "/compare",
    response_model=dict,
    summary="Compare Industries",
    description="Compare skill demand across multiple industries",
    responses={
        200: {"description": "Comparison data retrieved"},
    },
)
async def compare_industries(
    comparison_request: IndustryComparisonRequest,
) -> dict:
    """
    Compare multiple industries side by side.

    Returns comparative analysis of skill demands, trends, and
    growth rates across the specified industries.

    Args:
        comparison_request: Industries and parameters for comparison

    Returns:
        Comparison data including skill demands
    """
    from server.api.services.industry_service import IndustryService

    industry_service = IndustryService()
    comparison = await industry_service.compare_industries(
        industry_ids=comparison_request.industry_ids,
        skill_ids=comparison_request.skill_ids,
        time_range_days=comparison_request.time_range_days,
    )

    return comparison


@router.get(
    "/{industry_id}",
    response_model=IndustryDetailResponse,
    summary="Get Industry Details",
    description="Get detailed information about a specific industry",
    responses={
        200: {"description": "Industry retrieved"},
        404: {"description": "Industry not found"},
    },
)
async def get_industry(
    industry_id: int,
) -> IndustryDetailResponse:
    """
    Get detailed information about an industry.

    Returns comprehensive data including top skills, companies,
    and trend information.

    Args:
        industry_id: The industry's ID

    Returns:
        Detailed industry information

    Raises:
        HTTPException 404: If industry not found
    """
    from server.api.services.industry_service import IndustryService
    from server.api.middleware.exception_handlers import NotFoundException

    industry_service = IndustryService()
    industry = await industry_service.get_industry_detail(industry_id)

    if not industry:
        raise NotFoundException(resource="Industry", identifier=industry_id)

    return industry


@router.put(
    "/{industry_id}",
    response_model=IndustryResponse,
    summary="Update Industry",
    description="Update an industry's information",
    dependencies=[Depends(require_admin)],
    responses={
        200: {"description": "Industry updated"},
        404: {"description": "Industry not found"},
    },
)
async def update_industry(
    industry_id: int,
    update_data: IndustryUpdate,
    current_user: UserResponse = Depends(get_current_active_user),
) -> IndustryResponse:
    """
    Update an industry's information.

    Admin-only endpoint for modifying industry details.

    Args:
        industry_id: The industry's ID
        update_data: Fields to update
        current_user: The authenticated admin user

    Returns:
        Updated industry
    """
    from server.api.services.industry_service import IndustryService
    from server.api.middleware.exception_handlers import NotFoundException

    industry_service = IndustryService()
    industry = await industry_service.update_industry(industry_id, update_data)

    if not industry:
        raise NotFoundException(resource="Industry", identifier=industry_id)

    logger.info(
        "Industry updated",
        industry_id=industry_id,
        updated_by=current_user.id,
    )

    return industry


@router.delete(
    "/{industry_id}",
    response_model=MessageResponse,
    summary="Delete Industry",
    description="Delete an industry from the system",
    dependencies=[Depends(require_admin)],
    responses={
        200: {"description": "Industry deleted"},
        404: {"description": "Industry not found"},
    },
)
async def delete_industry(
    industry_id: int,
    current_user: UserResponse = Depends(get_current_active_user),
) -> MessageResponse:
    """
    Delete an industry from the system.

    Admin-only endpoint. Soft delete that marks as inactive.

    Args:
        industry_id: The industry's ID
        current_user: The authenticated admin user

    Returns:
        Confirmation message
    """
    from server.api.services.industry_service import IndustryService
    from server.api.middleware.exception_handlers import NotFoundException

    industry_service = IndustryService()
    success = await industry_service.delete_industry(industry_id)

    if not success:
        raise NotFoundException(resource="Industry", identifier=industry_id)

    logger.info(
        "Industry deleted",
        industry_id=industry_id,
        deleted_by=current_user.id,
    )

    return MessageResponse(
        message=f"Industry {industry_id} deleted successfully",
        success=True,
    )


@router.get(
    "/{industry_id}/skills",
    response_model=List[IndustrySkillDemand],
    summary="Get Industry Skills",
    description="Get skills demanded in a specific industry",
    responses={
        200: {"description": "Skills retrieved"},
        404: {"description": "Industry not found"},
    },
)
async def get_industry_skills(
    industry_id: int,
    min_demand_score: Optional[float] = Query(None, ge=0, le=100, description="Minimum demand score"),
    limit: int = Query(50, ge=1, le=200, description="Maximum skills to return"),
    sort_by: str = Query("gap_score", description="Sort by (demand_score/gap_score/job_count)"),
) -> List[IndustrySkillDemand]:
    """
    Get skills demanded in a specific industry.

    Returns skills ranked by their demand or gap scores within
    the industry context.

    Args:
        industry_id: The industry's ID
        min_demand_score: Minimum demand score filter
        limit: Maximum number of skills
        sort_by: Sorting criterion

    Returns:
        List of skills with industry-specific demand metrics
    """
    from server.api.services.industry_service import IndustryService
    from server.api.middleware.exception_handlers import NotFoundException

    industry_service = IndustryService()

    # Verify industry exists
    industry = await industry_service.get_industry_by_id(industry_id)
    if not industry:
        raise NotFoundException(resource="Industry", identifier=industry_id)

    skills = await industry_service.get_industry_skills(
        industry_id=industry_id,
        min_demand_score=min_demand_score,
        limit=limit,
        sort_by=sort_by,
    )

    return skills


@router.get(
    "/{industry_id}/trends",
    response_model=List[dict],
    summary="Get Industry Trends",
    description="Get historical skill demand trends for an industry",
    responses={
        200: {"description": "Trends retrieved"},
        404: {"description": "Industry not found"},
    },
)
async def get_industry_trends(
    industry_id: int,
    skill_id: Optional[int] = Query(None, description="Filter to specific skill"),
    days: int = Query(365, ge=30, le=1825, description="Time range in days"),
    granularity: str = Query("week", description="Data granularity"),
) -> List[dict]:
    """
    Get historical demand trends for an industry.

    Returns time series data showing how skill demands have changed.

    Args:
        industry_id: The industry's ID
        skill_id: Optional skill filter
        days: Number of days of history
        granularity: Data point frequency

    Returns:
        List of trend data points
    """
    from server.api.services.industry_service import IndustryService
    from server.api.middleware.exception_handlers import NotFoundException

    industry_service = IndustryService()

    # Verify industry exists
    industry = await industry_service.get_industry_by_id(industry_id)
    if not industry:
        raise NotFoundException(resource="Industry", identifier=industry_id)

    trends = await industry_service.get_industry_trends(
        industry_id=industry_id,
        skill_id=skill_id,
        days=days,
        granularity=granularity,
    )

    return trends


@router.get(
    "/{industry_id}/companies",
    response_model=List[dict],
    summary="Get Industry Companies",
    description="Get top companies in an industry",
    responses={
        200: {"description": "Companies retrieved"},
        404: {"description": "Industry not found"},
    },
)
async def get_industry_companies(
    industry_id: int,
    limit: int = Query(20, ge=1, le=100, description="Maximum companies to return"),
    sort_by: str = Query("job_count", description="Sort by (job_count/name)"),
) -> List[dict]:
    """
    Get top companies in an industry.

    Returns companies ranked by their hiring activity.

    Args:
        industry_id: The industry's ID
        limit: Maximum number of companies
        sort_by: Sorting criterion

    Returns:
        List of companies with job counts
    """
    from server.api.services.industry_service import IndustryService
    from server.api.middleware.exception_handlers import NotFoundException

    industry_service = IndustryService()

    # Verify industry exists
    industry = await industry_service.get_industry_by_id(industry_id)
    if not industry:
        raise NotFoundException(resource="Industry", identifier=industry_id)

    companies = await industry_service.get_industry_companies(
        industry_id=industry_id,
        limit=limit,
        sort_by=sort_by,
    )

    return companies
