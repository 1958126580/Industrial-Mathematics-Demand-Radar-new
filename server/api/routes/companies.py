"""
IMDRS V2.0 Companies Routes

This module provides endpoints for company management and analysis.

Endpoints:
- GET /companies: List companies with filtering
- GET /companies/{id}: Get company details
- GET /companies/{id}/skills: Get skills demanded by company
- GET /companies/{id}/jobs: Get job postings from company
"""

from typing import List, Optional

from fastapi import APIRouter, Query
import structlog

from server.api.schemas.common import PaginatedResponse
from server.api.middleware.exception_handlers import NotFoundException

logger = structlog.get_logger(__name__)

router = APIRouter()


@router.get(
    "",
    response_model=PaginatedResponse[dict],
    summary="List Companies",
    description="Get a paginated list of companies with optional filtering",
    responses={
        200: {"description": "Companies retrieved successfully"},
    },
)
async def list_companies(
    page: int = Query(1, ge=1, description="Page number"),
    page_size: int = Query(20, ge=1, le=100, description="Items per page"),
    industry_id: Optional[int] = Query(None, description="Filter by industry"),
    min_job_count: Optional[int] = Query(None, ge=0, description="Minimum job postings"),
    search: Optional[str] = Query(None, description="Search in company name"),
    sort_by: Optional[str] = Query("job_count", description="Field to sort by"),
    sort_order: Optional[str] = Query("desc", description="Sort order"),
) -> PaginatedResponse[dict]:
    """
    List companies with filtering and pagination.

    Args:
        page: Page number (1-indexed)
        page_size: Number of items per page
        industry_id: Optional industry filter
        min_job_count: Minimum number of job postings
        search: Optional text search
        sort_by: Field to sort by
        sort_order: Sort direction

    Returns:
        Paginated list of companies
    """
    from server.api.services.company_service import CompanyService

    company_service = CompanyService()

    companies, total = await company_service.list_companies(
        page=page,
        page_size=page_size,
        industry_id=industry_id,
        min_job_count=min_job_count,
        search=search,
        sort_by=sort_by,
        sort_order=sort_order,
    )

    return PaginatedResponse.create(
        items=companies,
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get(
    "/{company_id}",
    response_model=dict,
    summary="Get Company Details",
    description="Get detailed information about a specific company",
    responses={
        200: {"description": "Company retrieved"},
        404: {"description": "Company not found"},
    },
)
async def get_company(
    company_id: int,
) -> dict:
    """
    Get detailed information about a company.

    Returns company profile including industries, skill demands,
    and recent job postings.

    Args:
        company_id: The company's ID

    Returns:
        Company details

    Raises:
        HTTPException 404: If company not found
    """
    from server.api.services.company_service import CompanyService

    company_service = CompanyService()
    company = await company_service.get_company_detail(company_id)

    if not company:
        raise NotFoundException(resource="Company", identifier=company_id)

    return company


@router.get(
    "/{company_id}/skills",
    response_model=List[dict],
    summary="Get Company Skills",
    description="Get skills demanded by a company",
    responses={
        200: {"description": "Skills retrieved"},
        404: {"description": "Company not found"},
    },
)
async def get_company_skills(
    company_id: int,
    limit: int = Query(20, ge=1, le=100, description="Maximum skills to return"),
) -> List[dict]:
    """
    Get skills demanded by a company.

    Based on analysis of the company's job postings.

    Args:
        company_id: The company's ID
        limit: Maximum number of skills

    Returns:
        List of skills with demand metrics
    """
    from server.api.services.company_service import CompanyService

    company_service = CompanyService()

    # Verify company exists
    company = await company_service.get_company_by_id(company_id)
    if not company:
        raise NotFoundException(resource="Company", identifier=company_id)

    skills = await company_service.get_company_skills(company_id, limit)

    return skills


@router.get(
    "/{company_id}/jobs",
    response_model=PaginatedResponse[dict],
    summary="Get Company Jobs",
    description="Get job postings from a company",
    responses={
        200: {"description": "Jobs retrieved"},
        404: {"description": "Company not found"},
    },
)
async def get_company_jobs(
    company_id: int,
    page: int = Query(1, ge=1, description="Page number"),
    page_size: int = Query(10, ge=1, le=50, description="Items per page"),
    skill_id: Optional[int] = Query(None, description="Filter by required skill"),
) -> PaginatedResponse[dict]:
    """
    Get job postings from a company.

    Args:
        company_id: The company's ID
        page: Page number
        page_size: Items per page
        skill_id: Optional skill filter

    Returns:
        Paginated list of job postings
    """
    from server.api.services.company_service import CompanyService

    company_service = CompanyService()

    # Verify company exists
    company = await company_service.get_company_by_id(company_id)
    if not company:
        raise NotFoundException(resource="Company", identifier=company_id)

    jobs, total = await company_service.get_company_jobs(
        company_id=company_id,
        page=page,
        page_size=page_size,
        skill_id=skill_id,
    )

    return PaginatedResponse.create(
        items=jobs,
        total=total,
        page=page,
        page_size=page_size,
    )
