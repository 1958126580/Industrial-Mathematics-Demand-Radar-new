"""
IMDRS V2.0 认证中间件

本模块提供基于 JWT 的认证中间件，用于保护 API 端点。
包含以下功能：
- 用于 token 提取的 OAuth2 密码 bearer scheme
- Token 验证和解码
- 基于 token 声明从数据库中检索用户
- 权限检查工具

使用方法：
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


# OAuth2 scheme，用于从 Authorization header 中提取 bearer token
oauth2_scheme = OAuth2PasswordBearer(
    tokenUrl=f"{settings.API_PREFIX}/auth/login",
    auto_error=True,
)

# 可选的 OAuth2 scheme，缺少 token 时不会抛出错误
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
    为用户创建 JWT access token。

    此函数生成一个包含用户标识符和可选附加声明的签名 JWT token。
    token 使用配置的密钥和算法进行签名。

    参数：
        subject: token 的主体（通常是用户 ID 或邮箱）
        expires_delta: 可选的自定义过期时间。如果未提供，
                      则使用配置的 ACCESS_TOKEN_EXPIRE_MINUTES
        additional_claims: 可选的附加声明字典

    返回值：
        str: 编码后的 JWT token 字符串

    示例：
        >>> token = create_access_token("user@example.com")
        >>> token = create_access_token(
        ...     "user@example.com",
        ...     expires_delta=timedelta(hours=2),
        ...     additional_claims={"role": "admin"}
        ... )
    """
    # 计算过期时间
    if expires_delta:
        expire = datetime.now(timezone.utc) + expires_delta
    else:
        expire = datetime.now(timezone.utc) + timedelta(
            minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES
        )

    # 构建 token payload
    to_encode = {
        "sub": subject,
        "exp": expire,
        "iat": datetime.now(timezone.utc),
        "type": "access",
    }

    # 添加任何附加声明
    if additional_claims:
        to_encode.update(additional_claims)

    # 编码并签名 token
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
    为用户创建 JWT refresh token。

    Refresh token 具有更长的生命周期，用于在不需要用户重新登录的情况下
    获取新的 access token。

    参数：
        subject: token 的主体（通常是用户 ID）
        expires_delta: 可选的自定义过期时间。如果未提供，
                      则使用配置的 REFRESH_TOKEN_EXPIRE_DAYS

    返回值：
        str: 编码后的 JWT refresh token 字符串
    """
    # 计算过期时间
    if expires_delta:
        expire = datetime.now(timezone.utc) + expires_delta
    else:
        expire = datetime.now(timezone.utc) + timedelta(
            days=settings.REFRESH_TOKEN_EXPIRE_DAYS
        )

    # 构建 token payload
    to_encode = {
        "sub": subject,
        "exp": expire,
        "iat": datetime.now(timezone.utc),
        "type": "refresh",
    }

    # 编码并签名 token
    encoded_jwt = jwt.encode(
        to_encode,
        settings.SECRET_KEY,
        algorithm=settings.ALGORITHM,
    )

    return encoded_jwt


def verify_token(token: str, expected_type: str = "access") -> TokenPayload:
    """
    验证并解码 JWT token。

    此函数验证 token 的签名、过期时间和类型。
    对于无效或过期的 token 会抛出相应的异常。

    参数：
        token: 要验证的 JWT token 字符串
        expected_type: 期望的 token 类型（"access" 或 "refresh"）

    返回值：
        TokenPayload: 解码后的 token payload

    异常：
        HTTPException: 如果 token 无效、已过期或类型错误
    """
    try:
        # 解码 token
        payload = jwt.decode(
            token,
            settings.SECRET_KEY,
            algorithms=[settings.ALGORITHM],
        )

        # 验证 token 类型
        token_type = payload.get("type", "access")
        if token_type != expected_type:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail=f"Invalid token type. Expected {expected_type}",
                headers={"WWW-Authenticate": "Bearer"},
            )

        # 解析并验证 payload
        token_data = TokenPayload(**payload)

        # 检查 token 是否已过期（与 jwt.decode 冗余但更明确）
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
    获取当前已认证用户的依赖项。

    此依赖项从 Authorization header 中提取 JWT token，
    验证它，并从数据库中检索相应的用户。

    参数：
        token: 从 Authorization header 中提取的 JWT token

    返回值：
        UserResponse: 已认证用户的数据

    异常：
        HTTPException: 如果 token 无效或用户不存在

    使用方法：
        @router.get("/me")
        async def get_profile(user: UserResponse = Depends(get_current_user)):
            return user
    """
    # 验证 token
    token_data = verify_token(token, expected_type="access")

    if token_data.sub is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Could not validate credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )

    # 从数据库获取用户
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
    获取当前活跃（未禁用）用户的依赖项。

    这是 get_current_user 的更严格版本，它还会验证
    用户账户是否处于活跃状态且未被禁用。

    参数：
        current_user: 从 get_current_user 获取的已认证用户

    返回值：
        UserResponse: 已认证的活跃用户数据

    异常：
        HTTPException: 如果用户账户已被禁用

    使用方法：
        @router.post("/create")
        async def create_item(user: UserResponse = Depends(get_current_active_user)):
            # 只有活跃用户才能创建项目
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
    可选获取当前用户（如果已认证）的依赖项。

    与 get_current_user 不同，此依赖项在未提供 token 时不会抛出错误。
    对于未认证的请求，它返回 None。
    这对于需要为已认证和未认证用户提供不同行为的端点很有用。

    参数：
        token: 来自 Authorization header 的可选 JWT token

    返回值：
        如果已认证则返回 UserResponse，否则返回 None

    使用方法：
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
    创建角色检查依赖项的工厂函数。

    此函数创建一个依赖项，用于验证当前用户是否具有所需的角色之一。

    参数：
        required_roles: 允许访问的角色名称列表

    返回值：
        验证用户角色的依赖函数

    使用方法：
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
        验证当前用户是否具有所需的角色之一。

        参数：
            current_user: 已认证的活跃用户

        返回值：
            如果用户具有所需角色，则返回该用户

        异常：
            HTTPException: 如果用户缺少所需角色
        """
        if current_user.role not in required_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Access denied. Required role: {required_roles}",
            )
        return current_user

    return role_checker


# 常见访问模式的预定义角色依赖项
require_admin = require_role(["admin", "superadmin"])
require_premium = require_role(["premium", "admin", "superadmin"])
