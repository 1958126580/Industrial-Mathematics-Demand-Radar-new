"""
IMDRS V2.0 用户 Schemas

本模块定义了与用户相关的 API 操作的 Pydantic 模型:
- 用户注册(创建)
- 用户资料更新
- 用户响应
- 用户偏好和技能

用户是可以拥有技能、属于工作空间并接收个性化推荐的核心实体。
"""

from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, EmailStr, Field, field_validator


class UserBase(BaseModel):
    """
    具有公共字段的基础用户 schema。

    这是用户创建和更新操作的父 schema。
    """

    email: EmailStr = Field(
        description="用户的邮箱地址(用于登录)",
        examples=["john.doe@example.com"],
    )
    full_name: str = Field(
        min_length=2,
        max_length=100,
        description="用户的全名",
        examples=["John Doe"],
    )
    organization: Optional[str] = Field(
        default=None,
        max_length=200,
        description="用户的组织或公司",
        examples=["Acme Corporation"],
    )
    job_title: Optional[str] = Field(
        default=None,
        max_length=100,
        description="用户的职位或职称",
        examples=["Data Scientist"],
    )
    bio: Optional[str] = Field(
        default=None,
        max_length=1000,
        description="简短的个人简介或描述",
        examples=["Passionate about applied mathematics and data science"],
    )


class UserCreate(UserBase):
    """
    用户注册 schema。

    包含创建新用户账户所需的所有字段。

    Attributes:
        email: 用户的邮箱地址
        full_name: 用户的全名
        password: 账户密码(最少8个字符)
        confirm_password: 密码确认
        interests: 数学兴趣领域列表
    """

    password: str = Field(
        min_length=8,
        max_length=128,
        description="账户密码(最少8个字符)",
    )
    confirm_password: str = Field(
        min_length=8,
        max_length=128,
        description="密码确认",
    )
    interests: Optional[List[str]] = Field(
        default=None,
        max_length=20,
        description="数学兴趣领域列表",
        examples=[["machine learning", "optimization", "statistics"]],
    )

    @field_validator("confirm_password")
    @classmethod
    def passwords_match(cls, v: str, info) -> str:
        """验证密码和确认密码是否匹配。"""
        if "password" in info.data and v != info.data["password"]:
            raise ValueError("Passwords do not match")
        return v

    @field_validator("password")
    @classmethod
    def validate_password_strength(cls, v: str) -> str:
        """
        验证密码是否符合安全要求。

        要求:
        - 至少一个大写字母
        - 至少一个小写字母
        - 至少一个数字
        - 至少一个特殊字符
        """
        if not any(c.isupper() for c in v):
            raise ValueError("Password must contain at least one uppercase letter")
        if not any(c.islower() for c in v):
            raise ValueError("Password must contain at least one lowercase letter")
        if not any(c.isdigit() for c in v):
            raise ValueError("Password must contain at least one digit")
        if not any(c in "!@#$%^&*()_+-=[]{}|;:,.<>?" for c in v):
            raise ValueError("Password must contain at least one special character")
        return v

    class Config:
        json_schema_extra = {
            "example": {
                "email": "john.doe@example.com",
                "full_name": "John Doe",
                "password": "SecurePass123!",
                "confirm_password": "SecurePass123!",
                "organization": "Acme Corporation",
                "job_title": "Data Scientist",
                "interests": ["machine learning", "optimization"],
            }
        }


class UserUpdate(BaseModel):
    """
    用户资料更新 schema。

    所有字段都是可选的 - 只会更新提供的字段。

    Attributes:
        full_name: 更新的全名
        organization: 更新的组织
        job_title: 更新的职位
        bio: 更新的个人简介
        interests: 更新的兴趣列表
        notification_preferences: 邮件通知设置
    """

    full_name: Optional[str] = Field(
        default=None,
        min_length=2,
        max_length=100,
        description="更新的全名",
    )
    organization: Optional[str] = Field(
        default=None,
        max_length=200,
        description="更新的组织",
    )
    job_title: Optional[str] = Field(
        default=None,
        max_length=100,
        description="更新的职位",
    )
    bio: Optional[str] = Field(
        default=None,
        max_length=1000,
        description="更新的个人简介",
    )
    interests: Optional[List[str]] = Field(
        default=None,
        max_length=20,
        description="更新的兴趣列表",
    )
    notification_preferences: Optional[dict] = Field(
        default=None,
        description="邮件通知偏好设置",
        examples=[{"weekly_digest": True, "alert_notifications": True}],
    )

    class Config:
        json_schema_extra = {
            "example": {
                "full_name": "John Doe Jr.",
                "job_title": "Senior Data Scientist",
                "bio": "Updated bio with more experience",
            }
        }


class UserSkill(BaseModel):
    """
    用户技能条目 schema。

    表示用户拥有的技能及其熟练程度。

    Attributes:
        skill_id: 技能实体的引用
        skill_name: 技能的显示名称
        proficiency_level: 自评熟练程度(1-5)
        years_experience: 该技能的工作年限
        last_used: 该技能最后一次在专业领域使用的时间
    """

    skill_id: int = Field(
        description="技能实体 ID",
    )
    skill_name: str = Field(
        description="技能的显示名称",
        examples=["Linear Algebra"],
    )
    proficiency_level: int = Field(
        ge=1,
        le=5,
        description="自评熟练程度(1-5)",
        examples=[4],
    )
    years_experience: Optional[float] = Field(
        default=None,
        ge=0,
        le=50,
        description="该技能的工作年限",
        examples=[3.5],
    )
    last_used: Optional[datetime] = Field(
        default=None,
        description="技能最后使用时间",
    )


class UserResponse(BaseModel):
    """
    用户响应 schema。

    获取用户信息时返回。不包括敏感数据如密码。

    Attributes:
        id: 唯一用户标识符
        email: 用户的邮箱地址
        full_name: 用户的全名
        organization: 用户的组织
        job_title: 用户的职位
        bio: 用户个人简介
        role: 用户的角色(basic, premium, admin)
        is_active: 账户是否活跃
        skills: 用户的技能及熟练程度列表
        interests: 数学兴趣列表
        created_at: 账户创建时间戳
        updated_at: 最后更新时间戳
    """

    id: int = Field(
        description="唯一用户标识符",
        examples=[1],
    )
    email: EmailStr = Field(
        description="用户的邮箱地址",
        examples=["john.doe@example.com"],
    )
    full_name: str = Field(
        description="用户的全名",
        examples=["John Doe"],
    )
    organization: Optional[str] = Field(
        default=None,
        description="用户的组织",
        examples=["Acme Corporation"],
    )
    job_title: Optional[str] = Field(
        default=None,
        description="用户的职位",
        examples=["Data Scientist"],
    )
    bio: Optional[str] = Field(
        default=None,
        description="用户个人简介",
    )
    role: str = Field(
        default="basic",
        description="用户的角色(basic, premium, admin)",
        examples=["basic"],
    )
    is_active: bool = Field(
        default=True,
        description="账户是否活跃",
    )
    skills: Optional[List[UserSkill]] = Field(
        default=None,
        description="用户的技能列表",
    )
    interests: Optional[List[str]] = Field(
        default=None,
        description="数学兴趣列表",
    )
    created_at: datetime = Field(
        description="账户创建时间戳",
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
                "email": "john.doe@example.com",
                "full_name": "John Doe",
                "organization": "Acme Corporation",
                "job_title": "Data Scientist",
                "role": "basic",
                "is_active": True,
                "interests": ["machine learning", "optimization"],
                "created_at": "2024-01-01T00:00:00Z",
            }
        }


class UserProfile(UserResponse):
    """
    扩展的用户资料 schema。

    包括用于用户仪表板的额外计算字段。

    Attributes:
        skill_count: 资料中的技能总数
        workspace_count: 用户所属的工作空间数量
        alert_count: 活跃警报的数量
        recommendation_score: 整体资料匹配分数
    """

    skill_count: int = Field(
        default=0,
        description="资料中的技能总数",
    )
    workspace_count: int = Field(
        default=0,
        description="用户所属的工作空间数量",
    )
    alert_count: int = Field(
        default=0,
        description="活跃警报的数量",
    )
    recommendation_score: Optional[float] = Field(
        default=None,
        ge=0,
        le=100,
        description="资料与市场的整体匹配分数",
    )

    class Config:
        from_attributes = True


class UserSkillUpdate(BaseModel):
    """
    更新用户技能的 schema。

    用于用户在其资料中添加或修改技能。
    """

    skill_id: int = Field(
        description="要添加/更新的技能 ID",
    )
    proficiency_level: int = Field(
        ge=1,
        le=5,
        description="自评熟练程度(1-5)",
    )
    years_experience: Optional[float] = Field(
        default=None,
        ge=0,
        le=50,
        description="该技能的工作年限",
    )

    class Config:
        json_schema_extra = {
            "example": {
                "skill_id": 42,
                "proficiency_level": 4,
                "years_experience": 2.5,
            }
        }


class UserSkillBulkUpdate(BaseModel):
    """
    批量更新用户技能的 schema。

    允许一次性添加多个技能,例如从简历解析。
    """

    skills: List[UserSkillUpdate] = Field(
        min_length=1,
        max_length=50,
        description="要添加/更新的技能列表(最多50个)",
    )

    class Config:
        json_schema_extra = {
            "example": {
                "skills": [
                    {"skill_id": 42, "proficiency_level": 4, "years_experience": 2.5},
                    {"skill_id": 15, "proficiency_level": 3},
                ]
            }
        }
