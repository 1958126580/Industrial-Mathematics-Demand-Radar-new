"""
IMDRS V2.0 技能 Schemas

本模块定义了数学技能实体的 Pydantic 模型:
- 技能创建和更新
- 带需求指标的技能响应
- 技能过滤和搜索
- 带差距分数的技能用于分析

技能是代表数学能力的核心实体,
这些能力从职位发布、研究论文和专利中提取。
"""

from datetime import datetime
from enum import Enum
from typing import List, Optional

from pydantic import BaseModel, Field, field_validator


class SkillCategory(str, Enum):
    """
    数学技能类别枚举。

    基于 AMS 数学学科分类,
    并增加了应用和计算领域。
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
    技能需求/复杂度等级分类。
    """

    FOUNDATIONAL = "foundational"  # 基础,广泛教授
    INTERMEDIATE = "intermediate"  # 高级本科
    ADVANCED = "advanced"  # 研究生水平
    SPECIALIZED = "specialized"  # 博士/研究水平
    EMERGING = "emerging"  # 新兴,快速发展


class SkillBase(BaseModel):
    """
    具有公共字段的基础技能 schema。

    包含创建/更新操作中共享的基本属性。
    """

    name: str = Field(
        min_length=2,
        max_length=200,
        description="数学技能的名称",
        examples=["Topological Data Analysis"],
    )
    category: SkillCategory = Field(
        description="技能的主要类别",
        examples=[SkillCategory.DATA_SCIENCE],
    )
    description: Optional[str] = Field(
        default=None,
        max_length=2000,
        description="技能的详细描述",
        examples=["Application of topological methods to analyze complex datasets"],
    )
    aliases: Optional[List[str]] = Field(
        default=None,
        max_length=20,
        description="别名或缩写",
        examples=[["TDA", "persistent homology"]],
    )
    parent_skill_id: Optional[int] = Field(
        default=None,
        description="用于层次组织的父技能 ID",
    )
    level: SkillLevel = Field(
        default=SkillLevel.INTERMEDIATE,
        description="技能复杂度/需求等级",
    )
    keywords: Optional[List[str]] = Field(
        default=None,
        max_length=30,
        description="用于搜索的相关关键词",
        examples=[["topology", "data analysis", "shape analysis"]],
    )


class SkillCreate(SkillBase):
    """
    技能创建 schema。

    用于向系统添加新技能。
    包括 SkillBase 的所有字段。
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
    技能更新 schema。

    所有字段都是可选的 - 只会更新提供的字段。
    """

    name: Optional[str] = Field(
        default=None,
        min_length=2,
        max_length=200,
        description="更新的技能名称",
    )
    category: Optional[SkillCategory] = Field(
        default=None,
        description="更新的类别",
    )
    description: Optional[str] = Field(
        default=None,
        max_length=2000,
        description="更新的描述",
    )
    aliases: Optional[List[str]] = Field(
        default=None,
        max_length=20,
        description="更新的别名",
    )
    parent_skill_id: Optional[int] = Field(
        default=None,
        description="更新的父技能 ID",
    )
    level: Optional[SkillLevel] = Field(
        default=None,
        description="更新的等级",
    )
    keywords: Optional[List[str]] = Field(
        default=None,
        max_length=30,
        description="更新的关键词",
    )
    is_active: Optional[bool] = Field(
        default=None,
        description="技能是否活跃",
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
    技能响应 schema。

    获取技能信息时返回。
    包括元数据和基本需求统计。

    Attributes:
        id: 唯一技能标识符
        is_active: 技能当前是否活跃
        mention_count: 所有来源的总提及次数
        demand_score: 标准化需求分数(0-100)
        trend_direction: 当前趋势(上升、稳定、下降)
        created_at: 技能添加时间
        updated_at: 最后更新时间戳
    """

    id: int = Field(
        description="唯一技能标识符",
        examples=[1],
    )
    is_active: bool = Field(
        default=True,
        description="技能是否活跃",
    )
    mention_count: int = Field(
        default=0,
        ge=0,
        description="所有来源的总提及次数",
        examples=[1500],
    )
    demand_score: float = Field(
        default=0.0,
        ge=0,
        le=100,
        description="标准化需求分数(0-100)",
        examples=[75.5],
    )
    trend_direction: str = Field(
        default="stable",
        description="当前趋势方向",
        examples=["rising"],
    )
    related_skills: Optional[List[int]] = Field(
        default=None,
        description="相关技能的 ID",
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
    技能过滤参数。

    用于在列表端点中过滤技能。
    """

    category: Optional[SkillCategory] = Field(
        default=None,
        description="按类别过滤",
    )
    level: Optional[SkillLevel] = Field(
        default=None,
        description="按复杂度等级过滤",
    )
    min_demand_score: Optional[float] = Field(
        default=None,
        ge=0,
        le=100,
        description="最低需求分数",
    )
    max_demand_score: Optional[float] = Field(
        default=None,
        ge=0,
        le=100,
        description="最高需求分数",
    )
    trend_direction: Optional[str] = Field(
        default=None,
        pattern="^(rising|stable|declining)$",
        description="按趋势方向过滤",
    )
    search_query: Optional[str] = Field(
        default=None,
        max_length=200,
        description="在名称、描述、关键词中进行文本搜索",
    )
    is_active: Optional[bool] = Field(
        default=True,
        description="按活跃状态过滤",
    )

    @field_validator("max_demand_score")
    @classmethod
    def validate_score_range(cls, v: Optional[float], info) -> Optional[float]:
        """确保最高分数大于最低分数。"""
        if v is not None and info.data.get("min_demand_score") is not None:
            if v < info.data["min_demand_score"]:
                raise ValueError("max_demand_score must be >= min_demand_score")
        return v


class SkillWithGapScore(SkillResponse):
    """
    带需求-供给差距分析的技能响应。

    扩展的 schema,包含针对特定行业背景的差距分数计算。

    Attributes:
        gap_score: 计算的需求-供给差距分数
        gap_score_breakdown: 差距分数的组成部分
        industry_id: 差距分数的行业背景
        industry_name: 行业名称
        forecast: 预测的未来差距分数
    """

    gap_score: float = Field(
        ge=0,
        le=100,
        description="需求-供给差距分数(0-100)",
        examples=[68.5],
    )
    gap_score_breakdown: Optional[dict] = Field(
        default=None,
        description="差距分数计算的组成部分",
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
        description="差距分数的行业背景",
    )
    industry_name: Optional[str] = Field(
        default=None,
        description="行业名称",
        examples=["FinTech"],
    )
    forecast: Optional[dict] = Field(
        default=None,
        description="预测的未来差距分数",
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
    技能趋势数据点。

    表示特定时间点的技能需求指标。
    """

    date: datetime = Field(
        description="数据点的日期",
    )
    mention_count: int = Field(
        ge=0,
        description="该日期的提及次数",
    )
    demand_score: float = Field(
        ge=0,
        le=100,
        description="该日期的需求分数",
    )
    source_breakdown: Optional[dict] = Field(
        default=None,
        description="按来源类型的提及次数",
        examples=[{"jobs": 100, "papers": 50, "patents": 10}],
    )


class SkillComparisonRequest(BaseModel):
    """
    比较多个技能的请求 schema。
    """

    skill_ids: List[int] = Field(
        min_length=2,
        max_length=10,
        description="要比较的技能 ID 列表(2-10个)",
    )
    industry_id: Optional[int] = Field(
        default=None,
        description="用于比较的可选行业背景",
    )
    time_range_days: int = Field(
        default=365,
        ge=30,
        le=1825,
        description="趋势比较的时间范围(30-1825天)",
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
    两个技能之间的关系。

    表示技能知识图谱中的边。
    """

    source_skill_id: int = Field(
        description="源技能 ID",
    )
    target_skill_id: int = Field(
        description="目标技能 ID",
    )
    relationship_type: str = Field(
        description="关系类型",
        examples=["prerequisite", "related", "specialization"],
    )
    strength: float = Field(
        ge=0,
        le=1,
        description="关系强度(0-1)",
        examples=[0.85],
    )
