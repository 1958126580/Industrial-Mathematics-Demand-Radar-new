"""
IMDRS V2.0 Search Routes

This module provides full-text search endpoints using Elasticsearch.

Endpoints:
- GET /search: Global search across all entities
- GET /search/skills: Search skills
- GET /search/documents: Search documents
- GET /search/suggestions: Get search suggestions
"""

from typing import List, Optional

from fastapi import APIRouter, Query
import structlog

from server.api.schemas.common import PaginatedResponse

logger = structlog.get_logger(__name__)

router = APIRouter()


@router.get(
    "",
    response_model=dict,
    summary="Global Search",
    description="Search across all entity types",
    responses={
        200: {"description": "Search results retrieved"},
    },
)
async def global_search(
    q: str = Query(..., min_length=2, max_length=200, description="Search query"),
    types: Optional[List[str]] = Query(
        None,
        description="Entity types to search (skills, industries, companies, documents)",
    ),
    limit: int = Query(20, ge=1, le=100, description="Results per type"),
) -> dict:
    """
    Search across all entity types.

    Returns results grouped by entity type with relevance scores.

    Args:
        q: Search query string
        types: Optional list of entity types to search
        limit: Maximum results per type

    Returns:
        Search results grouped by entity type
    """
    from server.api.services.search_service import SearchService

    search_service = SearchService()

    results = await search_service.global_search(
        query=q,
        types=types or ["skills", "industries", "companies", "documents"],
        limit=limit,
    )

    logger.info("Global search", query=q, result_count=sum(len(v) for v in results.values()))

    return results


@router.get(
    "/skills",
    response_model=PaginatedResponse[dict],
    summary="Search Skills",
    description="Full-text search in skills",
    responses={
        200: {"description": "Skills retrieved"},
    },
)
async def search_skills(
    q: str = Query(..., min_length=2, max_length=200, description="Search query"),
    category: Optional[str] = Query(None, description="Filter by category"),
    page: int = Query(1, ge=1, description="Page number"),
    page_size: int = Query(20, ge=1, le=100, description="Items per page"),
    highlight: bool = Query(True, description="Include highlighted snippets"),
) -> PaginatedResponse[dict]:
    """
    Search skills with full-text search.

    Searches in skill names, descriptions, keywords, and aliases.

    Args:
        q: Search query
        category: Optional category filter
        page: Page number
        page_size: Items per page
        highlight: Include highlighted matches

    Returns:
        Paginated search results
    """
    from server.api.services.search_service import SearchService

    search_service = SearchService()

    skills, total = await search_service.search_skills(
        query=q,
        category=category,
        page=page,
        page_size=page_size,
        highlight=highlight,
    )

    return PaginatedResponse.create(
        items=skills,
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get(
    "/documents",
    response_model=PaginatedResponse[dict],
    summary="Search Documents",
    description="Full-text search in documents",
    responses={
        200: {"description": "Documents retrieved"},
    },
)
async def search_documents(
    q: str = Query(..., min_length=2, max_length=500, description="Search query"),
    document_type: Optional[str] = Query(None, description="Filter by document type"),
    source: Optional[str] = Query(None, description="Filter by source"),
    industry_id: Optional[int] = Query(None, description="Filter by industry"),
    skill_id: Optional[int] = Query(None, description="Filter by skill"),
    page: int = Query(1, ge=1, description="Page number"),
    page_size: int = Query(20, ge=1, le=100, description="Items per page"),
    highlight: bool = Query(True, description="Include highlighted snippets"),
) -> PaginatedResponse[dict]:
    """
    Search documents with full-text search.

    Searches in titles, content, and metadata with optional filtering.

    Args:
        q: Search query
        document_type: Filter by type (job_posting, paper, patent)
        source: Filter by data source
        industry_id: Filter by industry
        skill_id: Filter by extracted skill
        page: Page number
        page_size: Items per page
        highlight: Include highlighted matches

    Returns:
        Paginated search results
    """
    from server.api.services.search_service import SearchService

    search_service = SearchService()

    documents, total = await search_service.search_documents(
        query=q,
        document_type=document_type,
        source=source,
        industry_id=industry_id,
        skill_id=skill_id,
        page=page,
        page_size=page_size,
        highlight=highlight,
    )

    return PaginatedResponse.create(
        items=documents,
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get(
    "/suggestions",
    response_model=List[dict],
    summary="Get Search Suggestions",
    description="Get autocomplete suggestions for search",
    responses={
        200: {"description": "Suggestions retrieved"},
    },
)
async def get_suggestions(
    q: str = Query(..., min_length=1, max_length=100, description="Partial query"),
    types: Optional[List[str]] = Query(None, description="Entity types to suggest"),
    limit: int = Query(10, ge=1, le=20, description="Maximum suggestions"),
) -> List[dict]:
    """
    Get autocomplete suggestions for search.

    Provides suggestions as the user types, grouped by entity type.

    Args:
        q: Partial query string
        types: Entity types to include
        limit: Maximum suggestions

    Returns:
        List of suggestions with type and relevance
    """
    from server.api.services.search_service import SearchService

    search_service = SearchService()

    suggestions = await search_service.get_suggestions(
        query=q,
        types=types or ["skills", "industries", "companies"],
        limit=limit,
    )

    return suggestions


@router.get(
    "/advanced",
    response_model=dict,
    summary="Advanced Search",
    description="Advanced search with complex query syntax",
    responses={
        200: {"description": "Search results retrieved"},
    },
)
async def advanced_search(
    q: str = Query(..., description="Advanced query with operators"),
    page: int = Query(1, ge=1, description="Page number"),
    page_size: int = Query(20, ge=1, le=100, description="Items per page"),
) -> dict:
    """
    Advanced search with complex query syntax.

    Supports operators like AND, OR, NOT, quotes for exact match,
    and field-specific queries (skill:machine learning).

    Args:
        q: Advanced query string
        page: Page number
        page_size: Items per page

    Returns:
        Search results with query interpretation
    """
    from server.api.services.search_service import SearchService

    search_service = SearchService()

    results = await search_service.advanced_search(
        query=q,
        page=page,
        page_size=page_size,
    )

    return results
