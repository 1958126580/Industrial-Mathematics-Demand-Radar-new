"""
IMDRS V2.0 公司路由

本模块提供公司管理和分析的 endpoint。

Endpoints:
- GET /companies: 列出公司并支持筛选
- GET /companies/{id}: 获取公司详情
- GET /companies/{id}/skills: 获取公司需求的技能
- GET /companies/{id}/jobs: 获取公司的职位发布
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
    summary="列出公司",
    description="获取可选筛选的公司分页列表",
    responses={
        200: {"description": "公司检索成功"},
    },
)
async def list_companies(
    page: int = Query(1, ge=1, description="页码"),
    page_size: int = Query(20, ge=1, le=100, description="每页项数"),
    industry_id: Optional[int] = Query(None, description="按行业筛选"),
    min_job_count: Optional[int] = Query(None, ge=0, description="最小职位发布数"),
    search: Optional[str] = Query(None, description="在公司名称中搜索"),
    sort_by: Optional[str] = Query("job_count", description="排序字段"),
    sort_order: Optional[str] = Query("desc", description="排序顺序"),
) -> PaginatedResponse[dict]:
    """
    列出公司并支持筛选和分页。

    Args:
        page: 页码（从 1 开始）
        page_size: 每页项数
        industry_id: 可选的行业筛选
        min_job_count: 最小职位发布数
        search: 可选的文本搜索
        sort_by: 排序字段
        sort_order: 排序方向

    Returns:
        公司的分页列表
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
    summary="获取公司详情",
    description="获取特定公司的详细信息",
    responses={
        200: {"description": "公司已检索"},
        404: {"description": "公司未找到"},
    },
)
async def get_company(
    company_id: int,
) -> dict:
    """
    获取公司的详细信息。

    返回包括行业、技能需求和最近职位发布的公司资料。

    Args:
        company_id: 公司的 ID

    Returns:
        公司详情

    Raises:
        HTTPException 404: 如果公司未找到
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
    summary="获取公司技能",
    description="获取公司需求的技能",
    responses={
        200: {"description": "技能已检索"},
        404: {"description": "公司未找到"},
    },
)
async def get_company_skills(
    company_id: int,
    limit: int = Query(20, ge=1, le=100, description="返回的最大技能数"),
) -> List[dict]:
    """
    获取公司需求的技能。

    基于公司职位发布的分析。

    Args:
        company_id: 公司的 ID
        limit: 最大技能数

    Returns:
        包含需求指标的技能列表
    """
    from server.api.services.company_service import CompanyService

    company_service = CompanyService()

    # 验证公司是否存在
    company = await company_service.get_company_by_id(company_id)
    if not company:
        raise NotFoundException(resource="Company", identifier=company_id)

    skills = await company_service.get_company_skills(company_id, limit)

    return skills


@router.get(
    "/{company_id}/jobs",
    response_model=PaginatedResponse[dict],
    summary="获取公司职位",
    description="获取公司的职位发布",
    responses={
        200: {"description": "职位已检索"},
        404: {"description": "公司未找到"},
    },
)
async def get_company_jobs(
    company_id: int,
    page: int = Query(1, ge=1, description="页码"),
    page_size: int = Query(10, ge=1, le=50, description="每页项数"),
    skill_id: Optional[int] = Query(None, description="按要求技能筛选"),
) -> PaginatedResponse[dict]:
    """
    获取公司的职位发布。

    Args:
        company_id: 公司的 ID
        page: 页码
        page_size: 每页项数
        skill_id: 可选的技能筛选

    Returns:
        职位发布的分页列表
    """
    from server.api.services.company_service import CompanyService

    company_service = CompanyService()

    # 验证公司是否存在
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
