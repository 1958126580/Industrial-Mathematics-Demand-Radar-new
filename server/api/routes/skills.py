"""
IMDRS V2.0 技能路由

本模块提供数学技能管理和分析的 endpoint。

Endpoints:
- GET /skills: 列出技能并支持筛选
- POST /skills: 创建新技能
- GET /skills/{id}: 获取技能详情
- PUT /skills/{id}: 更新技能
- DELETE /skills/{id}: 删除技能
- GET /skills/{id}/trends: 获取技能需求趋势
- GET /skills/{id}/gap-score: 获取技能缺口评分
- GET /skills/compare: 比较多个技能
- GET /skills/emerging: 获取新兴技能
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
    summary="列出技能",
    description="获取可选筛选的数学技能分页列表",
    responses={
        200: {"description": "技能检索成功"},
    },
)
async def list_skills(
    page: int = Query(1, ge=1, description="页码"),
    page_size: int = Query(20, ge=1, le=100, description="每页项数"),
    category: Optional[SkillCategory] = Query(None, description="按类别筛选"),
    level: Optional[SkillLevel] = Query(None, description="按级别筛选"),
    min_demand_score: Optional[float] = Query(None, ge=0, le=100, description="最小需求评分"),
    trend_direction: Optional[str] = Query(None, description="按趋势筛选（上升/稳定/下降）"),
    search: Optional[str] = Query(None, description="在名称和描述中搜索"),
    sort_by: Optional[str] = Query("demand_score", description="排序字段"),
    sort_order: Optional[str] = Query("desc", description="排序顺序（升序/降序）"),
) -> PaginatedResponse[SkillResponse]:
    """
    列出数学技能并支持筛选和分页。

    支持按类别、级别、需求评分和趋势进行筛选。
    默认按需求评分降序排序。

    Args:
        page: 页码（从 1 开始）
        page_size: 每页项数
        category: 可选的类别筛选
        level: 可选的级别筛选
        min_demand_score: 可选的最小需求评分
        trend_direction: 可选的趋势筛选
        search: 可选的文本搜索
        sort_by: 排序字段
        sort_order: 排序方向

    Returns:
        技能的分页列表
    """
    from server.api.services.skill_service import SkillService

    skill_service = SkillService()

    # 构建筛选对象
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
    summary="创建技能",
    description="向系统添加新的数学技能",
    dependencies=[Depends(require_admin)],
    responses={
        201: {"description": "技能创建成功"},
        409: {"description": "该名称的技能已存在"},
    },
)
async def create_skill(
    skill_data: SkillCreate,
    current_user: UserResponse = Depends(get_current_active_user),
) -> SkillResponse:
    """
    创建新的数学技能。

    仅管理员的 endpoint，用于向分类法添加新技能。

    Args:
        skill_data: 技能创建数据
        current_user: 已认证的管理员用户

    Returns:
        已创建的技能

    Raises:
        HTTPException 409: 如果技能名称已存在
    """
    from server.api.services.skill_service import SkillService
    from server.api.middleware.exception_handlers import DuplicateResourceException

    skill_service = SkillService()

    # 检查同名技能是否已存在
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
    summary="列出技能类别",
    description="获取所有可用的技能类别及计数",
    responses={
        200: {"description": "类别已检索"},
    },
)
async def list_skill_categories() -> List[dict]:
    """
    获取所有技能类别及其技能计数。

    Returns:
        包含名称和技能计数的类别列表
    """
    from server.api.services.skill_service import SkillService

    skill_service = SkillService()
    categories = await skill_service.get_categories_with_counts()

    return categories


@router.get(
    "/emerging",
    response_model=List[SkillWithGapScore],
    summary="获取新兴技能",
    description="获取需求快速增长的技能",
    responses={
        200: {"description": "新兴技能已检索"},
    },
)
async def get_emerging_skills(
    industry_id: Optional[int] = Query(None, description="按行业筛选"),
    limit: int = Query(10, ge=1, le=50, description="返回的技能数量"),
    min_growth_rate: float = Query(10.0, description="最小增长率百分比"),
) -> List[SkillWithGapScore]:
    """
    获取需求快速增长的技能。

    根据最近时期的需求增长率，返回被归类为"新兴"的技能。

    Args:
        industry_id: 可选的行业筛选
        limit: 返回的最大技能数
        min_growth_rate: 符合新兴资格的最小增长率

    Returns:
        包含缺口评分的新兴技能列表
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
    summary="比较技能",
    description="比较多个技能的需求和趋势",
    responses={
        200: {"description": "比较数据已检索"},
    },
)
async def compare_skills(
    comparison_request: SkillComparisonRequest,
) -> dict:
    """
    并排比较多个技能。

    返回指定技能的需求评分、趋势和行业相关性的比较分析。

    Args:
        comparison_request: 用于比较的技能和参数

    Returns:
        包含趋势和相对评分的比较数据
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
    summary="获取技能详情",
    description="获取特定技能的详细信息",
    responses={
        200: {"description": "技能已检索"},
        404: {"description": "技能未找到"},
    },
)
async def get_skill(
    skill_id: int,
) -> SkillResponse:
    """
    获取技能的详细信息。

    Args:
        skill_id: 技能的 ID

    Returns:
        包括需求指标的技能详情

    Raises:
        HTTPException 404: 如果技能未找到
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
    summary="更新技能",
    description="更新技能的信息",
    dependencies=[Depends(require_admin)],
    responses={
        200: {"description": "技能已更新"},
        404: {"description": "技能未找到"},
    },
)
async def update_skill(
    skill_id: int,
    update_data: SkillUpdate,
    current_user: UserResponse = Depends(get_current_active_user),
) -> SkillResponse:
    """
    更新技能的信息。

    仅管理员的 endpoint，用于修改技能详情。

    Args:
        skill_id: 技能的 ID
        update_data: 要更新的字段
        current_user: 已认证的管理员用户

    Returns:
        更新后的技能

    Raises:
        HTTPException 404: 如果技能未找到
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
    summary="删除技能",
    description="从系统中删除技能",
    dependencies=[Depends(require_admin)],
    responses={
        200: {"description": "技能已删除"},
        404: {"description": "技能未找到"},
    },
)
async def delete_skill(
    skill_id: int,
    current_user: UserResponse = Depends(get_current_active_user),
) -> MessageResponse:
    """
    从系统中删除技能。

    仅管理员的 endpoint。这是软删除，将技能标记为非活动状态，
    而不是完全删除。

    Args:
        skill_id: 技能的 ID
        current_user: 已认证的管理员用户

    Returns:
        确认消息

    Raises:
        HTTPException 404: 如果技能未找到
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
    summary="获取技能趋势",
    description="获取技能的历史需求趋势数据",
    responses={
        200: {"description": "趋势数据已检索"},
        404: {"description": "技能未找到"},
    },
)
async def get_skill_trends(
    skill_id: int,
    industry_id: Optional[int] = Query(None, description="按行业筛选"),
    days: int = Query(365, ge=30, le=1825, description="时间范围（天数）"),
    granularity: str = Query("week", description="数据粒度（天/周/月）"),
) -> List[SkillTrend]:
    """
    获取技能的历史需求趋势数据。

    返回时间序列数据，显示技能需求在指定时期内的变化情况。

    Args:
        skill_id: 技能的 ID
        industry_id: 可选的行业筛选
        days: 历史天数
        granularity: 数据点频率

    Returns:
        趋势数据点列表

    Raises:
        HTTPException 404: 如果技能未找到
    """
    from server.api.services.skill_service import SkillService
    from server.api.middleware.exception_handlers import NotFoundException

    skill_service = SkillService()

    # 验证技能是否存在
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
    summary="获取技能缺口评分",
    description="计算并返回技能的需求-供给缺口评分",
    responses={
        200: {"description": "缺口评分已计算"},
        404: {"description": "技能未找到"},
    },
)
async def get_skill_gap_score(
    skill_id: int,
    industry_id: Optional[int] = Query(None, description="缺口计算的行业背景"),
) -> GapScoreResponse:
    """
    获取技能的需求-供给缺口评分。

    计算指定技能的行业需求与可用供给（研究人员、毕业生）之间的缺口。

    Args:
        skill_id: 技能的 ID
        industry_id: 可选的行业背景评分

    Returns:
        包含计算明细的缺口评分

    Raises:
        HTTPException 404: 如果技能未找到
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
    summary="获取相关技能",
    description="获取与指定技能相关的技能",
    responses={
        200: {"description": "相关技能已检索"},
        404: {"description": "技能未找到"},
    },
)
async def get_related_skills(
    skill_id: int,
    relationship_type: Optional[str] = Query(None, description="按关系类型筛选"),
    limit: int = Query(10, ge=1, le=50, description="返回的最大关系数"),
) -> List[SkillRelationship]:
    """
    获取与指定技能相关的技能。

    从知识图谱返回关系，包括先决条件、专业化和相关技能。

    Args:
        skill_id: 技能的 ID
        relationship_type: 可选的关系类型筛选
        limit: 最大关系数

    Returns:
        技能关系列表

    Raises:
        HTTPException 404: 如果技能未找到
    """
    from server.api.services.skill_service import SkillService
    from server.api.middleware.exception_handlers import NotFoundException

    skill_service = SkillService()

    # 验证技能是否存在
    skill = await skill_service.get_skill_by_id(skill_id)
    if not skill:
        raise NotFoundException(resource="Skill", identifier=skill_id)

    relationships = await skill_service.get_related_skills(
        skill_id=skill_id,
        relationship_type=relationship_type,
        limit=limit,
    )

    return relationships
