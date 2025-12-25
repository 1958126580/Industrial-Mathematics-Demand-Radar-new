"""
IMDRS V2.0 Authentication Schemas

This module defines Pydantic models for authentication-related requests and responses:
- Login credentials
- JWT token payloads and responses
- Token refresh requests
- Password change requests
"""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, EmailStr, Field, field_validator


class LoginRequest(BaseModel):
    """
    Login request schema.

    Used for user authentication via email and password.

    Attributes:
        email: User's email address
        password: User's password (not logged or stored in plain text)
    """

    email: EmailStr = Field(
        description="User's email address",
        examples=["user@example.com"],
    )
    password: str = Field(
        min_length=8,
        max_length=128,
        description="User's password (min 8 characters)",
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
    JWT token response schema.

    Returned after successful authentication containing access and refresh tokens.

    Attributes:
        access_token: Short-lived JWT for API authentication
        refresh_token: Long-lived token for obtaining new access tokens
        token_type: Token type (always "bearer")
        expires_in: Access token expiration time in seconds
    """

    access_token: str = Field(
        description="JWT access token for API authentication",
    )
    refresh_token: str = Field(
        description="JWT refresh token for obtaining new access tokens",
    )
    token_type: str = Field(
        default="bearer",
        description="Token type (always 'bearer')",
        examples=["bearer"],
    )
    expires_in: int = Field(
        description="Access token expiration time in seconds",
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
    JWT token payload schema.

    Represents the decoded contents of a JWT token.

    Attributes:
        sub: Subject (user identifier, typically email)
        exp: Expiration timestamp
        iat: Issued at timestamp
        type: Token type (access or refresh)
        role: Optional user role from token
    """

    sub: Optional[str] = Field(
        default=None,
        description="Subject (user identifier)",
    )
    exp: Optional[datetime] = Field(
        default=None,
        description="Expiration timestamp",
    )
    iat: Optional[datetime] = Field(
        default=None,
        description="Issued at timestamp",
    )
    type: str = Field(
        default="access",
        description="Token type (access or refresh)",
    )
    role: Optional[str] = Field(
        default=None,
        description="User role from token",
    )


class RefreshTokenRequest(BaseModel):
    """
    Token refresh request schema.

    Used to obtain a new access token using a valid refresh token.

    Attributes:
        refresh_token: The refresh token to use
    """

    refresh_token: str = Field(
        description="Valid refresh token",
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
    Password change request schema.

    Used for authenticated users to change their password.

    Attributes:
        current_password: The user's current password
        new_password: The new password to set
        confirm_password: Confirmation of the new password
    """

    current_password: str = Field(
        min_length=8,
        max_length=128,
        description="Current password",
    )
    new_password: str = Field(
        min_length=8,
        max_length=128,
        description="New password (min 8 characters)",
    )
    confirm_password: str = Field(
        min_length=8,
        max_length=128,
        description="Confirm new password",
    )

    @field_validator("confirm_password")
    @classmethod
    def passwords_match(cls, v: str, info) -> str:
        """Validate that new password and confirmation match."""
        if "new_password" in info.data and v != info.data["new_password"]:
            raise ValueError("Passwords do not match")
        return v

    @field_validator("new_password")
    @classmethod
    def validate_password_strength(cls, v: str) -> str:
        """
        Validate password strength requirements.

        Password must contain:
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
                "current_password": "OldPassword123!",
                "new_password": "NewSecurePass456@",
                "confirm_password": "NewSecurePass456@",
            }
        }


class PasswordResetRequest(BaseModel):
    """
    Password reset request schema (forgot password).

    Initiates the password reset flow by sending a reset link to the user's email.

    Attributes:
        email: The email address to send the reset link to
    """

    email: EmailStr = Field(
        description="Email address for password reset",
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
    Password reset confirmation schema.

    Completes the password reset flow with the token received via email.

    Attributes:
        token: Password reset token from email
        new_password: New password to set
        confirm_password: Confirmation of new password
    """

    token: str = Field(
        description="Password reset token from email",
    )
    new_password: str = Field(
        min_length=8,
        max_length=128,
        description="New password",
    )
    confirm_password: str = Field(
        min_length=8,
        max_length=128,
        description="Confirm new password",
    )

    @field_validator("confirm_password")
    @classmethod
    def passwords_match(cls, v: str, info) -> str:
        """Validate that passwords match."""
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
