"""
IMDRS V2.0 Authentication Middleware

This module provides JWT-based authentication middleware for securing API endpoints.
It includes:
- OAuth2 password bearer scheme for token extraction
- Token validation and decoding
- User retrieval from database based on token claims
- Permission checking utilities

Usage:
    from server.api.middleware.auth import get_current_user

    @router.get("/protected")
    async def protected_route(user: User = Depends(get_current_user)):
        return {"message": f"Hello, {user.email}"}
"""

from datetime import datetime, timedelta, timezone
from typing import Optional

from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from jose import JWTError, jwt
from pydantic import ValidationError

from server.config import settings
from server.api.schemas.auth import TokenPayload
from server.api.schemas.user import UserResponse


# OAuth2 scheme for extracting bearer tokens from Authorization header
oauth2_scheme = OAuth2PasswordBearer(
    tokenUrl=f"{settings.API_PREFIX}/auth/login",
    auto_error=True,
)

# Optional OAuth2 scheme that doesn't raise errors for missing tokens
oauth2_scheme_optional = OAuth2PasswordBearer(
    tokenUrl=f"{settings.API_PREFIX}/auth/login",
    auto_error=False,
)


def create_access_token(
    subject: str,
    expires_delta: Optional[timedelta] = None,
    additional_claims: Optional[dict] = None,
) -> str:
    """
    Create a JWT access token for a user.

    This function generates a signed JWT token containing the user identifier
    and optional additional claims. The token is signed using the configured
    secret key and algorithm.

    Args:
        subject: The subject of the token (typically user ID or email)
        expires_delta: Optional custom expiration time. If not provided,
                      uses the configured ACCESS_TOKEN_EXPIRE_MINUTES
        additional_claims: Optional dict of additional claims to include

    Returns:
        str: The encoded JWT token string

    Example:
        >>> token = create_access_token("user@example.com")
        >>> token = create_access_token(
        ...     "user@example.com",
        ...     expires_delta=timedelta(hours=2),
        ...     additional_claims={"role": "admin"}
        ... )
    """
    # Calculate expiration time
    if expires_delta:
        expire = datetime.now(timezone.utc) + expires_delta
    else:
        expire = datetime.now(timezone.utc) + timedelta(
            minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES
        )

    # Build the token payload
    to_encode = {
        "sub": subject,
        "exp": expire,
        "iat": datetime.now(timezone.utc),
        "type": "access",
    }

    # Add any additional claims
    if additional_claims:
        to_encode.update(additional_claims)

    # Encode and sign the token
    encoded_jwt = jwt.encode(
        to_encode,
        settings.SECRET_KEY,
        algorithm=settings.ALGORITHM,
    )

    return encoded_jwt


def create_refresh_token(
    subject: str,
    expires_delta: Optional[timedelta] = None,
) -> str:
    """
    Create a JWT refresh token for a user.

    Refresh tokens have a longer lifespan and are used to obtain new
    access tokens without requiring the user to log in again.

    Args:
        subject: The subject of the token (typically user ID)
        expires_delta: Optional custom expiration time. If not provided,
                      uses the configured REFRESH_TOKEN_EXPIRE_DAYS

    Returns:
        str: The encoded JWT refresh token string
    """
    # Calculate expiration time
    if expires_delta:
        expire = datetime.now(timezone.utc) + expires_delta
    else:
        expire = datetime.now(timezone.utc) + timedelta(
            days=settings.REFRESH_TOKEN_EXPIRE_DAYS
        )

    # Build the token payload
    to_encode = {
        "sub": subject,
        "exp": expire,
        "iat": datetime.now(timezone.utc),
        "type": "refresh",
    }

    # Encode and sign the token
    encoded_jwt = jwt.encode(
        to_encode,
        settings.SECRET_KEY,
        algorithm=settings.ALGORITHM,
    )

    return encoded_jwt


def verify_token(token: str, expected_type: str = "access") -> TokenPayload:
    """
    Verify and decode a JWT token.

    This function validates the token signature, expiration, and type.
    It raises appropriate exceptions for invalid or expired tokens.

    Args:
        token: The JWT token string to verify
        expected_type: The expected token type ("access" or "refresh")

    Returns:
        TokenPayload: The decoded token payload

    Raises:
        HTTPException: If the token is invalid, expired, or wrong type
    """
    try:
        # Decode the token
        payload = jwt.decode(
            token,
            settings.SECRET_KEY,
            algorithms=[settings.ALGORITHM],
        )

        # Validate token type
        token_type = payload.get("type", "access")
        if token_type != expected_type:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail=f"Invalid token type. Expected {expected_type}",
                headers={"WWW-Authenticate": "Bearer"},
            )

        # Parse and validate the payload
        token_data = TokenPayload(**payload)

        # Check if token has expired (redundant with jwt.decode but explicit)
        if token_data.exp and datetime.now(timezone.utc) > token_data.exp:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Token has expired",
                headers={"WWW-Authenticate": "Bearer"},
            )

        return token_data

    except JWTError as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"Could not validate credentials: {str(e)}",
            headers={"WWW-Authenticate": "Bearer"},
        )
    except ValidationError as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"Invalid token payload: {str(e)}",
            headers={"WWW-Authenticate": "Bearer"},
        )


async def get_current_user(
    token: str = Depends(oauth2_scheme),
) -> UserResponse:
    """
    Dependency to get the current authenticated user.

    This dependency extracts the JWT token from the Authorization header,
    validates it, and retrieves the corresponding user from the database.

    Args:
        token: The JWT token extracted from the Authorization header

    Returns:
        UserResponse: The authenticated user's data

    Raises:
        HTTPException: If token is invalid or user doesn't exist

    Usage:
        @router.get("/me")
        async def get_profile(user: UserResponse = Depends(get_current_user)):
            return user
    """
    # Verify the token
    token_data = verify_token(token, expected_type="access")

    if token_data.sub is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Could not validate credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )

    # Get the user from database
    from server.api.services.user_service import UserService

    user_service = UserService()
    user = await user_service.get_user_by_email(token_data.sub)

    if user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found",
        )

    return user


async def get_current_active_user(
    current_user: UserResponse = Depends(get_current_user),
) -> UserResponse:
    """
    Dependency to get the current active (non-disabled) user.

    This is a stricter version of get_current_user that also verifies
    the user's account is active and not disabled.

    Args:
        current_user: The authenticated user from get_current_user

    Returns:
        UserResponse: The authenticated active user's data

    Raises:
        HTTPException: If user's account is disabled

    Usage:
        @router.post("/create")
        async def create_item(user: UserResponse = Depends(get_current_active_user)):
            # Only active users can create items
            pass
    """
    if not current_user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account is disabled",
        )

    return current_user


async def get_optional_user(
    token: Optional[str] = Depends(oauth2_scheme_optional),
) -> Optional[UserResponse]:
    """
    Dependency to optionally get the current user if authenticated.

    Unlike get_current_user, this dependency does not raise an error
    if no token is provided. It returns None for unauthenticated requests.
    This is useful for endpoints that work differently for authenticated
    vs unauthenticated users.

    Args:
        token: Optional JWT token from Authorization header

    Returns:
        UserResponse if authenticated, None otherwise

    Usage:
        @router.get("/public")
        async def public_endpoint(user: Optional[UserResponse] = Depends(get_optional_user)):
            if user:
                return {"message": f"Welcome back, {user.email}"}
            return {"message": "Welcome, guest"}
    """
    if token is None:
        return None

    try:
        return await get_current_user(token)
    except HTTPException:
        return None


def require_role(required_roles: list[str]):
    """
    Factory function to create a role-checking dependency.

    This function creates a dependency that verifies the current user
    has one of the required roles.

    Args:
        required_roles: List of role names that are allowed access

    Returns:
        A dependency function that validates user roles

    Usage:
        admin_required = require_role(["admin", "superadmin"])

        @router.delete("/{id}")
        async def delete_item(
            id: int,
            user: UserResponse = Depends(admin_required)
        ):
            pass
    """

    async def role_checker(
        current_user: UserResponse = Depends(get_current_active_user),
    ) -> UserResponse:
        """
        Verify the current user has one of the required roles.

        Args:
            current_user: The authenticated active user

        Returns:
            The user if they have the required role

        Raises:
            HTTPException: If user lacks required role
        """
        if current_user.role not in required_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Access denied. Required role: {required_roles}",
            )
        return current_user

    return role_checker


# Pre-defined role dependencies for common access patterns
require_admin = require_role(["admin", "superadmin"])
require_premium = require_role(["premium", "admin", "superadmin"])
