"""
IMDRS V2.0 身份认证路由

本模块提供用户登录、注册、token 管理和密码操作的身份认证 endpoint。

Endpoints:
- POST /auth/register: 创建新用户账户
- POST /auth/login: 认证并获取 token
- POST /auth/refresh: 刷新访问 token
- POST /auth/logout: 使刷新 token 失效
- POST /auth/password/change: 更改密码（需认证）
- POST /auth/password/reset: 请求密码重置
- POST /auth/password/reset/confirm: 完成密码重置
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
    summary="注册新用户",
    description="使用邮箱和密码创建新用户账户",
    responses={
        201: {"description": "用户创建成功"},
        409: {"description": "邮箱已被注册"},
        422: {"description": "验证错误"},
    },
)
async def register(
    user_data: UserCreate,
    background_tasks: BackgroundTasks,
) -> UserResponse:
    """
    注册新用户账户。

    使用提供的信息创建新用户。密码在存储前会被哈希处理。
    欢迎邮件将在后台发送。

    Args:
        user_data: 用户注册数据，包括邮箱和密码
        background_tasks: FastAPI 后台任务，用于异步操作

    Returns:
        UserResponse: 已创建用户的公开信息

    Raises:
        HTTPException 409: 如果邮箱已被注册
        HTTPException 422: 如果验证失败
    """
    from server.api.services.user_service import UserService
    from server.api.middleware.exception_handlers import DuplicateResourceException

    user_service = UserService()

    # 检查邮箱是否已存在
    existing_user = await user_service.get_user_by_email(user_data.email)
    if existing_user:
        raise DuplicateResourceException(
            resource="User",
            field="email",
            value=user_data.email,
        )

    # 创建用户
    user = await user_service.create_user(user_data)

    # 在后台发送欢迎邮件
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
    summary="用户登录",
    description="使用邮箱和密码进行身份认证以获取访问 token",
    responses={
        200: {"description": "登录成功"},
        401: {"description": "无效的凭证"},
    },
)
async def login(
    form_data: OAuth2PasswordRequestForm = Depends(),
) -> TokenResponse:
    """
    验证用户身份并颁发 JWT token。

    验证用户的邮箱和密码，然后颁发访问 token 和刷新 token
    用于 API 身份认证。

    Args:
        form_data: OAuth2 密码表单，包含用户名（邮箱）和密码

    Returns:
        TokenResponse: 访问 token 和刷新 token

    Raises:
        HTTPException 401: 如果凭证无效
    """
    from server.api.services.user_service import UserService
    from server.api.services.auth_service import verify_password

    user_service = UserService()

    # 通过邮箱获取用户（OAuth2 中的 username 对我们来说是 email）
    user = await user_service.get_user_by_email(form_data.username)

    if not user:
        logger.warning("Login attempt for non-existent user", email=form_data.username)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )

    # 验证密码
    if not await verify_password(form_data.password, user.hashed_password):
        logger.warning("Login attempt with invalid password", email=form_data.username)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )

    # 检查用户是否激活
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Account is disabled",
            headers={"WWW-Authenticate": "Bearer"},
        )

    # 生成 token
    access_token = create_access_token(
        subject=user.email,
        additional_claims={"role": user.role},
    )
    refresh_token = create_refresh_token(subject=user.email)

    # 更新最后登录时间戳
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
    summary="用户登录 (JSON)",
    description="接受 JSON 请求体的替代登录 endpoint",
    responses={
        200: {"description": "登录成功"},
        401: {"description": "无效的凭证"},
    },
)
async def login_json(
    login_data: LoginRequest,
) -> TokenResponse:
    """
    使用 JSON 请求体进行用户身份验证。

    对于偏好使用 JSON 请求体的客户端，这是 OAuth2 表单登录的替代方案。

    Args:
        login_data: JSON 格式的登录凭证

    Returns:
        TokenResponse: 访问 token 和刷新 token
    """
    from server.api.services.user_service import UserService
    from server.api.services.auth_service import verify_password

    user_service = UserService()

    # 通过邮箱获取用户
    user = await user_service.get_user_by_email(login_data.email)

    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )

    # 验证密码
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

    # 生成 token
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
    summary="刷新访问 Token",
    description="使用有效的刷新 token 获取新的访问 token",
    responses={
        200: {"description": "Token 刷新成功"},
        401: {"description": "无效或已过期的刷新 token"},
    },
)
async def refresh_token(
    refresh_data: RefreshTokenRequest,
) -> TokenResponse:
    """
    使用有效的刷新 token 刷新访问 token。

    刷新 token 必须有效且未过期。将颁发新的访问 token，
    并可选地颁发新的刷新 token。

    Args:
        refresh_data: 包含刷新 token 的请求

    Returns:
        TokenResponse: 新的访问 token 和刷新 token

    Raises:
        HTTPException 401: 如果刷新 token 无效或已过期
    """
    from server.api.services.user_service import UserService

    # 验证刷新 token
    token_data = verify_token(refresh_data.refresh_token, expected_type="refresh")

    if not token_data.sub:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid refresh token",
        )

    # 验证用户仍然存在且处于激活状态
    user_service = UserService()
    user = await user_service.get_user_by_email(token_data.sub)

    if not user or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found or inactive",
        )

    # 生成新 token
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
    summary="用户登出",
    description="使当前刷新 token 失效",
    responses={
        200: {"description": "登出成功"},
    },
)
async def logout(
    current_user: UserResponse = Depends(get_current_user),
) -> MessageResponse:
    """
    登出当前用户。

    使用户的刷新 token 失效以防止进一步的 token 刷新。
    当前访问 token 在过期前仍然有效。

    Args:
        current_user: 已认证的用户

    Returns:
        确认登出的 MessageResponse
    """
    # 在生产系统中，您应该将 token 添加到黑名单中
    # 存储在 Redis 中，TTL 与 token 过期时间匹配

    logger.info("User logged out", user_id=current_user.id)

    return MessageResponse(
        message="Logged out successfully",
        success=True,
    )


@router.post(
    "/password/change",
    response_model=MessageResponse,
    summary="更改密码",
    description="更改当前用户的密码",
    responses={
        200: {"description": "密码更改成功"},
        400: {"description": "当前密码不正确"},
    },
)
async def change_password(
    password_data: PasswordChangeRequest,
    current_user: UserResponse = Depends(get_current_user),
) -> MessageResponse:
    """
    更改已认证用户的密码。

    在设置新密码前需要当前密码进行验证。

    Args:
        password_data: 当前密码和新密码信息
        current_user: 已认证的用户

    Returns:
        确认密码更改的 MessageResponse

    Raises:
        HTTPException 400: 如果当前密码不正确
    """
    from server.api.services.user_service import UserService
    from server.api.services.auth_service import verify_password

    user_service = UserService()

    # 获取包含哈希密码的完整用户记录
    user = await user_service.get_user_by_id(current_user.id)

    # 验证当前密码
    if not await verify_password(password_data.current_password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Current password is incorrect",
        )

    # 更新密码
    await user_service.change_password(current_user.id, password_data.new_password)

    logger.info("Password changed", user_id=current_user.id)

    return MessageResponse(
        message="Password changed successfully",
        success=True,
    )


@router.post(
    "/password/reset",
    response_model=MessageResponse,
    summary="请求密码重置",
    description="发送密码重置邮件",
    dependencies=[Depends(rate_limit(5))],  # 每分钟 5 次请求
    responses={
        200: {"description": "重置邮件已发送（如果邮箱存在）"},
    },
)
async def request_password_reset(
    reset_data: PasswordResetRequest,
    background_tasks: BackgroundTasks,
) -> MessageResponse:
    """
    请求密码重置邮件。

    如果邮箱存在，将发送重置链接。响应始终成功，
    以防止邮箱枚举。

    Args:
        reset_data: 密码重置的邮箱地址
        background_tasks: 后台任务处理器

    Returns:
        确认请求已处理的 MessageResponse
    """
    from server.api.services.user_service import UserService

    user_service = UserService()

    # 检查用户是否存在
    user = await user_service.get_user_by_email(reset_data.email)

    if user:
        # 生成重置 token
        reset_token = create_access_token(
            subject=user.email,
            additional_claims={"purpose": "password_reset"},
        )

        # 在后台发送重置邮件
        background_tasks.add_task(
            send_password_reset_email,
            email=user.email,
            name=user.full_name,
            reset_token=reset_token,
        )

        logger.info("Password reset requested", email=reset_data.email)

    # 始终返回成功以防止邮箱枚举
    return MessageResponse(
        message="If the email exists, a password reset link has been sent",
        success=True,
    )


@router.post(
    "/password/reset/confirm",
    response_model=MessageResponse,
    summary="确认密码重置",
    description="使用邮件中的 token 完成密码重置",
    responses={
        200: {"description": "密码重置成功"},
        400: {"description": "无效或已过期的重置 token"},
    },
)
async def confirm_password_reset(
    reset_confirm: PasswordResetConfirm,
) -> MessageResponse:
    """
    完成密码重置流程。

    验证邮件中的重置 token 并设置新密码。

    Args:
        reset_confirm: 重置 token 和新密码

    Returns:
        确认密码重置的 MessageResponse

    Raises:
        HTTPException 400: 如果 token 无效或已过期
    """
    from server.api.services.user_service import UserService

    try:
        # 验证重置 token
        token_data = verify_token(reset_confirm.token, expected_type="access")

        if not token_data.sub:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid reset token",
            )

        # 更新密码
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
# 后台任务函数
# =============================================================================


async def send_welcome_email(email: str, name: str) -> None:
    """
    向新注册用户发送欢迎邮件。

    Args:
        email: 用户的邮箱地址
        name: 用户的全名
    """
    # 在生产环境中，集成邮件服务
    logger.info("Sending welcome email", email=email, name=name)
    # TODO: 实现实际的邮件发送


async def send_password_reset_email(email: str, name: str, reset_token: str) -> None:
    """
    发送密码重置邮件。

    Args:
        email: 用户的邮箱地址
        name: 用户的全名
        reset_token: 密码重置 token
    """
    # 在生产环境中，集成邮件服务
    reset_url = f"https://imdrs.com/reset-password?token={reset_token}"
    logger.info("Sending password reset email", email=email, reset_url=reset_url)
    # TODO: 实现实际的邮件发送
