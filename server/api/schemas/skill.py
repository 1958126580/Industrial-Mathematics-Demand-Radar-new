"""
IMDRS V2.0 Skill Schemas

This module defines Pydantic models for mathematical skill entities:
- Skill creation and updates
- Skill responses with demand metrics
- Skill filtering and search
- Skills with gap scores for analytics

Skills are core entities representing mathematical competencies
that are extracted from job postings, research papers, and patents.
"""

from datetime import datetime
from enum import Enum
from typing import List, Optional

from pydantic import BaseModel, Field, field_validator


class SkillCategory(str, Enum):
    """
    Enumeration of mathematical skill categories.

    Based on the AMS Mathematics Subject Classification with additions
    for applied and computational areas.
    """

    ALGEBRA = "algebra"
    ANALYSIS = "analysis"
    GEOMETRY = "geometry"
    TOPOLOGY = "topology"
    NUMBER_THEORY = "number_theory"
    COMBINATORICS = "combinatorics"
    PROBABILITY = "probability"
    STATISTICS = "statistics"
    OPTIMIZATION = "optimization"
    NUMERICAL_METHODS = "numerical_methods"
    DIFFERENTIAL_EQUATIONS = "differential_equations"
    DYNAMICAL_SYSTEMS = "dynamical_systems"
    MACHINE_LEARNING = "machine_learning"
    DATA_SCIENCE = "data_science"
    CRYPTOGRAPHY = "cryptography"
    FINANCIAL_MATH = "financial_math"
    COMPUTATIONAL_MATH = "computational_math"
    MATHEMATICAL_PHYSICS = "mathematical_physics"
    OPERATIONS_RESEARCH = "operations_research"
    GRAPH_THEORY = "graph_theory"
    OTHER = "other"


class SkillLevel(str, Enum):
    """
    Skill demand/complexity level classification.
    """

    FOUNDATIONAL = "foundational"  # Basic, widely taught
    INTERMEDIATE = "intermediate"  # Advanced undergraduate
    ADVANCED = "advanced"  # Graduate level
    SPECIALIZED = "specialized"  # PhD/Research level
    EMERGING = "emerging"  # New, rapidly evolving


class SkillBase(BaseModel):
    """
    Base skill schema with common fields.

    Contains the fundamental attributes shared across create/update operations.
    """

    name: str = Field(
        min_length=2,
        max_length=200,
        description="Name of the mathematical skill",
        examples=["Topological Data Analysis"],
    )
    category: SkillCategory = Field(
        description="Primary category of the skill",
        examples=[SkillCategory.DATA_SCIENCE],
    )
    description: Optional[str] = Field(
        default=None,
        max_length=2000,
        description="Detailed description of the skill",
        examples=["Application of topological methods to analyze complex datasets"],
    )
    aliases: Optional[List[str]] = Field(
        default=None,
        max_length=20,
        description="Alternative names or abbreviations",
        examples=[["TDA", "persistent homology"]],
    )
    parent_skill_id: Optional[int] = Field(
        default=None,
        description="ID of parent skill for hierarchical organization",
    )
    level: SkillLevel = Field(
        default=SkillLevel.INTERMEDIATE,
        description="Skill complexity/demand level",
    )
    keywords: Optional[List[str]] = Field(
        default=None,
        max_length=30,
        description="Related keywords for search",
        examples=[["topology", "data analysis", "shape analysis"]],
    )


class SkillCreate(SkillBase):
    """
    Skill creation schema.

    Used when adding a new skill to the system.
    Includes all fields from SkillBase.
    """

    class Config:
        json_schema_extra = {
            "example": {
                "name": "Topological Data Analysis",
                "category": "data_science",
                "description": "Application of topological methods to analyze complex datasets",
                "aliases": ["TDA", "persistent homology"],
                "level": "advanced",
                "keywords": ["topology", "data analysis", "shape analysis"],
            }
        }


class SkillUpdate(BaseModel):
    """
    Skill update schema.

    All fields are optional - only provided fields will be updated.
    """

    name: Optional[str] = Field(
        default=None,
        min_length=2,
        max_length=200,
        description="Updated skill name",
    )
    category: Optional[SkillCategory] = Field(
        default=None,
        description="Updated category",
    )
    description: Optional[str] = Field(
        default=None,
        max_length=2000,
        description="Updated description",
    )
    aliases: Optional[List[str]] = Field(
        default=None,
        max_length=20,
        description="Updated aliases",
    )
    parent_skill_id: Optional[int] = Field(
        default=None,
        description="Updated parent skill ID",
    )
    level: Optional[SkillLevel] = Field(
        default=None,
        description="Updated level",
    )
    keywords: Optional[List[str]] = Field(
        default=None,
        max_length=30,
        description="Updated keywords",
    )
    is_active: Optional[bool] = Field(
        default=None,
        description="Whether the skill is active",
    )

    class Config:
        json_schema_extra = {
            "example": {
                "description": "Updated description with more details",
                "level": "specialized",
            }
        }


class SkillResponse(SkillBase):
    """
    Skill response schema.

    Returned when fetching skill information.
    Includes metadata and basic demand statistics.

    Attributes:
        id: Unique skill identifier
        is_active: Whether the skill is currently active
        mention_count: Total mentions across all sources
        demand_score: Normalized demand score (0-100)
        trend_direction: Current trend (rising, stable, declining)
        created_at: When the skill was added
        updated_at: Last update timestamp
    """

    id: int = Field(
        description="Unique skill identifier",
        examples=[1],
    )
    is_active: bool = Field(
        default=True,
        description="Whether the skill is active",
    )
    mention_count: int = Field(
        default=0,
        ge=0,
        description="Total mentions across all sources",
        examples=[1500],
    )
    demand_score: float = Field(
        default=0.0,
        ge=0,
        le=100,
        description="Normalized demand score (0-100)",
        examples=[75.5],
    )
    trend_direction: str = Field(
        default="stable",
        description="Current trend direction",
        examples=["rising"],
    )
    related_skills: Optional[List[int]] = Field(
        default=None,
        description="IDs of related skills",
    )
    created_at: datetime = Field(
        description="Creation timestamp",
    )
    updated_at: Optional[datetime] = Field(
        default=None,
        description="Last update timestamp",
    )

    class Config:
        from_attributes = True
        json_schema_extra = {
            "example": {
                "id": 1,
                "name": "Topological Data Analysis",
                "category": "data_science",
                "description": "Application of topological methods to analyze complex datasets",
                "aliases": ["TDA"],
                "level": "advanced",
                "is_active": True,
                "mention_count": 1500,
                "demand_score": 75.5,
                "trend_direction": "rising",
                "created_at": "2024-01-01T00:00:00Z",
            }
        }


class SkillFilter(BaseModel):
    """
    Skill filtering parameters.

    Used for filtering skills in list endpoints.
    """

    category: Optional[SkillCategory] = Field(
        default=None,
        description="Filter by category",
    )
    level: Optional[SkillLevel] = Field(
        default=None,
        description="Filter by complexity level",
    )
    min_demand_score: Optional[float] = Field(
        default=None,
        ge=0,
        le=100,
        description="Minimum demand score",
    )
    max_demand_score: Optional[float] = Field(
        default=None,
        ge=0,
        le=100,
        description="Maximum demand score",
    )
    trend_direction: Optional[str] = Field(
        default=None,
        pattern="^(rising|stable|declining)$",
        description="Filter by trend direction",
    )
    search_query: Optional[str] = Field(
        default=None,
        max_length=200,
        description="Text search in name, description, keywords",
    )
    is_active: Optional[bool] = Field(
        default=True,
        description="Filter by active status",
    )

    @field_validator("max_demand_score")
    @classmethod
    def validate_score_range(cls, v: Optional[float], info) -> Optional[float]:
        """Ensure max score is greater than min score."""
        if v is not None and info.data.get("min_demand_score") is not None:
            if v < info.data["min_demand_score"]:
                raise ValueError("max_demand_score must be >= min_demand_score")
        return v


class SkillWithGapScore(SkillResponse):
    """
    Skill response with demand-supply gap analysis.

    Extended schema that includes gap score calculations
    for a specific industry context.

    Attributes:
        gap_score: Calculated demand-supply gap score
        gap_score_breakdown: Components of the gap score
        industry_id: Industry context for the gap score
        industry_name: Name of the industry
        forecast: Predicted future gap score
    """

    gap_score: float = Field(
        ge=0,
        le=100,
        description="Demand-supply gap score (0-100)",
        examples=[68.5],
    )
    gap_score_breakdown: Optional[dict] = Field(
        default=None,
        description="Components of the gap score calculation",
        examples=[
            {
                "demand_volume": 0.8,
                "supply_volume": 0.3,
                "growth_rate": 0.25,
                "semantic_centrality": 0.15,
            }
        ],
    )
    industry_id: Optional[int] = Field(
        default=None,
        description="Industry context for gap score",
    )
    industry_name: Optional[str] = Field(
        default=None,
        description="Name of the industry",
        examples=["FinTech"],
    )
    forecast: Optional[dict] = Field(
        default=None,
        description="Predicted future gap scores",
        examples=[
            {
                "3_months": 72.0,
                "6_months": 78.5,
                "12_months": 82.0,
            }
        ],
    )

    class Config:
        from_attributes = True


class SkillTrend(BaseModel):
    """
    Skill trend data point.

    Represents demand metrics for a skill at a specific point in time.
    """

    date: datetime = Field(
        description="Date of the data point",
    )
    mention_count: int = Field(
        ge=0,
        description="Number of mentions on this date",
    )
    demand_score: float = Field(
        ge=0,
        le=100,
        description="Demand score on this date",
    )
    source_breakdown: Optional[dict] = Field(
        default=None,
        description="Mentions by source type",
        examples=[{"jobs": 100, "papers": 50, "patents": 10}],
    )


class SkillComparisonRequest(BaseModel):
    """
    Request schema for comparing multiple skills.
    """

    skill_ids: List[int] = Field(
        min_length=2,
        max_length=10,
        description="List of skill IDs to compare (2-10)",
    )
    industry_id: Optional[int] = Field(
        default=None,
        description="Optional industry context for comparison",
    )
    time_range_days: int = Field(
        default=365,
        ge=30,
        le=1825,
        description="Time range for trend comparison (30-1825 days)",
    )

    class Config:
        json_schema_extra = {
            "example": {
                "skill_ids": [1, 2, 3],
                "industry_id": 5,
                "time_range_days": 365,
            }
        }


class SkillRelationship(BaseModel):
    """
    Relationship between two skills.

    Represents edges in the skill knowledge graph.
    """

    source_skill_id: int = Field(
        description="Source skill ID",
    )
    target_skill_id: int = Field(
        description="Target skill ID",
    )
    relationship_type: str = Field(
        description="Type of relationship",
        examples=["prerequisite", "related", "specialization"],
    )
    strength: float = Field(
        ge=0,
        le=1,
        description="Relationship strength (0-1)",
        examples=[0.85],
    )
