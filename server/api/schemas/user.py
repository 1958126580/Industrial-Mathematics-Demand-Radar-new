"""
IMDRS V2.0 User Schemas

This module defines Pydantic models for user-related API operations:
- User registration (create)
- User profile updates
- User responses
- User preferences and skills

Users are central entities that can have skills, belong to workspaces,
and receive personalized recommendations.
"""

from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, EmailStr, Field, field_validator


class UserBase(BaseModel):
    """
    Base user schema with common fields.

    This is the parent schema for user create and update operations.
    """

    email: EmailStr = Field(
        description="User's email address (used for login)",
        examples=["john.doe@example.com"],
    )
    full_name: str = Field(
        min_length=2,
        max_length=100,
        description="User's full name",
        examples=["John Doe"],
    )
    organization: Optional[str] = Field(
        default=None,
        max_length=200,
        description="User's organization or company",
        examples=["Acme Corporation"],
    )
    job_title: Optional[str] = Field(
        default=None,
        max_length=100,
        description="User's job title or position",
        examples=["Data Scientist"],
    )
    bio: Optional[str] = Field(
        default=None,
        max_length=1000,
        description="Short biography or description",
        examples=["Passionate about applied mathematics and data science"],
    )


class UserCreate(UserBase):
    """
    User registration schema.

    Contains all fields needed to create a new user account.

    Attributes:
        email: User's email address
        full_name: User's full name
        password: Account password (min 8 characters)
        confirm_password: Password confirmation
        interests: List of mathematical interest areas
    """

    password: str = Field(
        min_length=8,
        max_length=128,
        description="Account password (min 8 characters)",
    )
    confirm_password: str = Field(
        min_length=8,
        max_length=128,
        description="Password confirmation",
    )
    interests: Optional[List[str]] = Field(
        default=None,
        max_length=20,
        description="List of mathematical interest areas",
        examples=[["machine learning", "optimization", "statistics"]],
    )

    @field_validator("confirm_password")
    @classmethod
    def passwords_match(cls, v: str, info) -> str:
        """Validate that password and confirmation match."""
        if "password" in info.data and v != info.data["password"]:
            raise ValueError("Passwords do not match")
        return v

    @field_validator("password")
    @classmethod
    def validate_password_strength(cls, v: str) -> str:
        """
        Validate password meets security requirements.

        Requirements:
        - At least one uppercase letter
        - At least one lowercase letter
        - At least one digit
        - At least one special character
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
    User profile update schema.

    All fields are optional - only provided fields will be updated.

    Attributes:
        full_name: Updated full name
        organization: Updated organization
        job_title: Updated job title
        bio: Updated biography
        interests: Updated list of interests
        notification_preferences: Email notification settings
    """

    full_name: Optional[str] = Field(
        default=None,
        min_length=2,
        max_length=100,
        description="Updated full name",
    )
    organization: Optional[str] = Field(
        default=None,
        max_length=200,
        description="Updated organization",
    )
    job_title: Optional[str] = Field(
        default=None,
        max_length=100,
        description="Updated job title",
    )
    bio: Optional[str] = Field(
        default=None,
        max_length=1000,
        description="Updated biography",
    )
    interests: Optional[List[str]] = Field(
        default=None,
        max_length=20,
        description="Updated list of interests",
    )
    notification_preferences: Optional[dict] = Field(
        default=None,
        description="Email notification preferences",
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
    User skill entry schema.

    Represents a skill that a user has, with proficiency level.

    Attributes:
        skill_id: Reference to the skill entity
        skill_name: Display name of the skill
        proficiency_level: Self-assessed proficiency (1-5)
        years_experience: Years of experience with this skill
        last_used: When the skill was last used professionally
    """

    skill_id: int = Field(
        description="Skill entity ID",
    )
    skill_name: str = Field(
        description="Display name of the skill",
        examples=["Linear Algebra"],
    )
    proficiency_level: int = Field(
        ge=1,
        le=5,
        description="Self-assessed proficiency level (1-5)",
        examples=[4],
    )
    years_experience: Optional[float] = Field(
        default=None,
        ge=0,
        le=50,
        description="Years of experience with this skill",
        examples=[3.5],
    )
    last_used: Optional[datetime] = Field(
        default=None,
        description="When the skill was last used",
    )


class UserResponse(BaseModel):
    """
    User response schema.

    Returned when fetching user information. Excludes sensitive data like passwords.

    Attributes:
        id: Unique user identifier
        email: User's email address
        full_name: User's full name
        organization: User's organization
        job_title: User's job title
        bio: User biography
        role: User's role (basic, premium, admin)
        is_active: Whether the account is active
        skills: List of user's skills with proficiency
        interests: List of mathematical interests
        created_at: Account creation timestamp
        updated_at: Last update timestamp
    """

    id: int = Field(
        description="Unique user identifier",
        examples=[1],
    )
    email: EmailStr = Field(
        description="User's email address",
        examples=["john.doe@example.com"],
    )
    full_name: str = Field(
        description="User's full name",
        examples=["John Doe"],
    )
    organization: Optional[str] = Field(
        default=None,
        description="User's organization",
        examples=["Acme Corporation"],
    )
    job_title: Optional[str] = Field(
        default=None,
        description="User's job title",
        examples=["Data Scientist"],
    )
    bio: Optional[str] = Field(
        default=None,
        description="User biography",
    )
    role: str = Field(
        default="basic",
        description="User's role (basic, premium, admin)",
        examples=["basic"],
    )
    is_active: bool = Field(
        default=True,
        description="Whether the account is active",
    )
    skills: Optional[List[UserSkill]] = Field(
        default=None,
        description="List of user's skills",
    )
    interests: Optional[List[str]] = Field(
        default=None,
        description="List of mathematical interests",
    )
    created_at: datetime = Field(
        description="Account creation timestamp",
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
    Extended user profile schema.

    Includes additional computed fields for the user's dashboard.

    Attributes:
        skill_count: Total number of skills in profile
        workspace_count: Number of workspaces user belongs to
        alert_count: Number of active alerts
        recommendation_score: Overall profile match score
    """

    skill_count: int = Field(
        default=0,
        description="Total number of skills in profile",
    )
    workspace_count: int = Field(
        default=0,
        description="Number of workspaces user belongs to",
    )
    alert_count: int = Field(
        default=0,
        description="Number of active alerts",
    )
    recommendation_score: Optional[float] = Field(
        default=None,
        ge=0,
        le=100,
        description="Overall profile-to-market match score",
    )

    class Config:
        from_attributes = True


class UserSkillUpdate(BaseModel):
    """
    Schema for updating a user's skill.

    Used when users add or modify skills in their profile.
    """

    skill_id: int = Field(
        description="ID of the skill to add/update",
    )
    proficiency_level: int = Field(
        ge=1,
        le=5,
        description="Self-assessed proficiency level (1-5)",
    )
    years_experience: Optional[float] = Field(
        default=None,
        ge=0,
        le=50,
        description="Years of experience with this skill",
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
    Schema for bulk updating user skills.

    Allows adding multiple skills at once, e.g., from resume parsing.
    """

    skills: List[UserSkillUpdate] = Field(
        min_length=1,
        max_length=50,
        description="List of skills to add/update (max 50)",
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
