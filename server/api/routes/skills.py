"""
IMDRS V2.0 Skills Routes

This module provides endpoints for mathematical skill management and analysis.

Endpoints:
- GET /skills: List skills with filtering
- POST /skills: Create new skill
- GET /skills/{id}: Get skill details
- PUT /skills/{id}: Update skill
- DELETE /skills/{id}: Delete skill
- GET /skills/{id}/trends: Get skill demand trends
- GET /skills/{id}/gap-score: Get skill gap score
- GET /skills/compare: Compare multiple skills
- GET /skills/emerging: Get emerging skills
"""

from typing import List, Optional

from fastapi import APIRouter, Depends, Query, status
import structlog

from server.api.middleware.auth import get_current_user, get_current_active_user, require_admin
from server.api.middleware.rate_limiter import rate_limit
from server.api.schemas.skill import (
    SkillCreate,
    SkillUpdate,
    SkillResponse,
    SkillFilter,
    SkillWithGapScore,
    SkillCategory,
    SkillLevel,
    SkillTrend,
    SkillComparisonRequest,
    SkillRelationship,
)
from server.api.schemas.analytics import GapScoreResponse
from server.api.schemas.common import PaginatedResponse, MessageResponse
from server.api.schemas.user import UserResponse

logger = structlog.get_logger(__name__)

router = APIRouter()


@router.get(
    "",
    response_model=PaginatedResponse[SkillResponse],
    summary="List Skills",
    description="Get a paginated list of mathematical skills with optional filtering",
    responses={
        200: {"description": "Skills retrieved successfully"},
    },
)
async def list_skills(
    page: int = Query(1, ge=1, description="Page number"),
    page_size: int = Query(20, ge=1, le=100, description="Items per page"),
    category: Optional[SkillCategory] = Query(None, description="Filter by category"),
    level: Optional[SkillLevel] = Query(None, description="Filter by level"),
    min_demand_score: Optional[float] = Query(None, ge=0, le=100, description="Minimum demand score"),
    trend_direction: Optional[str] = Query(None, description="Filter by trend (rising/stable/declining)"),
    search: Optional[str] = Query(None, description="Search in name and description"),
    sort_by: Optional[str] = Query("demand_score", description="Field to sort by"),
    sort_order: Optional[str] = Query("desc", description="Sort order (asc/desc)"),
) -> PaginatedResponse[SkillResponse]:
    """
    List mathematical skills with filtering and pagination.

    Supports filtering by category, level, demand score, and trends.
    Default sorting is by demand score descending.

    Args:
        page: Page number (1-indexed)
        page_size: Number of items per page
        category: Optional category filter
        level: Optional level filter
        min_demand_score: Optional minimum demand score
        trend_direction: Optional trend filter
        search: Optional text search
        sort_by: Field to sort by
        sort_order: Sort direction

    Returns:
        Paginated list of skills
    """
    from server.api.services.skill_service import SkillService

    skill_service = SkillService()

    # Build filter object
    filters = SkillFilter(
        category=category,
        level=level,
        min_demand_score=min_demand_score,
        trend_direction=trend_direction,
        search_query=search,
    )

    skills, total = await skill_service.list_skills(
        filters=filters,
        page=page,
        page_size=page_size,
        sort_by=sort_by,
        sort_order=sort_order,
    )

    return PaginatedResponse.create(
        items=skills,
        total=total,
        page=page,
        page_size=page_size,
    )


@router.post(
    "",
    response_model=SkillResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create Skill",
    description="Add a new mathematical skill to the system",
    dependencies=[Depends(require_admin)],
    responses={
        201: {"description": "Skill created successfully"},
        409: {"description": "Skill with this name already exists"},
    },
)
async def create_skill(
    skill_data: SkillCreate,
    current_user: UserResponse = Depends(get_current_active_user),
) -> SkillResponse:
    """
    Create a new mathematical skill.

    Admin-only endpoint for adding new skills to the taxonomy.

    Args:
        skill_data: Skill creation data
        current_user: The authenticated admin user

    Returns:
        The created skill

    Raises:
        HTTPException 409: If skill name already exists
    """
    from server.api.services.skill_service import SkillService
    from server.api.middleware.exception_handlers import DuplicateResourceException

    skill_service = SkillService()

    # Check for existing skill with same name
    existing = await skill_service.get_skill_by_name(skill_data.name)
    if existing:
        raise DuplicateResourceException(
            resource="Skill",
            field="name",
            value=skill_data.name,
        )

    skill = await skill_service.create_skill(skill_data)

    logger.info(
        "Skill created",
        skill_id=skill.id,
        skill_name=skill.name,
        created_by=current_user.id,
    )

    return skill


@router.get(
    "/categories",
    response_model=List[dict],
    summary="List Skill Categories",
    description="Get all available skill categories with counts",
    responses={
        200: {"description": "Categories retrieved"},
    },
)
async def list_skill_categories() -> List[dict]:
    """
    Get all skill categories with their skill counts.

    Returns:
        List of categories with names and skill counts
    """
    from server.api.services.skill_service import SkillService

    skill_service = SkillService()
    categories = await skill_service.get_categories_with_counts()

    return categories


@router.get(
    "/emerging",
    response_model=List[SkillWithGapScore],
    summary="Get Emerging Skills",
    description="Get skills with rapidly growing demand",
    responses={
        200: {"description": "Emerging skills retrieved"},
    },
)
async def get_emerging_skills(
    industry_id: Optional[int] = Query(None, description="Filter by industry"),
    limit: int = Query(10, ge=1, le=50, description="Number of skills to return"),
    min_growth_rate: float = Query(10.0, description="Minimum growth rate percentage"),
) -> List[SkillWithGapScore]:
    """
    Get skills with rapidly increasing demand.

    Returns skills classified as "emerging" based on their demand
    growth rate over recent periods.

    Args:
        industry_id: Optional industry filter
        limit: Maximum number of skills to return
        min_growth_rate: Minimum growth rate to qualify as emerging

    Returns:
        List of emerging skills with gap scores
    """
    from server.api.services.skill_service import SkillService

    skill_service = SkillService()
    emerging_skills = await skill_service.get_emerging_skills(
        industry_id=industry_id,
        limit=limit,
        min_growth_rate=min_growth_rate,
    )

    return emerging_skills


@router.post(
    "/compare",
    response_model=dict,
    summary="Compare Skills",
    description="Compare demand and trends across multiple skills",
    responses={
        200: {"description": "Comparison data retrieved"},
    },
)
async def compare_skills(
    comparison_request: SkillComparisonRequest,
) -> dict:
    """
    Compare multiple skills side by side.

    Returns comparative analysis of demand scores, trends, and
    industry relevance for the specified skills.

    Args:
        comparison_request: Skills and parameters for comparison

    Returns:
        Comparison data including trends and relative scores
    """
    from server.api.services.skill_service import SkillService

    skill_service = SkillService()
    comparison = await skill_service.compare_skills(
        skill_ids=comparison_request.skill_ids,
        industry_id=comparison_request.industry_id,
        time_range_days=comparison_request.time_range_days,
    )

    return comparison


@router.get(
    "/{skill_id}",
    response_model=SkillResponse,
    summary="Get Skill Details",
    description="Get detailed information about a specific skill",
    responses={
        200: {"description": "Skill retrieved"},
        404: {"description": "Skill not found"},
    },
)
async def get_skill(
    skill_id: int,
) -> SkillResponse:
    """
    Get detailed information about a skill.

    Args:
        skill_id: The skill's ID

    Returns:
        Skill details including demand metrics

    Raises:
        HTTPException 404: If skill not found
    """
    from server.api.services.skill_service import SkillService
    from server.api.middleware.exception_handlers import NotFoundException

    skill_service = SkillService()
    skill = await skill_service.get_skill_by_id(skill_id)

    if not skill:
        raise NotFoundException(resource="Skill", identifier=skill_id)

    return skill


@router.put(
    "/{skill_id}",
    response_model=SkillResponse,
    summary="Update Skill",
    description="Update a skill's information",
    dependencies=[Depends(require_admin)],
    responses={
        200: {"description": "Skill updated"},
        404: {"description": "Skill not found"},
    },
)
async def update_skill(
    skill_id: int,
    update_data: SkillUpdate,
    current_user: UserResponse = Depends(get_current_active_user),
) -> SkillResponse:
    """
    Update a skill's information.

    Admin-only endpoint for modifying skill details.

    Args:
        skill_id: The skill's ID
        update_data: Fields to update
        current_user: The authenticated admin user

    Returns:
        Updated skill

    Raises:
        HTTPException 404: If skill not found
    """
    from server.api.services.skill_service import SkillService
    from server.api.middleware.exception_handlers import NotFoundException

    skill_service = SkillService()
    skill = await skill_service.update_skill(skill_id, update_data)

    if not skill:
        raise NotFoundException(resource="Skill", identifier=skill_id)

    logger.info(
        "Skill updated",
        skill_id=skill_id,
        updated_by=current_user.id,
    )

    return skill


@router.delete(
    "/{skill_id}",
    response_model=MessageResponse,
    summary="Delete Skill",
    description="Delete a skill from the system",
    dependencies=[Depends(require_admin)],
    responses={
        200: {"description": "Skill deleted"},
        404: {"description": "Skill not found"},
    },
)
async def delete_skill(
    skill_id: int,
    current_user: UserResponse = Depends(get_current_active_user),
) -> MessageResponse:
    """
    Delete a skill from the system.

    Admin-only endpoint. This is a soft delete that marks the skill
    as inactive rather than removing it entirely.

    Args:
        skill_id: The skill's ID
        current_user: The authenticated admin user

    Returns:
        Confirmation message

    Raises:
        HTTPException 404: If skill not found
    """
    from server.api.services.skill_service import SkillService
    from server.api.middleware.exception_handlers import NotFoundException

    skill_service = SkillService()
    success = await skill_service.delete_skill(skill_id)

    if not success:
        raise NotFoundException(resource="Skill", identifier=skill_id)

    logger.info(
        "Skill deleted",
        skill_id=skill_id,
        deleted_by=current_user.id,
    )

    return MessageResponse(
        message=f"Skill {skill_id} deleted successfully",
        success=True,
    )


@router.get(
    "/{skill_id}/trends",
    response_model=List[SkillTrend],
    summary="Get Skill Trends",
    description="Get historical demand trend data for a skill",
    responses={
        200: {"description": "Trend data retrieved"},
        404: {"description": "Skill not found"},
    },
)
async def get_skill_trends(
    skill_id: int,
    industry_id: Optional[int] = Query(None, description="Filter by industry"),
    days: int = Query(365, ge=30, le=1825, description="Time range in days"),
    granularity: str = Query("week", description="Data granularity (day/week/month)"),
) -> List[SkillTrend]:
    """
    Get historical demand trend data for a skill.

    Returns time series data showing how skill demand has changed
    over the specified period.

    Args:
        skill_id: The skill's ID
        industry_id: Optional industry filter
        days: Number of days of history
        granularity: Data point frequency

    Returns:
        List of trend data points

    Raises:
        HTTPException 404: If skill not found
    """
    from server.api.services.skill_service import SkillService
    from server.api.middleware.exception_handlers import NotFoundException

    skill_service = SkillService()

    # Verify skill exists
    skill = await skill_service.get_skill_by_id(skill_id)
    if not skill:
        raise NotFoundException(resource="Skill", identifier=skill_id)

    trends = await skill_service.get_skill_trends(
        skill_id=skill_id,
        industry_id=industry_id,
        days=days,
        granularity=granularity,
    )

    return trends


@router.get(
    "/{skill_id}/gap-score",
    response_model=GapScoreResponse,
    summary="Get Skill Gap Score",
    description="Calculate and return the demand-supply gap score for a skill",
    responses={
        200: {"description": "Gap score calculated"},
        404: {"description": "Skill not found"},
    },
)
async def get_skill_gap_score(
    skill_id: int,
    industry_id: Optional[int] = Query(None, description="Industry context for gap calculation"),
) -> GapScoreResponse:
    """
    Get the demand-supply gap score for a skill.

    Calculates the gap between industry demand and available supply
    (researchers, graduates) for the specified skill.

    Args:
        skill_id: The skill's ID
        industry_id: Optional industry for contextual scoring

    Returns:
        Gap score with calculation breakdown

    Raises:
        HTTPException 404: If skill not found
    """
    from server.api.services.analytics_service import AnalyticsService
    from server.api.middleware.exception_handlers import NotFoundException

    analytics_service = AnalyticsService()
    gap_score = await analytics_service.calculate_gap_score(
        skill_id=skill_id,
        industry_id=industry_id,
    )

    if not gap_score:
        raise NotFoundException(resource="Skill", identifier=skill_id)

    return gap_score


@router.get(
    "/{skill_id}/related",
    response_model=List[SkillRelationship],
    summary="Get Related Skills",
    description="Get skills related to the specified skill",
    responses={
        200: {"description": "Related skills retrieved"},
        404: {"description": "Skill not found"},
    },
)
async def get_related_skills(
    skill_id: int,
    relationship_type: Optional[str] = Query(None, description="Filter by relationship type"),
    limit: int = Query(10, ge=1, le=50, description="Maximum relationships to return"),
) -> List[SkillRelationship]:
    """
    Get skills related to the specified skill.

    Returns relationships from the knowledge graph including
    prerequisites, specializations, and related skills.

    Args:
        skill_id: The skill's ID
        relationship_type: Optional filter by relationship type
        limit: Maximum number of relationships

    Returns:
        List of skill relationships

    Raises:
        HTTPException 404: If skill not found
    """
    from server.api.services.skill_service import SkillService
    from server.api.middleware.exception_handlers import NotFoundException

    skill_service = SkillService()

    # Verify skill exists
    skill = await skill_service.get_skill_by_id(skill_id)
    if not skill:
        raise NotFoundException(resource="Skill", identifier=skill_id)

    relationships = await skill_service.get_related_skills(
        skill_id=skill_id,
        relationship_type=relationship_type,
        limit=limit,
    )

    return relationships
