"""
IMDRS V2.0 Analytics Routes

This module provides endpoints for analytics and forecasting.

Endpoints:
- GET /analytics/gap-scores: Get gap scores for skills
- GET /analytics/trends: Get demand trends
- POST /analytics/forecast: Generate demand forecasts
- GET /analytics/radar: Get radar view data
- GET /analytics/summary: Get analytics summary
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
    summary="Get Gap Scores",
    description="Get demand-supply gap scores for skills",
    responses={
        200: {"description": "Gap scores retrieved"},
    },
)
async def get_gap_scores(
    skill_ids: Optional[List[int]] = Query(None, description="Specific skills to analyze"),
    industry_id: Optional[int] = Query(None, description="Industry context"),
    min_score: Optional[float] = Query(None, ge=0, le=100, description="Minimum gap score"),
    limit: int = Query(20, ge=1, le=100, description="Maximum results"),
    sort_by: str = Query("gap_score", description="Sort by (gap_score/demand_volume)"),
) -> List[GapScoreResponse]:
    """
    Get demand-supply gap scores for skills.

    Calculates and returns gap scores with full breakdown of
    calculation components.

    Args:
        skill_ids: Optional list of specific skills
        industry_id: Optional industry context
        min_score: Minimum gap score filter
        limit: Maximum number of results
        sort_by: Sorting criterion

    Returns:
        List of gap scores with breakdowns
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
    summary="Get Demand Trends",
    description="Get historical demand trend data",
    responses={
        200: {"description": "Trends retrieved"},
    },
)
async def get_trends(
    skill_id: Optional[int] = Query(None, description="Skill to analyze"),
    industry_id: Optional[int] = Query(None, description="Industry to analyze"),
    metric: str = Query("demand_score", description="Metric to track"),
    days: int = Query(365, ge=30, le=1825, description="Time range in days"),
    granularity: str = Query("week", description="Data granularity (day/week/month)"),
) -> List[TrendDataPoint]:
    """
    Get historical demand trend data.

    Returns time series data for the specified metric and filters.

    Args:
        skill_id: Optional skill filter
        industry_id: Optional industry filter
        metric: Metric to track (demand_score, job_count, etc.)
        days: Time range in days
        granularity: Data point frequency

    Returns:
        List of trend data points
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
    summary="Generate Forecast",
    description="Generate demand forecast for a skill-industry pair",
    responses={
        200: {"description": "Forecast generated"},
    },
)
async def generate_forecast(
    skill_id: int = Query(..., description="Skill to forecast"),
    industry_id: Optional[int] = Query(None, description="Industry context"),
    forecast_days: int = Query(90, ge=30, le=365, description="Forecast horizon"),
    model: str = Query("prophet", description="Forecasting model (prophet/lstm/arima)"),
) -> ForecastResponse:
    """
    Generate a demand forecast for a skill.

    Uses time series forecasting to predict future demand.

    Args:
        skill_id: Skill to forecast
        industry_id: Optional industry context
        forecast_days: Number of days to forecast
        model: Forecasting model to use

    Returns:
        Forecast with predictions and confidence intervals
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
    summary="Get Demand-Supply Analysis",
    description="Get comprehensive analysis for a skill-industry pair",
    responses={
        200: {"description": "Analysis retrieved"},
    },
)
async def get_analysis(
    skill_id: int = Query(..., description="Skill to analyze"),
    industry_id: Optional[int] = Query(None, description="Industry context"),
    include_forecast: bool = Query(True, description="Include forecasts"),
    include_related: bool = Query(True, description="Include related entities"),
) -> DemandSupplyAnalysis:
    """
    Get comprehensive demand-supply analysis.

    Combines current metrics, historical trends, and forecasts
    for a complete picture.

    Args:
        skill_id: Skill to analyze
        industry_id: Optional industry context
        include_forecast: Whether to include forecast
        include_related: Whether to include related entities

    Returns:
        Complete demand-supply analysis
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
    summary="Get Radar View Data",
    description="Get data for the radar chart visualization",
    responses={
        200: {"description": "Radar data retrieved"},
    },
)
async def get_radar_data(
    industry_id: int = Query(..., description="Center industry for radar"),
    skill_category: Optional[str] = Query(None, description="Filter by skill category"),
    min_gap_score: Optional[float] = Query(None, ge=0, le=100, description="Minimum gap score"),
    limit: int = Query(50, ge=10, le=200, description="Maximum skills"),
) -> RadarViewData:
    """
    Get data for the radar chart visualization.

    Returns skills positioned for the interactive radar view with
    gap scores and temperature indicators.

    Args:
        industry_id: Center industry for the radar
        skill_category: Optional category filter
        min_gap_score: Minimum gap score to include
        limit: Maximum number of skills

    Returns:
        Radar view data with positioned skills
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
    summary="Get Analytics Summary",
    description="Get high-level analytics summary and KPIs",
    responses={
        200: {"description": "Summary retrieved"},
    },
)
async def get_analytics_summary(
    current_user: Optional[UserResponse] = Depends(get_optional_user),
) -> dict:
    """
    Get high-level analytics summary.

    Returns KPIs and summary statistics for the dashboard.
    Includes personalized metrics if user is authenticated.

    Args:
        current_user: Optional authenticated user

    Returns:
        Analytics summary with KPIs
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
    summary="Batch Analytics",
    description="Run batch analytics for multiple skills/industries",
    responses={
        200: {"description": "Batch analytics completed"},
    },
)
async def batch_analytics(
    request: AnalyticsRequest,
) -> dict:
    """
    Run batch analytics for multiple entities.

    Efficiently calculates analytics for multiple skills and industries.

    Args:
        request: Batch analytics request parameters

    Returns:
        Analytics results for all requested entities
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
    summary="Get Emerging Trends",
    description="Get emerging skills and trends across all industries",
    responses={
        200: {"description": "Emerging trends retrieved"},
    },
)
async def get_emerging_trends(
    days: int = Query(90, ge=30, le=365, description="Analysis period"),
    min_growth_rate: float = Query(20.0, description="Minimum growth rate (%)"),
    limit: int = Query(20, ge=5, le=50, description="Maximum results"),
) -> List[dict]:
    """
    Get emerging skills and trends.

    Identifies skills with rapidly accelerating demand.

    Args:
        days: Period to analyze for emergence
        min_growth_rate: Minimum growth rate to qualify
        limit: Maximum number of results

    Returns:
        List of emerging skills with growth metrics
    """
    from server.api.services.analytics_service import AnalyticsService

    analytics_service = AnalyticsService()

    emerging = await analytics_service.get_emerging_trends(
        days=days,
        min_growth_rate=min_growth_rate,
        limit=limit,
    )

    return emerging
