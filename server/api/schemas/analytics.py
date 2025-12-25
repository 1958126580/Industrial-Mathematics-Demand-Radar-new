"""
IMDRS V2.0 Analytics Schemas

This module defines Pydantic models for analytics and forecasting:
- Gap score calculations and responses
- Trend data points
- Forecasting results
- Demand-supply analysis

These schemas support the Analytics & Forecasting Core (AC) module.
"""

from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, Field


class TrendDataPoint(BaseModel):
    """
    Single data point in a time series trend.

    Used for historical demand/supply data visualization.
    """

    date: datetime = Field(
        description="Date of the data point",
    )
    value: float = Field(
        description="Metric value at this date",
        examples=[75.5],
    )
    source_breakdown: Optional[dict] = Field(
        default=None,
        description="Value breakdown by source",
        examples=[{"jobs": 50, "papers": 20, "patents": 5.5}],
    )


class GapScoreBreakdown(BaseModel):
    """
    Breakdown of gap score calculation components.

    Shows how the final gap score was computed from its components.
    """

    demand_volume_score: float = Field(
        ge=0,
        le=1,
        description="Normalized demand volume score",
        examples=[0.75],
    )
    supply_volume_score: float = Field(
        ge=0,
        le=1,
        description="Normalized supply volume score",
        examples=[0.35],
    )
    demand_growth_rate: float = Field(
        description="Demand growth rate (percentage)",
        examples=[25.5],
    )
    semantic_centrality: float = Field(
        ge=0,
        le=1,
        description="Skill's centrality in knowledge graph",
        examples=[0.6],
    )
    weight_demand_volume: float = Field(
        ge=0,
        le=1,
        description="Weight applied to demand volume",
        examples=[0.35],
    )
    weight_supply_volume: float = Field(
        ge=0,
        le=1,
        description="Weight applied to supply volume",
        examples=[0.25],
    )
    weight_growth_rate: float = Field(
        ge=0,
        le=1,
        description="Weight applied to growth rate",
        examples=[0.25],
    )
    weight_centrality: float = Field(
        ge=0,
        le=1,
        description="Weight applied to centrality",
        examples=[0.15],
    )


class GapScoreResponse(BaseModel):
    """
    Demand-supply gap score response.

    Contains the calculated gap score with full breakdown and context.
    """

    skill_id: int = Field(
        description="Skill identifier",
    )
    skill_name: str = Field(
        description="Skill name",
        examples=["Topological Data Analysis"],
    )
    industry_id: Optional[int] = Field(
        default=None,
        description="Industry context (None for overall)",
    )
    industry_name: Optional[str] = Field(
        default=None,
        description="Industry name",
    )
    gap_score: float = Field(
        ge=0,
        le=100,
        description="Calculated gap score (0-100)",
        examples=[72.5],
    )
    gap_classification: str = Field(
        description="Gap classification",
        examples=["high_demand"],
    )
    breakdown: GapScoreBreakdown = Field(
        description="Score calculation breakdown",
    )
    demand_metrics: dict = Field(
        description="Raw demand metrics",
        examples=[
            {
                "job_posting_count": 500,
                "mention_growth_30d": 15.2,
                "unique_companies": 45,
            }
        ],
    )
    supply_metrics: dict = Field(
        description="Raw supply metrics",
        examples=[
            {
                "research_paper_count": 120,
                "patent_count": 25,
                "graduate_programs": 8,
            }
        ],
    )
    calculated_at: datetime = Field(
        description="When the score was calculated",
    )

    class Config:
        json_schema_extra = {
            "example": {
                "skill_id": 1,
                "skill_name": "Topological Data Analysis",
                "industry_id": 5,
                "industry_name": "FinTech",
                "gap_score": 72.5,
                "gap_classification": "high_demand",
                "breakdown": {
                    "demand_volume_score": 0.75,
                    "supply_volume_score": 0.35,
                    "demand_growth_rate": 25.5,
                    "semantic_centrality": 0.6,
                    "weight_demand_volume": 0.35,
                    "weight_supply_volume": 0.25,
                    "weight_growth_rate": 0.25,
                    "weight_centrality": 0.15,
                },
                "demand_metrics": {
                    "job_posting_count": 500,
                    "mention_growth_30d": 15.2,
                },
                "supply_metrics": {
                    "research_paper_count": 120,
                    "patent_count": 25,
                },
                "calculated_at": "2024-01-01T00:00:00Z",
            }
        }


class ForecastDataPoint(BaseModel):
    """
    Single data point in a forecast.
    """

    date: datetime = Field(
        description="Forecasted date",
    )
    predicted_value: float = Field(
        description="Predicted value",
        examples=[78.5],
    )
    lower_bound: float = Field(
        description="Lower confidence bound",
        examples=[72.0],
    )
    upper_bound: float = Field(
        description="Upper confidence bound",
        examples=[85.0],
    )
    confidence_level: float = Field(
        ge=0,
        le=1,
        description="Confidence level (e.g., 0.95 for 95%)",
        examples=[0.95],
    )


class ForecastResponse(BaseModel):
    """
    Skill demand forecast response.

    Contains predicted future demand with confidence intervals.
    """

    skill_id: int = Field(
        description="Skill identifier",
    )
    skill_name: str = Field(
        description="Skill name",
    )
    industry_id: Optional[int] = Field(
        default=None,
        description="Industry context",
    )
    industry_name: Optional[str] = Field(
        default=None,
        description="Industry name",
    )
    forecast_type: str = Field(
        description="Type of forecast",
        examples=["demand_score", "gap_score", "job_count"],
    )
    model_used: str = Field(
        description="Forecasting model used",
        examples=["prophet", "lstm", "arima"],
    )
    historical_data: List[TrendDataPoint] = Field(
        description="Historical data used for forecasting",
    )
    forecast_data: List[ForecastDataPoint] = Field(
        description="Forecasted data points",
    )
    model_metrics: dict = Field(
        description="Model performance metrics",
        examples=[
            {
                "mape": 8.5,
                "rmse": 5.2,
                "r2": 0.85,
            }
        ],
    )
    generated_at: datetime = Field(
        description="When forecast was generated",
    )

    class Config:
        json_schema_extra = {
            "example": {
                "skill_id": 1,
                "skill_name": "Machine Learning",
                "industry_id": 5,
                "industry_name": "FinTech",
                "forecast_type": "gap_score",
                "model_used": "prophet",
                "historical_data": [],
                "forecast_data": [],
                "model_metrics": {"mape": 8.5},
                "generated_at": "2024-01-01T00:00:00Z",
            }
        }


class DemandSupplyAnalysis(BaseModel):
    """
    Comprehensive demand-supply analysis for a skill-industry pair.

    Combines current metrics, historical trends, and forecasts.
    """

    skill_id: int = Field(
        description="Skill identifier",
    )
    skill_name: str = Field(
        description="Skill name",
    )
    industry_id: Optional[int] = Field(
        default=None,
        description="Industry context",
    )
    industry_name: Optional[str] = Field(
        default=None,
        description="Industry name",
    )

    # Current metrics
    current_gap_score: float = Field(
        ge=0,
        le=100,
        description="Current gap score",
    )
    current_demand_level: str = Field(
        description="Demand classification",
        examples=["high", "medium", "low"],
    )

    # Historical data
    demand_trend: List[TrendDataPoint] = Field(
        description="Historical demand trend",
    )
    supply_trend: List[TrendDataPoint] = Field(
        description="Historical supply trend",
    )
    gap_trend: List[TrendDataPoint] = Field(
        description="Historical gap score trend",
    )

    # Analysis insights
    trend_direction: str = Field(
        description="Overall trend direction",
        examples=["rising", "stable", "declining"],
    )
    acceleration: float = Field(
        description="Rate of change in trend",
        examples=[5.2],
    )
    seasonality: Optional[dict] = Field(
        default=None,
        description="Detected seasonality patterns",
    )

    # Forecast
    forecast_summary: dict = Field(
        description="Summary of forecast",
        examples=[
            {
                "3_month_prediction": 75.0,
                "6_month_prediction": 80.0,
                "12_month_prediction": 85.0,
                "trend": "rising",
            }
        ],
    )

    # Context
    related_skills: Optional[List[dict]] = Field(
        default=None,
        description="Related skills with their gap scores",
    )
    top_companies: Optional[List[dict]] = Field(
        default=None,
        description="Top companies hiring for this skill",
    )

    analyzed_at: datetime = Field(
        description="When analysis was performed",
    )

    class Config:
        json_schema_extra = {
            "example": {
                "skill_id": 1,
                "skill_name": "Machine Learning",
                "current_gap_score": 72.5,
                "current_demand_level": "high",
                "demand_trend": [],
                "supply_trend": [],
                "gap_trend": [],
                "trend_direction": "rising",
                "acceleration": 5.2,
                "forecast_summary": {
                    "3_month_prediction": 75.0,
                    "6_month_prediction": 80.0,
                },
                "analyzed_at": "2024-01-01T00:00:00Z",
            }
        }


class RadarViewData(BaseModel):
    """
    Data for the radar chart visualization.

    Contains skills positioned for the interactive radar view.
    """

    industry_id: int = Field(
        description="Center industry for the radar",
    )
    industry_name: str = Field(
        description="Industry name",
    )
    skill_categories: List[str] = Field(
        description="Categories forming radar axes",
        examples=[["ML", "Stats", "Optimization", "Linear Algebra"]],
    )
    skills: List[dict] = Field(
        description="Skills positioned on radar",
        examples=[
            [
                {
                    "id": 1,
                    "name": "Deep Learning",
                    "category": "ML",
                    "gap_score": 75.0,
                    "temperature": "hot",
                    "angle": 45.0,
                    "radius": 0.75,
                }
            ]
        ],
    )
    generated_at: datetime = Field(
        description="When data was generated",
    )

    class Config:
        json_schema_extra = {
            "example": {
                "industry_id": 1,
                "industry_name": "FinTech",
                "skill_categories": ["ML", "Stats", "Optimization"],
                "skills": [],
                "generated_at": "2024-01-01T00:00:00Z",
            }
        }


class AnalyticsRequest(BaseModel):
    """
    Request schema for analytics endpoints.
    """

    skill_ids: Optional[List[int]] = Field(
        default=None,
        max_length=50,
        description="Specific skills to analyze",
    )
    industry_ids: Optional[List[int]] = Field(
        default=None,
        max_length=20,
        description="Industries to analyze",
    )
    time_range_days: int = Field(
        default=365,
        ge=30,
        le=1825,
        description="Time range for analysis",
    )
    include_forecast: bool = Field(
        default=True,
        description="Whether to include forecasts",
    )
    forecast_horizon_days: int = Field(
        default=90,
        ge=30,
        le=365,
        description="Forecast horizon in days",
    )

    class Config:
        json_schema_extra = {
            "example": {
                "skill_ids": [1, 2, 3],
                "industry_ids": [5, 10],
                "time_range_days": 365,
                "include_forecast": True,
                "forecast_horizon_days": 90,
            }
        }
