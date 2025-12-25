"""
IMDRS V2.0 认证 Schemas

本模块定义了与认证相关的请求和响应的 Pydantic 模型:
- 登录凭证
- JWT token 载荷和响应
- Token 刷新请求
- 密码修改请求
"""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, EmailStr, Field, field_validator


class LoginRequest(BaseModel):
    """
    登录请求 schema。

    用于通过邮箱和密码进行用户认证。

    Attributes:
        email: 用户的邮箱地址
        password: 用户的密码(不记录或以明文存储)
    """

    email: EmailStr = Field(
        description="用户的邮箱地址",
        examples=["user@example.com"],
    )
    password: str = Field(
        min_length=8,
        max_length=128,
        description="用户的密码(最少8个字符)",
        examples=["SecurePassword123!"],
    )

    class Config:
        json_schema_extra = {
            "example": {
                "email": "user@example.com",
                "password": "SecurePassword123!",
            }
        }


class TokenResponse(BaseModel):
    """
    JWT token 响应 schema。

    在成功认证后返回,包含访问令牌和刷新令牌。

    Attributes:
        access_token: 用于 API 认证的短期 JWT
        refresh_token: 用于获取新访问令牌的长期令牌
        token_type: Token 类型(始终为 "bearer")
        expires_in: 访问令牌过期时间(秒)
    """

    access_token: str = Field(
        description="用于 API 认证的 JWT 访问令牌",
    )
    refresh_token: str = Field(
        description="用于获取新访问令牌的 JWT 刷新令牌",
    )
    token_type: str = Field(
        default="bearer",
        description="Token 类型(始终为 'bearer')",
        examples=["bearer"],
    )
    expires_in: int = Field(
        description="访问令牌过期时间(秒)",
        examples=[1800],
    )

    class Config:
        json_schema_extra = {
            "example": {
                "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
                "refresh_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
                "token_type": "bearer",
                "expires_in": 1800,
            }
        }


class TokenPayload(BaseModel):
    """
    JWT token 载荷 schema。

    表示解码后的 JWT token 的内容。

    Attributes:
        sub: 主题(用户标识符,通常是邮箱)
        exp: 过期时间戳
        iat: 签发时间戳
        type: Token 类型(access 或 refresh)
        role: Token 中的可选用户角色
    """

    sub: Optional[str] = Field(
        default=None,
        description="主题(用户标识符)",
    )
    exp: Optional[datetime] = Field(
        default=None,
        description="过期时间戳",
    )
    iat: Optional[datetime] = Field(
        default=None,
        description="签发时间戳",
    )
    type: str = Field(
        default="access",
        description="Token 类型(access 或 refresh)",
    )
    role: Optional[str] = Field(
        default=None,
        description="Token 中的用户角色",
    )


class RefreshTokenRequest(BaseModel):
    """
    Token 刷新请求 schema。

    用于使用有效的刷新令牌获取新的访问令牌。

    Attributes:
        refresh_token: 要使用的刷新令牌
    """

    refresh_token: str = Field(
        description="有效的刷新令牌",
        examples=["eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..."],
    )

    class Config:
        json_schema_extra = {
            "example": {
                "refresh_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
            }
        }


class PasswordChangeRequest(BaseModel):
    """
    密码修改请求 schema。

    用于已认证用户修改其密码。

    Attributes:
        current_password: 用户的当前密码
        new_password: 要设置的新密码
        confirm_password: 新密码的确认
    """

    current_password: str = Field(
        min_length=8,
        max_length=128,
        description="当前密码",
    )
    new_password: str = Field(
        min_length=8,
        max_length=128,
        description="新密码(最少8个字符)",
    )
    confirm_password: str = Field(
        min_length=8,
        max_length=128,
        description="确认新密码",
    )

    @field_validator("confirm_password")
    @classmethod
    def passwords_match(cls, v: str, info) -> str:
        """验证新密码和确认密码是否匹配。"""
        if "new_password" in info.data and v != info.data["new_password"]:
            raise ValueError("Passwords do not match")
        return v

    @field_validator("new_password")
    @classmethod
    def validate_password_strength(cls, v: str) -> str:
        """
        验证密码强度要求。

        密码必须包含:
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
                "current_password": "OldPassword123!",
                "new_password": "NewSecurePass456@",
                "confirm_password": "NewSecurePass456@",
            }
        }


class PasswordResetRequest(BaseModel):
    """
    密码重置请求 schema(忘记密码)。

    通过向用户的邮箱发送重置链接来启动密码重置流程。

    Attributes:
        email: 要发送重置链接的邮箱地址
    """

    email: EmailStr = Field(
        description="用于密码重置的邮箱地址",
        examples=["user@example.com"],
    )

    class Config:
        json_schema_extra = {
            "example": {
                "email": "user@example.com",
            }
        }


class PasswordResetConfirm(BaseModel):
    """
    密码重置确认 schema。

    使用通过邮件收到的令牌完成密码重置流程。

    Attributes:
        token: 来自邮件的密码重置令牌
        new_password: 要设置的新密码
        confirm_password: 新密码的确认
    """

    token: str = Field(
        description="来自邮件的密码重置令牌",
    )
    new_password: str = Field(
        min_length=8,
        max_length=128,
        description="新密码",
    )
    confirm_password: str = Field(
        min_length=8,
        max_length=128,
        description="确认新密码",
    )

    @field_validator("confirm_password")
    @classmethod
    def passwords_match(cls, v: str, info) -> str:
        """验证密码是否匹配。"""
        if "new_password" in info.data and v != info.data["new_password"]:
            raise ValueError("Passwords do not match")
        return v

    class Config:
        json_schema_extra = {
            "example": {
                "token": "reset_token_from_email",
                "new_password": "NewSecurePass456@",
                "confirm_password": "NewSecurePass456@",
            }
        }
