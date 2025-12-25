"""
IMDRS V2.0 行业 Schemas

本模块定义了行业部门实体的 Pydantic 模型:
- 行业创建和更新
- 带需求指标的行业响应
- 行业过滤
- 行业技能需求

行业代表对数学技能有需求的经济部门
(例如,金融科技、生物技术、制造业)。
"""

from datetime import datetime
from enum import Enum
from typing import List, Optional

from pydantic import BaseModel, Field


class IndustrySector(str, Enum):
    """
    主要行业部门分类。

    与 NAICS(北美行业分类系统)保持一致,
    并增加了新兴技术部门。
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
    具有公共字段的基础行业 schema。
    """

    name: str = Field(
        min_length=2,
        max_length=200,
        description="行业名称",
        examples=["Financial Technology"],
    )
    sector: IndustrySector = Field(
        description="行业部门分类",
        examples=[IndustrySector.FINTECH],
    )
    description: Optional[str] = Field(
        default=None,
        max_length=2000,
        description="详细的行业描述",
        examples=["Technology-driven financial services including payments, lending, etc."],
    )
    aliases: Optional[List[str]] = Field(
        default=None,
        max_length=10,
        description="行业的别名",
        examples=[["FinTech", "Financial Services Technology"]],
    )
    parent_industry_id: Optional[int] = Field(
        default=None,
        description="用于层次组织的父行业 ID",
    )
    keywords: Optional[List[str]] = Field(
        default=None,
        max_length=20,
        description="用于搜索和匹配的相关关键词",
        examples=[["payments", "blockchain", "digital banking"]],
    )
    geographic_focus: Optional[List[str]] = Field(
        default=None,
        max_length=20,
        description="行业突出的地理区域",
        examples=[["North America", "Europe", "Asia Pacific"]],
    )


class IndustryCreate(IndustryBase):
    """
    行业创建 schema。

    用于向系统添加新行业。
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
    行业更新 schema。

    所有字段都是可选的 - 只会更新提供的字段。
    """

    name: Optional[str] = Field(
        default=None,
        min_length=2,
        max_length=200,
        description="更新的行业名称",
    )
    sector: Optional[IndustrySector] = Field(
        default=None,
        description="更新的部门",
    )
    description: Optional[str] = Field(
        default=None,
        max_length=2000,
        description="更新的描述",
    )
    aliases: Optional[List[str]] = Field(
        default=None,
        max_length=10,
        description="更新的别名",
    )
    parent_industry_id: Optional[int] = Field(
        default=None,
        description="更新的父行业 ID",
    )
    keywords: Optional[List[str]] = Field(
        default=None,
        max_length=20,
        description="更新的关键词",
    )
    geographic_focus: Optional[List[str]] = Field(
        default=None,
        max_length=20,
        description="更新的地理重点",
    )
    is_active: Optional[bool] = Field(
        default=None,
        description="行业是否活跃",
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
    行业内的技能需求。

    表示行业背景下对特定技能的需求。
    """

    skill_id: int = Field(
        description="技能标识符",
    )
    skill_name: str = Field(
        description="技能名称",
        examples=["Machine Learning"],
    )
    demand_score: float = Field(
        ge=0,
        le=100,
        description="该行业中该技能的需求分数",
        examples=[85.0],
    )
    gap_score: float = Field(
        ge=0,
        le=100,
        description="需求-供给差距分数",
        examples=[72.5],
    )
    trend: str = Field(
        description="趋势方向",
        examples=["rising"],
    )
    job_count: int = Field(
        ge=0,
        description="需要该技能的职位数量",
        examples=[250],
    )


class IndustryResponse(IndustryBase):
    """
    行业响应 schema。

    获取行业信息时返回。
    包括元数据和需求统计。
    """

    id: int = Field(
        description="唯一行业标识符",
        examples=[1],
    )
    is_active: bool = Field(
        default=True,
        description="行业是否活跃",
    )
    company_count: int = Field(
        default=0,
        ge=0,
        description="该行业的公司数量",
        examples=[150],
    )
    job_posting_count: int = Field(
        default=0,
        ge=0,
        description="该行业的职位发布总数",
        examples=[2500],
    )
    average_skill_gap: float = Field(
        default=0.0,
        ge=0,
        le=100,
        description="所有技能的平均技能差距分数",
        examples=[45.5],
    )
    top_skills: Optional[List[IndustrySkillDemand]] = Field(
        default=None,
        description="该行业需求最高的技能",
    )
    growth_rate: Optional[float] = Field(
        default=None,
        description="行业增长率(百分比)",
        examples=[15.5],
    )
    created_at: datetime = Field(
        description="创建时间戳",
    )
    updated_at: Optional[datetime] = Field(
        default=None,
        description="最后更新时间戳",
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
    行业过滤参数。
    """

    sector: Optional[IndustrySector] = Field(
        default=None,
        description="按部门过滤",
    )
    min_company_count: Optional[int] = Field(
        default=None,
        ge=0,
        description="最少公司数量",
    )
    min_job_count: Optional[int] = Field(
        default=None,
        ge=0,
        description="最少职位发布数量",
    )
    geographic_focus: Optional[str] = Field(
        default=None,
        description="按地理区域过滤",
    )
    search_query: Optional[str] = Field(
        default=None,
        max_length=200,
        description="在名称、描述中进行文本搜索",
    )
    is_active: Optional[bool] = Field(
        default=True,
        description="按活跃状态过滤",
    )


class IndustryDetailResponse(IndustryResponse):
    """
    带完整技能分析的详细行业响应。

    扩展的 schema,用于行业详情页面,
    包含完整的技能需求细分和相关实体。
    """

    all_skills: Optional[List[IndustrySkillDemand]] = Field(
        default=None,
        description="该行业需求的所有技能",
    )
    related_industries: Optional[List[int]] = Field(
        default=None,
        description="相关行业的 ID",
    )
    top_companies: Optional[List[dict]] = Field(
        default=None,
        description="该行业的顶级公司",
        examples=[[{"id": 1, "name": "TechCorp", "job_count": 50}]],
    )
    skill_category_breakdown: Optional[dict] = Field(
        default=None,
        description="按技能类别的需求",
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
        description="历史需求趋势数据",
    )

    class Config:
        from_attributes = True


class IndustryComparisonRequest(BaseModel):
    """
    比较多个行业的请求 schema。
    """

    industry_ids: List[int] = Field(
        min_length=2,
        max_length=10,
        description="要比较的行业 ID 列表(2-10个)",
    )
    skill_ids: Optional[List[int]] = Field(
        default=None,
        max_length=20,
        description="要跨行业比较的特定技能",
    )
    time_range_days: int = Field(
        default=365,
        ge=30,
        le=1825,
        description="比较的时间范围(30-1825天)",
    )

    class Config:
        json_schema_extra = {
            "example": {
                "industry_ids": [1, 2, 3],
                "skill_ids": [10, 20, 30],
                "time_range_days": 365,
            }
        }
