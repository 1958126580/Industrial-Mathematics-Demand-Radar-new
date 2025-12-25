"""
IMDRS V2.0 Industry Schemas

This module defines Pydantic models for industry sector entities:
- Industry creation and updates
- Industry responses with demand metrics
- Industry filtering
- Industry skill requirements

Industries represent sectors of the economy that have demand for
mathematical skills (e.g., FinTech, Biotech, Manufacturing).
"""

from datetime import datetime
from enum import Enum
from typing import List, Optional

from pydantic import BaseModel, Field


class IndustrySector(str, Enum):
    """
    Major industry sector classification.

    Aligned with NAICS (North American Industry Classification System)
    with additions for emerging technology sectors.
    """

    FINTECH = "fintech"
    BANKING = "banking"
    INSURANCE = "insurance"
    HEALTHCARE = "healthcare"
    BIOTECH = "biotech"
    PHARMACEUTICALS = "pharmaceuticals"
    MANUFACTURING = "manufacturing"
    AEROSPACE = "aerospace"
    AUTOMOTIVE = "automotive"
    ENERGY = "energy"
    RENEWABLE_ENERGY = "renewable_energy"
    TECHNOLOGY = "technology"
    SOFTWARE = "software"
    ARTIFICIAL_INTELLIGENCE = "artificial_intelligence"
    CYBERSECURITY = "cybersecurity"
    TELECOMMUNICATIONS = "telecommunications"
    LOGISTICS = "logistics"
    RETAIL = "retail"
    E_COMMERCE = "e_commerce"
    CONSULTING = "consulting"
    RESEARCH = "research"
    EDUCATION = "education"
    GOVERNMENT = "government"
    DEFENSE = "defense"
    MEDIA = "media"
    GAMING = "gaming"
    OTHER = "other"


class IndustryBase(BaseModel):
    """
    Base industry schema with common fields.
    """

    name: str = Field(
        min_length=2,
        max_length=200,
        description="Industry name",
        examples=["Financial Technology"],
    )
    sector: IndustrySector = Field(
        description="Industry sector classification",
        examples=[IndustrySector.FINTECH],
    )
    description: Optional[str] = Field(
        default=None,
        max_length=2000,
        description="Detailed industry description",
        examples=["Technology-driven financial services including payments, lending, etc."],
    )
    aliases: Optional[List[str]] = Field(
        default=None,
        max_length=10,
        description="Alternative names for the industry",
        examples=[["FinTech", "Financial Services Technology"]],
    )
    parent_industry_id: Optional[int] = Field(
        default=None,
        description="ID of parent industry for hierarchical organization",
    )
    keywords: Optional[List[str]] = Field(
        default=None,
        max_length=20,
        description="Related keywords for search and matching",
        examples=[["payments", "blockchain", "digital banking"]],
    )
    geographic_focus: Optional[List[str]] = Field(
        default=None,
        max_length=20,
        description="Geographic regions where industry is prominent",
        examples=[["North America", "Europe", "Asia Pacific"]],
    )


class IndustryCreate(IndustryBase):
    """
    Industry creation schema.

    Used when adding a new industry to the system.
    """

    class Config:
        json_schema_extra = {
            "example": {
                "name": "Financial Technology",
                "sector": "fintech",
                "description": "Technology-driven financial services",
                "aliases": ["FinTech"],
                "keywords": ["payments", "blockchain", "digital banking"],
            }
        }


class IndustryUpdate(BaseModel):
    """
    Industry update schema.

    All fields are optional - only provided fields will be updated.
    """

    name: Optional[str] = Field(
        default=None,
        min_length=2,
        max_length=200,
        description="Updated industry name",
    )
    sector: Optional[IndustrySector] = Field(
        default=None,
        description="Updated sector",
    )
    description: Optional[str] = Field(
        default=None,
        max_length=2000,
        description="Updated description",
    )
    aliases: Optional[List[str]] = Field(
        default=None,
        max_length=10,
        description="Updated aliases",
    )
    parent_industry_id: Optional[int] = Field(
        default=None,
        description="Updated parent industry ID",
    )
    keywords: Optional[List[str]] = Field(
        default=None,
        max_length=20,
        description="Updated keywords",
    )
    geographic_focus: Optional[List[str]] = Field(
        default=None,
        max_length=20,
        description="Updated geographic focus",
    )
    is_active: Optional[bool] = Field(
        default=None,
        description="Whether the industry is active",
    )

    class Config:
        json_schema_extra = {
            "example": {
                "description": "Updated industry description",
                "keywords": ["updated", "keywords"],
            }
        }


class IndustrySkillDemand(BaseModel):
    """
    Skill demand within an industry.

    Represents the demand for a specific skill in an industry context.
    """

    skill_id: int = Field(
        description="Skill identifier",
    )
    skill_name: str = Field(
        description="Skill name",
        examples=["Machine Learning"],
    )
    demand_score: float = Field(
        ge=0,
        le=100,
        description="Demand score for this skill in this industry",
        examples=[85.0],
    )
    gap_score: float = Field(
        ge=0,
        le=100,
        description="Demand-supply gap score",
        examples=[72.5],
    )
    trend: str = Field(
        description="Trend direction",
        examples=["rising"],
    )
    job_count: int = Field(
        ge=0,
        description="Number of jobs requiring this skill",
        examples=[250],
    )


class IndustryResponse(IndustryBase):
    """
    Industry response schema.

    Returned when fetching industry information.
    Includes metadata and demand statistics.
    """

    id: int = Field(
        description="Unique industry identifier",
        examples=[1],
    )
    is_active: bool = Field(
        default=True,
        description="Whether the industry is active",
    )
    company_count: int = Field(
        default=0,
        ge=0,
        description="Number of companies in this industry",
        examples=[150],
    )
    job_posting_count: int = Field(
        default=0,
        ge=0,
        description="Total job postings in this industry",
        examples=[2500],
    )
    average_skill_gap: float = Field(
        default=0.0,
        ge=0,
        le=100,
        description="Average skill gap score across all skills",
        examples=[45.5],
    )
    top_skills: Optional[List[IndustrySkillDemand]] = Field(
        default=None,
        description="Top demanded skills in this industry",
    )
    growth_rate: Optional[float] = Field(
        default=None,
        description="Industry growth rate (percentage)",
        examples=[15.5],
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
                "name": "Financial Technology",
                "sector": "fintech",
                "description": "Technology-driven financial services",
                "is_active": True,
                "company_count": 150,
                "job_posting_count": 2500,
                "average_skill_gap": 45.5,
                "growth_rate": 15.5,
                "created_at": "2024-01-01T00:00:00Z",
            }
        }


class IndustryFilter(BaseModel):
    """
    Industry filtering parameters.
    """

    sector: Optional[IndustrySector] = Field(
        default=None,
        description="Filter by sector",
    )
    min_company_count: Optional[int] = Field(
        default=None,
        ge=0,
        description="Minimum number of companies",
    )
    min_job_count: Optional[int] = Field(
        default=None,
        ge=0,
        description="Minimum number of job postings",
    )
    geographic_focus: Optional[str] = Field(
        default=None,
        description="Filter by geographic region",
    )
    search_query: Optional[str] = Field(
        default=None,
        max_length=200,
        description="Text search in name, description",
    )
    is_active: Optional[bool] = Field(
        default=True,
        description="Filter by active status",
    )


class IndustryDetailResponse(IndustryResponse):
    """
    Detailed industry response with full skill analysis.

    Extended schema for industry detail pages with complete
    skill demand breakdown and related entities.
    """

    all_skills: Optional[List[IndustrySkillDemand]] = Field(
        default=None,
        description="All skills with demand in this industry",
    )
    related_industries: Optional[List[int]] = Field(
        default=None,
        description="IDs of related industries",
    )
    top_companies: Optional[List[dict]] = Field(
        default=None,
        description="Top companies in this industry",
        examples=[[{"id": 1, "name": "TechCorp", "job_count": 50}]],
    )
    skill_category_breakdown: Optional[dict] = Field(
        default=None,
        description="Demand by skill category",
        examples=[
            {
                "machine_learning": 35.0,
                "statistics": 25.0,
                "optimization": 20.0,
                "other": 20.0,
            }
        ],
    )
    trend_history: Optional[List[dict]] = Field(
        default=None,
        description="Historical demand trend data",
    )

    class Config:
        from_attributes = True


class IndustryComparisonRequest(BaseModel):
    """
    Request schema for comparing multiple industries.
    """

    industry_ids: List[int] = Field(
        min_length=2,
        max_length=10,
        description="List of industry IDs to compare (2-10)",
    )
    skill_ids: Optional[List[int]] = Field(
        default=None,
        max_length=20,
        description="Specific skills to compare across industries",
    )
    time_range_days: int = Field(
        default=365,
        ge=30,
        le=1825,
        description="Time range for comparison (30-1825 days)",
    )

    class Config:
        json_schema_extra = {
            "example": {
                "industry_ids": [1, 2, 3],
                "skill_ids": [10, 20, 30],
                "time_range_days": 365,
            }
        }
