"""
IMDRS V2.0 搜索路由

本模块使用 Elasticsearch 提供全文搜索 endpoint。

Endpoints:
- GET /search: 跨所有实体的全局搜索
- GET /search/skills: 搜索技能
- GET /search/documents: 搜索文档
- GET /search/suggestions: 获取搜索建议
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
    summary="全局搜索",
    description="跨所有实体类型搜索",
    responses={
        200: {"description": "搜索结果已检索"},
    },
)
async def global_search(
    q: str = Query(..., min_length=2, max_length=200, description="搜索查询"),
    types: Optional[List[str]] = Query(
        None,
        description="要搜索的实体类型（skills、industries、companies、documents）",
    ),
    limit: int = Query(20, ge=1, le=100, description="每种类型的结果数"),
) -> dict:
    """
    跨所有实体类型搜索。

    返回按实体类型分组并带有相关性评分的结果。

    Args:
        q: 搜索查询字符串
        types: 可选的要搜索的实体类型列表
        limit: 每种类型的最大结果数

    Returns:
        按实体类型分组的搜索结果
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
    summary="搜索技能",
    description="在技能中进行全文搜索",
    responses={
        200: {"description": "技能已检索"},
    },
)
async def search_skills(
    q: str = Query(..., min_length=2, max_length=200, description="搜索查询"),
    category: Optional[str] = Query(None, description="按类别筛选"),
    page: int = Query(1, ge=1, description="页码"),
    page_size: int = Query(20, ge=1, le=100, description="每页项数"),
    highlight: bool = Query(True, description="包含高亮片段"),
) -> PaginatedResponse[dict]:
    """
    使用全文搜索搜索技能。

    在技能名称、描述、关键词和别名中搜索。

    Args:
        q: 搜索查询
        category: 可选的类别筛选
        page: 页码
        page_size: 每页项数
        highlight: 包含高亮匹配

    Returns:
        分页的搜索结果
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
    summary="搜索文档",
    description="在文档中进行全文搜索",
    responses={
        200: {"description": "文档已检索"},
    },
)
async def search_documents(
    q: str = Query(..., min_length=2, max_length=500, description="搜索查询"),
    document_type: Optional[str] = Query(None, description="按文档类型筛选"),
    source: Optional[str] = Query(None, description="按来源筛选"),
    industry_id: Optional[int] = Query(None, description="按行业筛选"),
    skill_id: Optional[int] = Query(None, description="按技能筛选"),
    page: int = Query(1, ge=1, description="页码"),
    page_size: int = Query(20, ge=1, le=100, description="每页项数"),
    highlight: bool = Query(True, description="包含高亮片段"),
) -> PaginatedResponse[dict]:
    """
    使用全文搜索搜索文档。

    在标题、内容和元数据中搜索，并支持可选筛选。

    Args:
        q: 搜索查询
        document_type: 按类型筛选（job_posting、paper、patent）
        source: 按数据源筛选
        industry_id: 按行业筛选
        skill_id: 按提取技能筛选
        page: 页码
        page_size: 每页项数
        highlight: 包含高亮匹配

    Returns:
        分页的搜索结果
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
    summary="获取搜索建议",
    description="获取搜索的自动完成建议",
    responses={
        200: {"description": "建议已检索"},
    },
)
async def get_suggestions(
    q: str = Query(..., min_length=1, max_length=100, description="部分查询"),
    types: Optional[List[str]] = Query(None, description="要建议的实体类型"),
    limit: int = Query(10, ge=1, le=20, description="最大建议数"),
) -> List[dict]:
    """
    获取搜索的自动完成建议。

    在用户输入时提供建议，按实体类型分组。

    Args:
        q: 部分查询字符串
        types: 要包含的实体类型
        limit: 最大建议数

    Returns:
        包含类型和相关性的建议列表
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
    summary="高级搜索",
    description="使用复杂查询语法的高级搜索",
    responses={
        200: {"description": "搜索结果已检索"},
    },
)
async def advanced_search(
    q: str = Query(..., description="带有运算符的高级查询"),
    page: int = Query(1, ge=1, description="页码"),
    page_size: int = Query(20, ge=1, le=100, description="每页项数"),
) -> dict:
    """
    使用复杂查询语法的高级搜索。

    支持运算符如 AND、OR、NOT、引号进行精确匹配，
    以及字段特定查询（skill:machine learning）。

    Args:
        q: 高级查询字符串
        page: 页码
        page_size: 每页项数

    Returns:
        包含查询解释的搜索结果
    """
    from server.api.services.search_service import SearchService

    search_service = SearchService()

    results = await search_service.advanced_search(
        query=q,
        page=page,
        page_size=page_size,
    )

    return results
