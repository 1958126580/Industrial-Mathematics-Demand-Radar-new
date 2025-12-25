"""
IMDRS V2.0 异常处理器

本模块定义自定义异常类并为 FastAPI 应用程序注册全局异常处理器。
它确保所有 API 端点的错误响应格式保持一致。

所有错误响应遵循以下格式：
{
    "detail": "Human-readable error message",
    "error_code": "MACHINE_READABLE_CODE",
    "timestamp": "2024-01-01T00:00:00Z",
    "path": "/api/v1/endpoint",
    "request_id": "uuid-string"
}
"""

from datetime import datetime, timezone
from typing import Any, Optional

from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import ORJSONResponse
from pydantic import BaseModel
import structlog

logger = structlog.get_logger(__name__)


# =============================================================================
# 自定义异常类
# =============================================================================


class IMDRSException(Exception):
    """
    所有 IMDRS 自定义异常的基类。

    为应用程序特定的错误提供统一接口，支持错误代码、状态码和附加详情。

    属性：
        message: 人类可读的错误描述
        error_code: 机器可读的错误标识符
        status_code: 要返回的 HTTP 状态码
        details: 可选的附加错误信息
    """

    def __init__(
        self,
        message: str,
        error_code: str = "INTERNAL_ERROR",
        status_code: int = status.HTTP_500_INTERNAL_SERVER_ERROR,
        details: Optional[dict[str, Any]] = None,
    ):
        self.message = message
        self.error_code = error_code
        self.status_code = status_code
        self.details = details or {}
        super().__init__(self.message)


class NotFoundException(IMDRSException):
    """
    请求的资源未找到时抛出的异常。

    在通过 ID 或其他标识符查找实体时，用于 404 错误。
    """

    def __init__(
        self,
        resource: str,
        identifier: Any,
        details: Optional[dict[str, Any]] = None,
    ):
        super().__init__(
            message=f"{resource} with identifier '{identifier}' not found",
            error_code="RESOURCE_NOT_FOUND",
            status_code=status.HTTP_404_NOT_FOUND,
            details={"resource": resource, "identifier": str(identifier), **(details or {})},
        )


class DuplicateResourceException(IMDRSException):
    """
    尝试创建重复资源时抛出的异常。

    用于创建必须唯一的实体时的冲突情况。
    """

    def __init__(
        self,
        resource: str,
        field: str,
        value: Any,
        details: Optional[dict[str, Any]] = None,
    ):
        super().__init__(
            message=f"{resource} with {field} '{value}' already exists",
            error_code="DUPLICATE_RESOURCE",
            status_code=status.HTTP_409_CONFLICT,
            details={"resource": resource, "field": field, "value": str(value), **(details or {})},
        )


class ValidationException(IMDRSException):
    """
    业务逻辑验证失败时抛出的异常。

    当输入通过模式验证但不符合业务规则时使用。
    """

    def __init__(
        self,
        message: str,
        field: Optional[str] = None,
        details: Optional[dict[str, Any]] = None,
    ):
        super().__init__(
            message=message,
            error_code="VALIDATION_ERROR",
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            details={"field": field, **(details or {})} if field else details,
        )


class AuthenticationException(IMDRSException):
    """
    认证失败时抛出的异常。

    用于无效凭据、过期 token 等情况。
    """

    def __init__(
        self,
        message: str = "Authentication failed",
        details: Optional[dict[str, Any]] = None,
    ):
        super().__init__(
            message=message,
            error_code="AUTHENTICATION_FAILED",
            status_code=status.HTTP_401_UNAUTHORIZED,
            details=details,
        )


class AuthorizationException(IMDRSException):
    """
    授权失败时抛出的异常。

    当已认证用户缺少某操作的权限时使用。
    """

    def __init__(
        self,
        message: str = "Access denied",
        required_permission: Optional[str] = None,
        details: Optional[dict[str, Any]] = None,
    ):
        super().__init__(
            message=message,
            error_code="ACCESS_DENIED",
            status_code=status.HTTP_403_FORBIDDEN,
            details={"required_permission": required_permission, **(details or {})}
            if required_permission
            else details,
        )


class RateLimitException(IMDRSException):
    """
    超过速率限制时抛出的异常。

    在详情中包含重试等待时间信息。
    """

    def __init__(
        self,
        retry_after: int = 60,
        details: Optional[dict[str, Any]] = None,
    ):
        super().__init__(
            message=f"Rate limit exceeded. Retry after {retry_after} seconds",
            error_code="RATE_LIMIT_EXCEEDED",
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            details={"retry_after": retry_after, **(details or {})},
        )


class ExternalServiceException(IMDRSException):
    """
    外部服务调用失败时抛出的异常。

    用于第三方 API 失败、数据库连接问题等情况。
    """

    def __init__(
        self,
        service: str,
        message: str = "External service error",
        details: Optional[dict[str, Any]] = None,
    ):
        super().__init__(
            message=f"{service}: {message}",
            error_code="EXTERNAL_SERVICE_ERROR",
            status_code=status.HTTP_502_BAD_GATEWAY,
            details={"service": service, **(details or {})},
        )


# =============================================================================
# 错误响应模式
# =============================================================================


class ErrorResponse(BaseModel):
    """
    标准错误响应模式。

    所有 API 错误都返回这种统一格式，便于客户端处理。
    """

    detail: str
    error_code: str
    timestamp: datetime
    path: str
    request_id: Optional[str] = None
    details: Optional[dict[str, Any]] = None

    class Config:
        json_schema_extra = {
            "example": {
                "detail": "User with identifier '123' not found",
                "error_code": "RESOURCE_NOT_FOUND",
                "timestamp": "2024-01-01T00:00:00Z",
                "path": "/api/v1/users/123",
                "request_id": "550e8400-e29b-41d4-a716-446655440000",
                "details": {"resource": "User", "identifier": "123"},
            }
        }


# =============================================================================
# 异常处理器
# =============================================================================


def create_error_response(
    request: Request,
    message: str,
    error_code: str,
    status_code: int,
    details: Optional[dict[str, Any]] = None,
) -> ORJSONResponse:
    """
    创建标准化的错误响应。

    参数：
        request: 传入的请求对象
        message: 人类可读的错误消息
        error_code: 机器可读的错误代码
        status_code: HTTP 状态码
        details: 可选的附加错误详情

    返回值：
        包含错误负载的 ORJSONResponse
    """
    # 获取请求 ID（如果可用）
    request_id = getattr(request.state, "request_id", None)

    # 构建错误响应
    error_response = ErrorResponse(
        detail=message,
        error_code=error_code,
        timestamp=datetime.now(timezone.utc),
        path=str(request.url.path),
        request_id=request_id,
        details=details,
    )

    # 记录错误日志
    logger.error(
        "API Error",
        error_code=error_code,
        message=message,
        path=str(request.url.path),
        request_id=request_id,
        status_code=status_code,
    )

    return ORJSONResponse(
        status_code=status_code,
        content=error_response.model_dump(mode="json", exclude_none=True),
    )


async def imdrs_exception_handler(
    request: Request,
    exc: IMDRSException,
) -> ORJSONResponse:
    """
    处理 IMDRS 自定义异常。

    参数：
        request: 传入的请求
        exc: 抛出的 IMDRS 异常

    返回值：
        格式化的错误响应
    """
    return create_error_response(
        request=request,
        message=exc.message,
        error_code=exc.error_code,
        status_code=exc.status_code,
        details=exc.details,
    )


async def validation_exception_handler(
    request: Request,
    exc: RequestValidationError,
) -> ORJSONResponse:
    """
    处理 Pydantic 验证错误。

    将验证错误转换为用户友好的格式，包含字段特定的错误消息。

    参数：
        request: 传入的请求
        exc: 来自 Pydantic 的验证异常

    返回值：
        包含字段错误的格式化错误响应
    """
    # 提取并格式化验证错误
    errors = []
    for error in exc.errors():
        # 构建字段路径（例如 "body.user.email"）
        field_path = ".".join(str(loc) for loc in error["loc"])
        errors.append({
            "field": field_path,
            "message": error["msg"],
            "type": error["type"],
        })

    return create_error_response(
        request=request,
        message="Validation error in request data",
        error_code="VALIDATION_ERROR",
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        details={"errors": errors},
    )


async def http_exception_handler(
    request: Request,
    exc: Exception,
) -> ORJSONResponse:
    """
    处理来自 FastAPI 的通用 HTTP 异常。

    参数：
        request: 传入的请求
        exc: HTTP 异常

    返回值：
        格式化的错误响应
    """
    from fastapi import HTTPException

    if isinstance(exc, HTTPException):
        return create_error_response(
            request=request,
            message=str(exc.detail),
            error_code="HTTP_ERROR",
            status_code=exc.status_code,
        )

    # 不应该到达这里，但优雅地处理
    return create_error_response(
        request=request,
        message="An unexpected error occurred",
        error_code="INTERNAL_ERROR",
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
    )


async def generic_exception_handler(
    request: Request,
    exc: Exception,
) -> ORJSONResponse:
    """
    作为全面捕获处理意外异常。

    此处理器捕获所有未处理的异常并返回通用错误响应。
    在调试模式下，它会包含异常详情。

    参数：
        request: 传入的请求
        exc: 未处理的异常

    返回值：
        格式化的错误响应
    """
    from server.config import settings

    # 记录完整异常以供调试
    logger.exception(
        "Unhandled exception",
        exception_type=type(exc).__name__,
        exception_message=str(exc),
        path=str(request.url.path),
    )

    # 仅在调试模式下包含详情
    details = None
    if settings.DEBUG:
        details = {
            "exception_type": type(exc).__name__,
            "exception_message": str(exc),
        }

    return create_error_response(
        request=request,
        message="An internal server error occurred",
        error_code="INTERNAL_ERROR",
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        details=details,
    )


def register_exception_handlers(app: FastAPI) -> None:
    """
    向 FastAPI 应用程序注册所有异常处理器。

    应在应用程序启动时调用此函数，以确保所有自定义异常都得到正确处理。

    参数：
        app: FastAPI 应用程序实例
    """
    from fastapi import HTTPException

    # 按特定性顺序注册处理器（最具体的优先）
    app.add_exception_handler(IMDRSException, imdrs_exception_handler)
    app.add_exception_handler(RequestValidationError, validation_exception_handler)
    app.add_exception_handler(HTTPException, http_exception_handler)
    app.add_exception_handler(Exception, generic_exception_handler)

    logger.info("Exception handlers registered")
