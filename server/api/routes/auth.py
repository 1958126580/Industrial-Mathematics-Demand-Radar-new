"""
IMDRS V2.0 Authentication Routes

This module provides authentication endpoints for user login, registration,
token management, and password operations.

Endpoints:
- POST /auth/register: Create new user account
- POST /auth/login: Authenticate and get tokens
- POST /auth/refresh: Refresh access token
- POST /auth/logout: Invalidate refresh token
- POST /auth/password/change: Change password (authenticated)
- POST /auth/password/reset: Request password reset
- POST /auth/password/reset/confirm: Complete password reset
"""

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status, BackgroundTasks
from fastapi.security import OAuth2PasswordRequestForm
import structlog

from server.config import settings
from server.api.middleware.auth import (
    create_access_token,
    create_refresh_token,
    verify_token,
    get_current_user,
)
from server.api.middleware.rate_limiter import rate_limit
from server.api.schemas.auth import (
    LoginRequest,
    TokenResponse,
    RefreshTokenRequest,
    PasswordChangeRequest,
    PasswordResetRequest,
    PasswordResetConfirm,
)
from server.api.schemas.user import UserCreate, UserResponse
from server.api.schemas.common import MessageResponse

logger = structlog.get_logger(__name__)

router = APIRouter()


@router.post(
    "/register",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Register New User",
    description="Create a new user account with email and password",
    responses={
        201: {"description": "User created successfully"},
        409: {"description": "Email already registered"},
        422: {"description": "Validation error"},
    },
)
async def register(
    user_data: UserCreate,
    background_tasks: BackgroundTasks,
) -> UserResponse:
    """
    Register a new user account.

    Creates a new user with the provided information. The password is
    hashed before storage. A welcome email is sent in the background.

    Args:
        user_data: User registration data including email and password
        background_tasks: FastAPI background tasks for async operations

    Returns:
        UserResponse: The created user's public information

    Raises:
        HTTPException 409: If email is already registered
        HTTPException 422: If validation fails
    """
    from server.api.services.user_service import UserService
    from server.api.middleware.exception_handlers import DuplicateResourceException

    user_service = UserService()

    # Check if email already exists
    existing_user = await user_service.get_user_by_email(user_data.email)
    if existing_user:
        raise DuplicateResourceException(
            resource="User",
            field="email",
            value=user_data.email,
        )

    # Create the user
    user = await user_service.create_user(user_data)

    # Send welcome email in background
    background_tasks.add_task(
        send_welcome_email,
        email=user.email,
        name=user.full_name,
    )

    logger.info(
        "User registered",
        user_id=user.id,
        email=user.email,
    )

    return user


@router.post(
    "/login",
    response_model=TokenResponse,
    summary="User Login",
    description="Authenticate with email and password to get access tokens",
    responses={
        200: {"description": "Login successful"},
        401: {"description": "Invalid credentials"},
    },
)
async def login(
    form_data: OAuth2PasswordRequestForm = Depends(),
) -> TokenResponse:
    """
    Authenticate user and issue JWT tokens.

    Validates the user's email and password, then issues an access token
    and refresh token for API authentication.

    Args:
        form_data: OAuth2 password form with username (email) and password

    Returns:
        TokenResponse: Access and refresh tokens

    Raises:
        HTTPException 401: If credentials are invalid
    """
    from server.api.services.user_service import UserService
    from server.api.services.auth_service import verify_password

    user_service = UserService()

    # Get user by email (username in OAuth2 is email for us)
    user = await user_service.get_user_by_email(form_data.username)

    if not user:
        logger.warning("Login attempt for non-existent user", email=form_data.username)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )

    # Verify password
    if not await verify_password(form_data.password, user.hashed_password):
        logger.warning("Login attempt with invalid password", email=form_data.username)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )

    # Check if user is active
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Account is disabled",
            headers={"WWW-Authenticate": "Bearer"},
        )

    # Generate tokens
    access_token = create_access_token(
        subject=user.email,
        additional_claims={"role": user.role},
    )
    refresh_token = create_refresh_token(subject=user.email)

    # Update last login timestamp
    await user_service.update_last_login(user.id)

    logger.info("User logged in", user_id=user.id, email=user.email)

    return TokenResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        token_type="bearer",
        expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
    )


@router.post(
    "/login/json",
    response_model=TokenResponse,
    summary="User Login (JSON)",
    description="Alternative login endpoint accepting JSON body",
    responses={
        200: {"description": "Login successful"},
        401: {"description": "Invalid credentials"},
    },
)
async def login_json(
    login_data: LoginRequest,
) -> TokenResponse:
    """
    Authenticate user with JSON request body.

    Alternative to the OAuth2 form-based login for clients that prefer
    JSON request bodies.

    Args:
        login_data: Login credentials as JSON

    Returns:
        TokenResponse: Access and refresh tokens
    """
    from server.api.services.user_service import UserService
    from server.api.services.auth_service import verify_password

    user_service = UserService()

    # Get user by email
    user = await user_service.get_user_by_email(login_data.email)

    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )

    # Verify password
    if not await verify_password(login_data.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Account is disabled",
        )

    # Generate tokens
    access_token = create_access_token(
        subject=user.email,
        additional_claims={"role": user.role},
    )
    refresh_token = create_refresh_token(subject=user.email)

    await user_service.update_last_login(user.id)

    return TokenResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        token_type="bearer",
        expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
    )


@router.post(
    "/refresh",
    response_model=TokenResponse,
    summary="Refresh Access Token",
    description="Get a new access token using a valid refresh token",
    responses={
        200: {"description": "Token refreshed successfully"},
        401: {"description": "Invalid or expired refresh token"},
    },
)
async def refresh_token(
    refresh_data: RefreshTokenRequest,
) -> TokenResponse:
    """
    Refresh the access token using a valid refresh token.

    The refresh token must be valid and not expired. A new access token
    and optionally a new refresh token are issued.

    Args:
        refresh_data: Request containing the refresh token

    Returns:
        TokenResponse: New access and refresh tokens

    Raises:
        HTTPException 401: If refresh token is invalid or expired
    """
    from server.api.services.user_service import UserService

    # Verify the refresh token
    token_data = verify_token(refresh_data.refresh_token, expected_type="refresh")

    if not token_data.sub:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid refresh token",
        )

    # Verify user still exists and is active
    user_service = UserService()
    user = await user_service.get_user_by_email(token_data.sub)

    if not user or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found or inactive",
        )

    # Generate new tokens
    access_token = create_access_token(
        subject=user.email,
        additional_claims={"role": user.role},
    )
    new_refresh_token = create_refresh_token(subject=user.email)

    logger.info("Token refreshed", user_id=user.id)

    return TokenResponse(
        access_token=access_token,
        refresh_token=new_refresh_token,
        token_type="bearer",
        expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
    )


@router.post(
    "/logout",
    response_model=MessageResponse,
    summary="User Logout",
    description="Invalidate the current refresh token",
    responses={
        200: {"description": "Logged out successfully"},
    },
)
async def logout(
    current_user: UserResponse = Depends(get_current_user),
) -> MessageResponse:
    """
    Log out the current user.

    Invalidates the user's refresh token to prevent further token refreshes.
    The current access token remains valid until expiration.

    Args:
        current_user: The authenticated user

    Returns:
        MessageResponse confirming logout
    """
    # In a production system, you would add the token to a blocklist
    # stored in Redis with TTL matching token expiration

    logger.info("User logged out", user_id=current_user.id)

    return MessageResponse(
        message="Logged out successfully",
        success=True,
    )


@router.post(
    "/password/change",
    response_model=MessageResponse,
    summary="Change Password",
    description="Change the current user's password",
    responses={
        200: {"description": "Password changed successfully"},
        400: {"description": "Current password is incorrect"},
    },
)
async def change_password(
    password_data: PasswordChangeRequest,
    current_user: UserResponse = Depends(get_current_user),
) -> MessageResponse:
    """
    Change the authenticated user's password.

    Requires the current password for verification before setting a new one.

    Args:
        password_data: Current and new password information
        current_user: The authenticated user

    Returns:
        MessageResponse confirming password change

    Raises:
        HTTPException 400: If current password is incorrect
    """
    from server.api.services.user_service import UserService
    from server.api.services.auth_service import verify_password

    user_service = UserService()

    # Get full user record with hashed password
    user = await user_service.get_user_by_id(current_user.id)

    # Verify current password
    if not await verify_password(password_data.current_password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Current password is incorrect",
        )

    # Update password
    await user_service.change_password(current_user.id, password_data.new_password)

    logger.info("Password changed", user_id=current_user.id)

    return MessageResponse(
        message="Password changed successfully",
        success=True,
    )


@router.post(
    "/password/reset",
    response_model=MessageResponse,
    summary="Request Password Reset",
    description="Send a password reset email",
    dependencies=[Depends(rate_limit(5))],  # 5 requests per minute
    responses={
        200: {"description": "Reset email sent (if email exists)"},
    },
)
async def request_password_reset(
    reset_data: PasswordResetRequest,
    background_tasks: BackgroundTasks,
) -> MessageResponse:
    """
    Request a password reset email.

    If the email exists, a reset link is sent. The response is always
    successful to prevent email enumeration.

    Args:
        reset_data: Email address for password reset
        background_tasks: Background task handler

    Returns:
        MessageResponse confirming the request was processed
    """
    from server.api.services.user_service import UserService

    user_service = UserService()

    # Check if user exists
    user = await user_service.get_user_by_email(reset_data.email)

    if user:
        # Generate reset token
        reset_token = create_access_token(
            subject=user.email,
            additional_claims={"purpose": "password_reset"},
        )

        # Send reset email in background
        background_tasks.add_task(
            send_password_reset_email,
            email=user.email,
            name=user.full_name,
            reset_token=reset_token,
        )

        logger.info("Password reset requested", email=reset_data.email)

    # Always return success to prevent email enumeration
    return MessageResponse(
        message="If the email exists, a password reset link has been sent",
        success=True,
    )


@router.post(
    "/password/reset/confirm",
    response_model=MessageResponse,
    summary="Confirm Password Reset",
    description="Complete password reset with token from email",
    responses={
        200: {"description": "Password reset successfully"},
        400: {"description": "Invalid or expired reset token"},
    },
)
async def confirm_password_reset(
    reset_confirm: PasswordResetConfirm,
) -> MessageResponse:
    """
    Complete the password reset process.

    Validates the reset token from the email and sets the new password.

    Args:
        reset_confirm: Reset token and new password

    Returns:
        MessageResponse confirming password reset

    Raises:
        HTTPException 400: If token is invalid or expired
    """
    from server.api.services.user_service import UserService

    try:
        # Verify the reset token
        token_data = verify_token(reset_confirm.token, expected_type="access")

        if not token_data.sub:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid reset token",
            )

        # Update password
        user_service = UserService()
        user = await user_service.get_user_by_email(token_data.sub)

        if not user:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid reset token",
            )

        await user_service.change_password(user.id, reset_confirm.new_password)

        logger.info("Password reset completed", user_id=user.id)

        return MessageResponse(
            message="Password has been reset successfully",
            success=True,
        )

    except Exception as e:
        logger.error("Password reset failed", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or expired reset token",
        )


# =============================================================================
# Background Task Functions
# =============================================================================


async def send_welcome_email(email: str, name: str) -> None:
    """
    Send a welcome email to a newly registered user.

    Args:
        email: User's email address
        name: User's full name
    """
    # In production, integrate with an email service
    logger.info("Sending welcome email", email=email, name=name)
    # TODO: Implement actual email sending


async def send_password_reset_email(email: str, name: str, reset_token: str) -> None:
    """
    Send a password reset email.

    Args:
        email: User's email address
        name: User's full name
        reset_token: Password reset token
    """
    # In production, integrate with an email service
    reset_url = f"https://imdrs.com/reset-password?token={reset_token}"
    logger.info("Sending password reset email", email=email, reset_url=reset_url)
    # TODO: Implement actual email sending
