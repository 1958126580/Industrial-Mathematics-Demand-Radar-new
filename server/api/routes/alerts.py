"""
IMDRS V2.0 提醒路由

本模块提供管理用户提醒的 endpoint。

Endpoints:
- GET /alerts: 列出用户的提醒
- POST /alerts: 创建提醒
- GET /alerts/{id}: 获取提醒详情
- PUT /alerts/{id}: 更新提醒
- DELETE /alerts/{id}: 删除提醒
- GET /alerts/notifications: 获取提醒通知
- POST /alerts/{id}/acknowledge: 确认提醒通知
"""

from typing import List, Optional

from fastapi import APIRouter, Depends, Query, status
import structlog

from server.api.middleware.auth import get_current_active_user
from server.api.schemas.common import MessageResponse
from server.api.schemas.user import UserResponse
from server.api.middleware.exception_handlers import NotFoundException

logger = structlog.get_logger(__name__)

router = APIRouter()


@router.get(
    "",
    response_model=List[dict],
    summary="列出提醒",
    description="获取用户配置的提醒",
    responses={
        200: {"description": "提醒已检索"},
    },
)
async def list_alerts(
    current_user: UserResponse = Depends(get_current_active_user),
    is_active: Optional[bool] = Query(None, description="按激活状态筛选"),
) -> List[dict]:
    """
    列出用户配置的提醒。

    返回用户设置的所有提醒。

    Args:
        current_user: 已认证的用户
        is_active: 可选的激活状态筛选

    Returns:
        用户提醒列表
    """
    from server.api.services.alert_service import AlertService

    alert_service = AlertService()

    alerts = await alert_service.get_user_alerts(
        user_id=current_user.id,
        is_active=is_active,
    )

    return alerts


@router.post(
    "",
    response_model=dict,
    status_code=status.HTTP_201_CREATED,
    summary="创建提醒",
    description="创建新的提醒配置",
    responses={
        201: {"description": "提醒已创建"},
    },
)
async def create_alert(
    name: str = Query(..., min_length=2, max_length=100, description="提醒名称"),
    alert_type: str = Query(
        ...,
        description="类型：gap_score_change/skill_trending/new_jobs/threshold",
    ),
    skill_id: Optional[int] = Query(None, description="要监控的技能"),
    industry_id: Optional[int] = Query(None, description="要监控的行业"),
    threshold: Optional[float] = Query(None, description="触发的阈值"),
    notification_channels: List[str] = Query(
        ["dashboard"],
        description="渠道：dashboard/email",
    ),
    current_user: UserResponse = Depends(get_current_active_user),
) -> dict:
    """
    创建新的提醒。

    设置对技能/行业指标的监控并发送通知。

    Args:
        name: 提醒名称
        alert_type: 提醒类型
        skill_id: 可选的要监控的技能
        industry_id: 可选的要监控的行业
        threshold: 可选的触发阈值
        notification_channels: 发送通知的位置
        current_user: 已认证的用户

    Returns:
        已创建的提醒
    """
    from server.api.services.alert_service import AlertService

    alert_service = AlertService()

    alert = await alert_service.create_alert(
        user_id=current_user.id,
        name=name,
        alert_type=alert_type,
        skill_id=skill_id,
        industry_id=industry_id,
        threshold=threshold,
        notification_channels=notification_channels,
    )

    logger.info(
        "Alert created",
        alert_id=alert["id"],
        user_id=current_user.id,
        alert_type=alert_type,
    )

    return alert


@router.get(
    "/notifications",
    response_model=List[dict],
    summary="获取通知",
    description="获取触发的提醒通知",
    responses={
        200: {"description": "通知已检索"},
    },
)
async def get_notifications(
    current_user: UserResponse = Depends(get_current_active_user),
    unread_only: bool = Query(False, description="仅显示未读"),
    limit: int = Query(20, ge=1, le=100, description="最大通知数"),
) -> List[dict]:
    """
    获取提醒通知。

    返回由用户提醒触发的通知。

    Args:
        current_user: 已认证的用户
        unread_only: 仅返回未读通知
        limit: 返回的最大数量

    Returns:
        通知列表
    """
    from server.api.services.alert_service import AlertService

    alert_service = AlertService()

    notifications = await alert_service.get_notifications(
        user_id=current_user.id,
        unread_only=unread_only,
        limit=limit,
    )

    return notifications


@router.get(
    "/notifications/count",
    response_model=dict,
    summary="获取通知计数",
    description="获取未读通知的计数",
    responses={
        200: {"description": "计数已检索"},
    },
)
async def get_notification_count(
    current_user: UserResponse = Depends(get_current_active_user),
) -> dict:
    """
    获取未读通知的计数。

    对 UI 中的通知徽章很有用。

    Args:
        current_user: 已认证的用户

    Returns:
        未读通知的计数
    """
    from server.api.services.alert_service import AlertService

    alert_service = AlertService()

    count = await alert_service.get_unread_count(current_user.id)

    return {"unread_count": count}


@router.get(
    "/{alert_id}",
    response_model=dict,
    summary="获取提醒详情",
    description="获取特定提醒的详情",
    responses={
        200: {"description": "提醒已检索"},
        404: {"description": "提醒未找到"},
    },
)
async def get_alert(
    alert_id: int,
    current_user: UserResponse = Depends(get_current_active_user),
) -> dict:
    """
    获取提醒详情。

    Args:
        alert_id: 提醒 ID
        current_user: 已认证的用户

    Returns:
        提醒详情

    Raises:
        HTTPException 404: 如果提醒未找到或不属于用户
    """
    from server.api.services.alert_service import AlertService

    alert_service = AlertService()

    alert = await alert_service.get_alert(alert_id, current_user.id)

    if not alert:
        raise NotFoundException(resource="Alert", identifier=alert_id)

    return alert


@router.put(
    "/{alert_id}",
    response_model=dict,
    summary="更新提醒",
    description="更新提醒配置",
    responses={
        200: {"description": "提醒已更新"},
        404: {"description": "提醒未找到"},
    },
)
async def update_alert(
    alert_id: int,
    name: Optional[str] = Query(None, min_length=2, max_length=100),
    threshold: Optional[float] = Query(None),
    is_active: Optional[bool] = Query(None),
    notification_channels: Optional[List[str]] = Query(None),
    current_user: UserResponse = Depends(get_current_active_user),
) -> dict:
    """
    更新提醒。

    Args:
        alert_id: 提醒 ID
        name: 新名称（可选）
        threshold: 新阈值（可选）
        is_active: 新激活状态（可选）
        notification_channels: 新渠道（可选）
        current_user: 已认证的用户

    Returns:
        更新后的提醒

    Raises:
        HTTPException 404: 如果提醒未找到
    """
    from server.api.services.alert_service import AlertService

    alert_service = AlertService()

    alert = await alert_service.update_alert(
        alert_id=alert_id,
        user_id=current_user.id,
        name=name,
        threshold=threshold,
        is_active=is_active,
        notification_channels=notification_channels,
    )

    if not alert:
        raise NotFoundException(resource="Alert", identifier=alert_id)

    logger.info("Alert updated", alert_id=alert_id, user_id=current_user.id)

    return alert


@router.delete(
    "/{alert_id}",
    response_model=MessageResponse,
    summary="删除提醒",
    description="删除提醒",
    responses={
        200: {"description": "提醒已删除"},
        404: {"description": "提醒未找到"},
    },
)
async def delete_alert(
    alert_id: int,
    current_user: UserResponse = Depends(get_current_active_user),
) -> MessageResponse:
    """
    删除提醒。

    Args:
        alert_id: 提醒 ID
        current_user: 已认证的用户

    Returns:
        确认消息

    Raises:
        HTTPException 404: 如果提醒未找到
    """
    from server.api.services.alert_service import AlertService

    alert_service = AlertService()

    success = await alert_service.delete_alert(alert_id, current_user.id)

    if not success:
        raise NotFoundException(resource="Alert", identifier=alert_id)

    logger.info("Alert deleted", alert_id=alert_id, user_id=current_user.id)

    return MessageResponse(
        message=f"Alert {alert_id} deleted",
        success=True,
    )


@router.post(
    "/notifications/{notification_id}/acknowledge",
    response_model=MessageResponse,
    summary="确认通知",
    description="将通知标记为已读",
    responses={
        200: {"description": "通知已确认"},
        404: {"description": "通知未找到"},
    },
)
async def acknowledge_notification(
    notification_id: int,
    current_user: UserResponse = Depends(get_current_active_user),
) -> MessageResponse:
    """
    确认通知（标记为已读）。

    Args:
        notification_id: 通知 ID
        current_user: 已认证的用户

    Returns:
        确认消息
    """
    from server.api.services.alert_service import AlertService

    alert_service = AlertService()

    success = await alert_service.acknowledge_notification(
        notification_id=notification_id,
        user_id=current_user.id,
    )

    if not success:
        raise NotFoundException(resource="Notification", identifier=notification_id)

    return MessageResponse(
        message="Notification acknowledged",
        success=True,
    )


@router.post(
    "/notifications/acknowledge-all",
    response_model=MessageResponse,
    summary="确认所有通知",
    description="将所有通知标记为已读",
    responses={
        200: {"description": "所有通知已确认"},
    },
)
async def acknowledge_all_notifications(
    current_user: UserResponse = Depends(get_current_active_user),
) -> MessageResponse:
    """
    确认所有通知。

    Args:
        current_user: 已认证的用户

    Returns:
        包含计数的确认
    """
    from server.api.services.alert_service import AlertService

    alert_service = AlertService()

    count = await alert_service.acknowledge_all_notifications(current_user.id)

    return MessageResponse(
        message=f"{count} notifications acknowledged",
        success=True,
    )
