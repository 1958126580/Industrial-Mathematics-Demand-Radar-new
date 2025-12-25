"""
IMDRS V2.0 分析 Schemas

本模块定义了分析和预测的 Pydantic 模型:
- 差距分数计算和响应
- 趋势数据点
- 预测结果
- 需求-供给分析

这些 schemas 支持分析与预测核心(AC)模块。
"""

from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, Field


class TrendDataPoint(BaseModel):
    """
    时间序列趋势中的单个数据点。

    用于历史需求/供给数据可视化。
    """

    date: datetime = Field(
        description="数据点的日期",
    )
    value: float = Field(
        description="该日期的指标值",
        examples=[75.5],
    )
    source_breakdown: Optional[dict] = Field(
        default=None,
        description="按来源的值细分",
        examples=[{"jobs": 50, "papers": 20, "patents": 5.5}],
    )


class GapScoreBreakdown(BaseModel):
    """
    差距分数计算组成部分的细分。

    显示最终差距分数如何从其组成部分计算得出。
    """

    demand_volume_score: float = Field(
        ge=0,
        le=1,
        description="标准化需求量分数",
        examples=[0.75],
    )
    supply_volume_score: float = Field(
        ge=0,
        le=1,
        description="标准化供给量分数",
        examples=[0.35],
    )
    demand_growth_rate: float = Field(
        description="需求增长率(百分比)",
        examples=[25.5],
    )
    semantic_centrality: float = Field(
        ge=0,
        le=1,
        description="技能在知识图谱中的中心性",
        examples=[0.6],
    )
    weight_demand_volume: float = Field(
        ge=0,
        le=1,
        description="应用于需求量的权重",
        examples=[0.35],
    )
    weight_supply_volume: float = Field(
        ge=0,
        le=1,
        description="应用于供给量的权重",
        examples=[0.25],
    )
    weight_growth_rate: float = Field(
        ge=0,
        le=1,
        description="应用于增长率的权重",
        examples=[0.25],
    )
    weight_centrality: float = Field(
        ge=0,
        le=1,
        description="应用于中心性的权重",
        examples=[0.15],
    )


class GapScoreResponse(BaseModel):
    """
    需求-供给差距分数响应。

    包含计算的差距分数及完整的细分和上下文。
    """

    skill_id: int = Field(
        description="技能标识符",
    )
    skill_name: str = Field(
        description="技能名称",
        examples=["Topological Data Analysis"],
    )
    industry_id: Optional[int] = Field(
        default=None,
        description="行业背景(None 表示整体)",
    )
    industry_name: Optional[str] = Field(
        default=None,
        description="行业名称",
    )
    gap_score: float = Field(
        ge=0,
        le=100,
        description="计算的差距分数(0-100)",
        examples=[72.5],
    )
    gap_classification: str = Field(
        description="差距分类",
        examples=["high_demand"],
    )
    breakdown: GapScoreBreakdown = Field(
        description="分数计算细分",
    )
    demand_metrics: dict = Field(
        description="原始需求指标",
        examples=[
            {
                "job_posting_count": 500,
                "mention_growth_30d": 15.2,
                "unique_companies": 45,
            }
        ],
    )
    supply_metrics: dict = Field(
        description="原始供给指标",
        examples=[
            {
                "research_paper_count": 120,
                "patent_count": 25,
                "graduate_programs": 8,
            }
        ],
    )
    calculated_at: datetime = Field(
        description="分数计算时间",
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
    预测中的单个数据点。
    """

    date: datetime = Field(
        description="预测日期",
    )
    predicted_value: float = Field(
        description="预测值",
        examples=[78.5],
    )
    lower_bound: float = Field(
        description="置信区间下界",
        examples=[72.0],
    )
    upper_bound: float = Field(
        description="置信区间上界",
        examples=[85.0],
    )
    confidence_level: float = Field(
        ge=0,
        le=1,
        description="置信水平(例如,0.95 表示 95%)",
        examples=[0.95],
    )


class ForecastResponse(BaseModel):
    """
    技能需求预测响应。

    包含预测的未来需求及置信区间。
    """

    skill_id: int = Field(
        description="技能标识符",
    )
    skill_name: str = Field(
        description="技能名称",
    )
    industry_id: Optional[int] = Field(
        default=None,
        description="行业背景",
    )
    industry_name: Optional[str] = Field(
        default=None,
        description="行业名称",
    )
    forecast_type: str = Field(
        description="预测类型",
        examples=["demand_score", "gap_score", "job_count"],
    )
    model_used: str = Field(
        description="使用的预测模型",
        examples=["prophet", "lstm", "arima"],
    )
    historical_data: List[TrendDataPoint] = Field(
        description="用于预测的历史数据",
    )
    forecast_data: List[ForecastDataPoint] = Field(
        description="预测的数据点",
    )
    model_metrics: dict = Field(
        description="模型性能指标",
        examples=[
            {
                "mape": 8.5,
                "rmse": 5.2,
                "r2": 0.85,
            }
        ],
    )
    generated_at: datetime = Field(
        description="预测生成时间",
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
    技能-行业对的综合需求-供给分析。

    结合当前指标、历史趋势和预测。
    """

    skill_id: int = Field(
        description="技能标识符",
    )
    skill_name: str = Field(
        description="技能名称",
    )
    industry_id: Optional[int] = Field(
        default=None,
        description="行业背景",
    )
    industry_name: Optional[str] = Field(
        default=None,
        description="行业名称",
    )

    # 当前指标
    current_gap_score: float = Field(
        ge=0,
        le=100,
        description="当前差距分数",
    )
    current_demand_level: str = Field(
        description="需求分类",
        examples=["high", "medium", "low"],
    )

    # 历史数据
    demand_trend: List[TrendDataPoint] = Field(
        description="历史需求趋势",
    )
    supply_trend: List[TrendDataPoint] = Field(
        description="历史供给趋势",
    )
    gap_trend: List[TrendDataPoint] = Field(
        description="历史差距分数趋势",
    )

    # 分析洞察
    trend_direction: str = Field(
        description="整体趋势方向",
        examples=["rising", "stable", "declining"],
    )
    acceleration: float = Field(
        description="趋势的变化率",
        examples=[5.2],
    )
    seasonality: Optional[dict] = Field(
        default=None,
        description="检测到的季节性模式",
    )

    # 预测
    forecast_summary: dict = Field(
        description="预测摘要",
        examples=[
            {
                "3_month_prediction": 75.0,
                "6_month_prediction": 80.0,
                "12_month_prediction": 85.0,
                "trend": "rising",
            }
        ],
    )

    # 上下文
    related_skills: Optional[List[dict]] = Field(
        default=None,
        description="相关技能及其差距分数",
    )
    top_companies: Optional[List[dict]] = Field(
        default=None,
        description="招聘该技能的顶级公司",
    )

    analyzed_at: datetime = Field(
        description="执行分析的时间",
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
    雷达图可视化的数据。

    包含为交互式雷达视图定位的技能。
    """

    industry_id: int = Field(
        description="雷达的中心行业",
    )
    industry_name: str = Field(
        description="行业名称",
    )
    skill_categories: List[str] = Field(
        description="形成雷达轴的类别",
        examples=[["ML", "Stats", "Optimization", "Linear Algebra"]],
    )
    skills: List[dict] = Field(
        description="定位在雷达上的技能",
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
        description="数据生成时间",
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
    分析端点的请求 schema。
    """

    skill_ids: Optional[List[int]] = Field(
        default=None,
        max_length=50,
        description="要分析的特定技能",
    )
    industry_ids: Optional[List[int]] = Field(
        default=None,
        max_length=20,
        description="要分析的行业",
    )
    time_range_days: int = Field(
        default=365,
        ge=30,
        le=1825,
        description="分析的时间范围",
    )
    include_forecast: bool = Field(
        default=True,
        description="是否包含预测",
    )
    forecast_horizon_days: int = Field(
        default=90,
        ge=30,
        le=365,
        description="预测范围(天)",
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
