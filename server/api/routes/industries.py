"""
IMDRS V2.0 行业路由

本模块提供行业部门管理和分析的 endpoint。

Endpoints:
- GET /industries: 列出行业并支持筛选
- POST /industries: 创建新行业
- GET /industries/{id}: 获取行业详情
- PUT /industries/{id}: 更新行业
- DELETE /industries/{id}: 删除行业
- GET /industries/{id}/skills: 获取行业需求的技能
- GET /industries/{id}/trends: 获取行业需求趋势
- GET /industries/compare: 比较多个行业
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
    summary="列出行业",
    description="获取可选筛选的行业分页列表",
    responses={
        200: {"description": "行业检索成功"},
    },
)
async def list_industries(
    page: int = Query(1, ge=1, description="页码"),
    page_size: int = Query(20, ge=1, le=100, description="每页项数"),
    sector: Optional[IndustrySector] = Query(None, description="按部门筛选"),
    min_company_count: Optional[int] = Query(None, ge=0, description="最小公司数"),
    search: Optional[str] = Query(None, description="在名称和描述中搜索"),
    sort_by: Optional[str] = Query("job_posting_count", description="排序字段"),
    sort_order: Optional[str] = Query("desc", description="排序顺序"),
) -> PaginatedResponse[IndustryResponse]:
    """
    列出行业并支持筛选和分页。

    Args:
        page: 页码（从 1 开始）
        page_size: 每页项数
        sector: 可选的部门筛选
        min_company_count: 最小公司数
        search: 可选的文本搜索
        sort_by: 排序字段
        sort_order: 排序方向

    Returns:
        行业的分页列表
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
    summary="创建行业",
    description="向系统添加新的行业部门",
    dependencies=[Depends(require_admin)],
    responses={
        201: {"description": "行业已创建"},
        409: {"description": "行业已存在"},
    },
)
async def create_industry(
    industry_data: IndustryCreate,
    current_user: UserResponse = Depends(get_current_active_user),
) -> IndustryResponse:
    """
    创建新的行业部门。

    仅管理员的 endpoint，用于向分类法添加行业。

    Args:
        industry_data: 行业创建数据
        current_user: 已认证的管理员用户

    Returns:
        已创建的行业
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
    summary="列出行业部门",
    description="获取所有可用的行业部门及计数",
    responses={
        200: {"description": "部门已检索"},
    },
)
async def list_industry_sectors() -> List[dict]:
    """
    获取所有行业部门及其行业计数。

    Returns:
        包含名称和计数的部门列表
    """
    from server.api.services.industry_service import IndustryService

    industry_service = IndustryService()
    sectors = await industry_service.get_sectors_with_counts()

    return sectors


@router.post(
    "/compare",
    response_model=dict,
    summary="比较行业",
    description="比较多个行业的技能需求",
    responses={
        200: {"description": "比较数据已检索"},
    },
)
async def compare_industries(
    comparison_request: IndustryComparisonRequest,
) -> dict:
    """
    并排比较多个行业。

    返回指定行业的技能需求、趋势和增长率的比较分析。

    Args:
        comparison_request: 用于比较的行业和参数

    Returns:
        包含技能需求的比较数据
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
    summary="获取行业详情",
    description="获取特定行业的详细信息",
    responses={
        200: {"description": "行业已检索"},
        404: {"description": "行业未找到"},
    },
)
async def get_industry(
    industry_id: int,
) -> IndustryDetailResponse:
    """
    获取行业的详细信息。

    返回包括顶级技能、公司和趋势信息的综合数据。

    Args:
        industry_id: 行业的 ID

    Returns:
        详细的行业信息

    Raises:
        HTTPException 404: 如果行业未找到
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
    summary="更新行业",
    description="更新行业的信息",
    dependencies=[Depends(require_admin)],
    responses={
        200: {"description": "行业已更新"},
        404: {"description": "行业未找到"},
    },
)
async def update_industry(
    industry_id: int,
    update_data: IndustryUpdate,
    current_user: UserResponse = Depends(get_current_active_user),
) -> IndustryResponse:
    """
    更新行业的信息。

    仅管理员的 endpoint，用于修改行业详情。

    Args:
        industry_id: 行业的 ID
        update_data: 要更新的字段
        current_user: 已认证的管理员用户

    Returns:
        更新后的行业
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
    summary="删除行业",
    description="从系统中删除行业",
    dependencies=[Depends(require_admin)],
    responses={
        200: {"description": "行业已删除"},
        404: {"description": "行业未找到"},
    },
)
async def delete_industry(
    industry_id: int,
    current_user: UserResponse = Depends(get_current_active_user),
) -> MessageResponse:
    """
    从系统中删除行业。

    仅管理员的 endpoint。软删除，标记为非活动状态。

    Args:
        industry_id: 行业的 ID
        current_user: 已认证的管理员用户

    Returns:
        确认消息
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
    summary="获取行业技能",
    description="获取特定行业需求的技能",
    responses={
        200: {"description": "技能已检索"},
        404: {"description": "行业未找到"},
    },
)
async def get_industry_skills(
    industry_id: int,
    min_demand_score: Optional[float] = Query(None, ge=0, le=100, description="最小需求评分"),
    limit: int = Query(50, ge=1, le=200, description="返回的最大技能数"),
    sort_by: str = Query("gap_score", description="排序依据（demand_score/gap_score/job_count）"),
) -> List[IndustrySkillDemand]:
    """
    获取特定行业需求的技能。

    返回按需求或缺口评分在行业背景下排名的技能。

    Args:
        industry_id: 行业的 ID
        min_demand_score: 最小需求评分筛选
        limit: 最大技能数
        sort_by: 排序标准

    Returns:
        包含行业特定需求指标的技能列表
    """
    from server.api.services.industry_service import IndustryService
    from server.api.middleware.exception_handlers import NotFoundException

    industry_service = IndustryService()

    # 验证行业是否存在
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
    summary="获取行业趋势",
    description="获取行业的历史技能需求趋势",
    responses={
        200: {"description": "趋势已检索"},
        404: {"description": "行业未找到"},
    },
)
async def get_industry_trends(
    industry_id: int,
    skill_id: Optional[int] = Query(None, description="筛选特定技能"),
    days: int = Query(365, ge=30, le=1825, description="时间范围（天数）"),
    granularity: str = Query("week", description="数据粒度"),
) -> List[dict]:
    """
    获取行业的历史需求趋势。

    返回时间序列数据，显示技能需求的变化情况。

    Args:
        industry_id: 行业的 ID
        skill_id: 可选的技能筛选
        days: 历史天数
        granularity: 数据点频率

    Returns:
        趋势数据点列表
    """
    from server.api.services.industry_service import IndustryService
    from server.api.middleware.exception_handlers import NotFoundException

    industry_service = IndustryService()

    # 验证行业是否存在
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
    summary="获取行业公司",
    description="获取行业中的顶级公司",
    responses={
        200: {"description": "公司已检索"},
        404: {"description": "行业未找到"},
    },
)
async def get_industry_companies(
    industry_id: int,
    limit: int = Query(20, ge=1, le=100, description="返回的最大公司数"),
    sort_by: str = Query("job_count", description="排序依据（job_count/name）"),
) -> List[dict]:
    """
    获取行业中的顶级公司。

    返回按招聘活动排名的公司。

    Args:
        industry_id: 行业的 ID
        limit: 最大公司数
        sort_by: 排序标准

    Returns:
        包含职位数的公司列表
    """
    from server.api.services.industry_service import IndustryService
    from server.api.middleware.exception_handlers import NotFoundException

    industry_service = IndustryService()

    # 验证行业是否存在
    industry = await industry_service.get_industry_by_id(industry_id)
    if not industry:
        raise NotFoundException(resource="Industry", identifier=industry_id)

    companies = await industry_service.get_industry_companies(
        industry_id=industry_id,
        limit=limit,
        sort_by=sort_by,
    )

    return companies
