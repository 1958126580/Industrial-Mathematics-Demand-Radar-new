"""
IMDRS V2.0 分析路由

本模块提供分析和预测的 endpoint。

Endpoints:
- GET /analytics/gap-scores: 获取技能的缺口评分
- GET /analytics/trends: 获取需求趋势
- POST /analytics/forecast: 生成需求预测
- GET /analytics/radar: 获取雷达视图数据
- GET /analytics/summary: 获取分析摘要
"""

from typing import List, Optional

from fastapi import APIRouter, Depends, Query
import structlog

from server.api.middleware.auth import get_current_user, get_optional_user
from server.api.schemas.analytics import (
    GapScoreResponse,
    TrendDataPoint,
    ForecastResponse,
    DemandSupplyAnalysis,
    RadarViewData,
    AnalyticsRequest,
)
from server.api.schemas.user import UserResponse

logger = structlog.get_logger(__name__)

router = APIRouter()


@router.get(
    "/gap-scores",
    response_model=List[GapScoreResponse],
    summary="获取缺口评分",
    description="获取技能的需求-供给缺口评分",
    responses={
        200: {"description": "缺口评分已检索"},
    },
)
async def get_gap_scores(
    skill_ids: Optional[List[int]] = Query(None, description="要分析的特定技能"),
    industry_id: Optional[int] = Query(None, description="行业背景"),
    min_score: Optional[float] = Query(None, ge=0, le=100, description="最小缺口评分"),
    limit: int = Query(20, ge=1, le=100, description="最大结果数"),
    sort_by: str = Query("gap_score", description="排序依据（gap_score/demand_volume）"),
) -> List[GapScoreResponse]:
    """
    获取技能的需求-供给缺口评分。

    计算并返回包含计算组成部分完整明细的缺口评分。

    Args:
        skill_ids: 可选的特定技能列表
        industry_id: 可选的行业背景
        min_score: 最小缺口评分筛选
        limit: 最大结果数
        sort_by: 排序标准

    Returns:
        包含明细的缺口评分列表
    """
    from server.api.services.analytics_service import AnalyticsService

    analytics_service = AnalyticsService()

    gap_scores = await analytics_service.get_gap_scores(
        skill_ids=skill_ids,
        industry_id=industry_id,
        min_score=min_score,
        limit=limit,
        sort_by=sort_by,
    )

    return gap_scores


@router.get(
    "/trends",
    response_model=List[TrendDataPoint],
    summary="获取需求趋势",
    description="获取历史需求趋势数据",
    responses={
        200: {"description": "趋势已检索"},
    },
)
async def get_trends(
    skill_id: Optional[int] = Query(None, description="要分析的技能"),
    industry_id: Optional[int] = Query(None, description="要分析的行业"),
    metric: str = Query("demand_score", description="要跟踪的指标"),
    days: int = Query(365, ge=30, le=1825, description="时间范围（天数）"),
    granularity: str = Query("week", description="数据粒度（天/周/月）"),
) -> List[TrendDataPoint]:
    """
    获取历史需求趋势数据。

    返回指定指标和筛选条件的时间序列数据。

    Args:
        skill_id: 可选的技能筛选
        industry_id: 可选的行业筛选
        metric: 要跟踪的指标（demand_score、job_count 等）
        days: 时间范围（天数）
        granularity: 数据点频率

    Returns:
        趋势数据点列表
    """
    from server.api.services.analytics_service import AnalyticsService

    analytics_service = AnalyticsService()

    trends = await analytics_service.get_trends(
        skill_id=skill_id,
        industry_id=industry_id,
        metric=metric,
        days=days,
        granularity=granularity,
    )

    return trends


@router.post(
    "/forecast",
    response_model=ForecastResponse,
    summary="生成预测",
    description="生成技能-行业对的需求预测",
    responses={
        200: {"description": "预测已生成"},
    },
)
async def generate_forecast(
    skill_id: int = Query(..., description="要预测的技能"),
    industry_id: Optional[int] = Query(None, description="行业背景"),
    forecast_days: int = Query(90, ge=30, le=365, description="预测期限"),
    model: str = Query("prophet", description="预测模型（prophet/lstm/arima）"),
) -> ForecastResponse:
    """
    生成技能的需求预测。

    使用时间序列预测来预测未来需求。

    Args:
        skill_id: 要预测的技能
        industry_id: 可选的行业背景
        forecast_days: 预测天数
        model: 要使用的预测模型

    Returns:
        包含预测和置信区间的预测结果
    """
    from server.api.services.analytics_service import AnalyticsService

    analytics_service = AnalyticsService()

    forecast = await analytics_service.generate_forecast(
        skill_id=skill_id,
        industry_id=industry_id,
        forecast_days=forecast_days,
        model=model,
    )

    logger.info(
        "Forecast generated",
        skill_id=skill_id,
        industry_id=industry_id,
        model=model,
    )

    return forecast


@router.get(
    "/analysis",
    response_model=DemandSupplyAnalysis,
    summary="获取需求-供给分析",
    description="获取技能-行业对的综合分析",
    responses={
        200: {"description": "分析已检索"},
    },
)
async def get_analysis(
    skill_id: int = Query(..., description="要分析的技能"),
    industry_id: Optional[int] = Query(None, description="行业背景"),
    include_forecast: bool = Query(True, description="包含预测"),
    include_related: bool = Query(True, description="包含相关实体"),
) -> DemandSupplyAnalysis:
    """
    获取综合的需求-供给分析。

    结合当前指标、历史趋势和预测，提供完整的全貌。

    Args:
        skill_id: 要分析的技能
        industry_id: 可选的行业背景
        include_forecast: 是否包含预测
        include_related: 是否包含相关实体

    Returns:
        完整的需求-供给分析
    """
    from server.api.services.analytics_service import AnalyticsService

    analytics_service = AnalyticsService()

    analysis = await analytics_service.get_demand_supply_analysis(
        skill_id=skill_id,
        industry_id=industry_id,
        include_forecast=include_forecast,
        include_related=include_related,
    )

    return analysis


@router.get(
    "/radar",
    response_model=RadarViewData,
    summary="获取雷达视图数据",
    description="获取雷达图可视化的数据",
    responses={
        200: {"description": "雷达数据已检索"},
    },
)
async def get_radar_data(
    industry_id: int = Query(..., description="雷达的中心行业"),
    skill_category: Optional[str] = Query(None, description="按技能类别筛选"),
    min_gap_score: Optional[float] = Query(None, ge=0, le=100, description="最小缺口评分"),
    limit: int = Query(50, ge=10, le=200, description="最大技能数"),
) -> RadarViewData:
    """
    获取雷达图可视化的数据。

    返回为交互式雷达视图定位的技能，带有缺口评分和温度指标。

    Args:
        industry_id: 雷达的中心行业
        skill_category: 可选的类别筛选
        min_gap_score: 要包含的最小缺口评分
        limit: 最大技能数

    Returns:
        包含定位技能的雷达视图数据
    """
    from server.api.services.analytics_service import AnalyticsService

    analytics_service = AnalyticsService()

    radar_data = await analytics_service.get_radar_view_data(
        industry_id=industry_id,
        skill_category=skill_category,
        min_gap_score=min_gap_score,
        limit=limit,
    )

    return radar_data


@router.get(
    "/summary",
    response_model=dict,
    summary="获取分析摘要",
    description="获取高层分析摘要和 KPI",
    responses={
        200: {"description": "摘要已检索"},
    },
)
async def get_analytics_summary(
    current_user: Optional[UserResponse] = Depends(get_optional_user),
) -> dict:
    """
    获取高层分析摘要。

    返回仪表板的 KPI 和摘要统计。
    如果用户已认证，包含个性化指标。

    Args:
        current_user: 可选的已认证用户

    Returns:
        包含 KPI 的分析摘要
    """
    from server.api.services.analytics_service import AnalyticsService

    analytics_service = AnalyticsService()

    summary = await analytics_service.get_summary(
        user_id=current_user.id if current_user else None,
    )

    return summary


@router.post(
    "/batch",
    response_model=dict,
    summary="批量分析",
    description="对多个技能/行业运行批量分析",
    responses={
        200: {"description": "批量分析已完成"},
    },
)
async def batch_analytics(
    request: AnalyticsRequest,
) -> dict:
    """
    对多个实体运行批量分析。

    高效计算多个技能和行业的分析。

    Args:
        request: 批量分析请求参数

    Returns:
        所有请求实体的分析结果
    """
    from server.api.services.analytics_service import AnalyticsService

    analytics_service = AnalyticsService()

    results = await analytics_service.batch_analytics(
        skill_ids=request.skill_ids,
        industry_ids=request.industry_ids,
        time_range_days=request.time_range_days,
        include_forecast=request.include_forecast,
        forecast_horizon_days=request.forecast_horizon_days,
    )

    return results


@router.get(
    "/emerging",
    response_model=List[dict],
    summary="获取新兴趋势",
    description="获取所有行业的新兴技能和趋势",
    responses={
        200: {"description": "新兴趋势已检索"},
    },
)
async def get_emerging_trends(
    days: int = Query(90, ge=30, le=365, description="分析期间"),
    min_growth_rate: float = Query(20.0, description="最小增长率（%）"),
    limit: int = Query(20, ge=5, le=50, description="最大结果数"),
) -> List[dict]:
    """
    获取新兴技能和趋势。

    识别需求快速加速的技能。

    Args:
        days: 分析新兴的期间
        min_growth_rate: 符合资格的最小增长率
        limit: 最大结果数

    Returns:
        包含增长指标的新兴技能列表
    """
    from server.api.services.analytics_service import AnalyticsService

    analytics_service = AnalyticsService()

    emerging = await analytics_service.get_emerging_trends(
        days=days,
        min_growth_rate=min_growth_rate,
        limit=limit,
    )

    return emerging
