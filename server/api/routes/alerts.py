"""
IMDRS V2.0 Alerts Routes

This module provides endpoints for managing user alerts.

Endpoints:
- GET /alerts: List user's alerts
- POST /alerts: Create alert
- GET /alerts/{id}: Get alert details
- PUT /alerts/{id}: Update alert
- DELETE /alerts/{id}: Delete alert
- GET /alerts/notifications: Get alert notifications
- POST /alerts/{id}/acknowledge: Acknowledge alert notification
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
    summary="List Alerts",
    description="Get user's configured alerts",
    responses={
        200: {"description": "Alerts retrieved"},
    },
)
async def list_alerts(
    current_user: UserResponse = Depends(get_current_active_user),
    is_active: Optional[bool] = Query(None, description="Filter by active status"),
) -> List[dict]:
    """
    List user's configured alerts.

    Returns all alerts set up by the user.

    Args:
        current_user: The authenticated user
        is_active: Optional filter by active status

    Returns:
        List of user alerts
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
    summary="Create Alert",
    description="Create a new alert configuration",
    responses={
        201: {"description": "Alert created"},
    },
)
async def create_alert(
    name: str = Query(..., min_length=2, max_length=100, description="Alert name"),
    alert_type: str = Query(
        ...,
        description="Type: gap_score_change/skill_trending/new_jobs/threshold",
    ),
    skill_id: Optional[int] = Query(None, description="Skill to monitor"),
    industry_id: Optional[int] = Query(None, description="Industry to monitor"),
    threshold: Optional[float] = Query(None, description="Threshold value for triggers"),
    notification_channels: List[str] = Query(
        ["dashboard"],
        description="Channels: dashboard/email",
    ),
    current_user: UserResponse = Depends(get_current_active_user),
) -> dict:
    """
    Create a new alert.

    Set up monitoring for skill/industry metrics with notifications.

    Args:
        name: Alert name
        alert_type: Type of alert
        skill_id: Optional skill to monitor
        industry_id: Optional industry to monitor
        threshold: Optional threshold for triggering
        notification_channels: Where to send notifications
        current_user: The authenticated user

    Returns:
        The created alert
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
    summary="Get Notifications",
    description="Get triggered alert notifications",
    responses={
        200: {"description": "Notifications retrieved"},
    },
)
async def get_notifications(
    current_user: UserResponse = Depends(get_current_active_user),
    unread_only: bool = Query(False, description="Only show unread"),
    limit: int = Query(20, ge=1, le=100, description="Maximum notifications"),
) -> List[dict]:
    """
    Get alert notifications.

    Returns notifications triggered by user's alerts.

    Args:
        current_user: The authenticated user
        unread_only: Only return unread notifications
        limit: Maximum number to return

    Returns:
        List of notifications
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
    summary="Get Notification Count",
    description="Get count of unread notifications",
    responses={
        200: {"description": "Count retrieved"},
    },
)
async def get_notification_count(
    current_user: UserResponse = Depends(get_current_active_user),
) -> dict:
    """
    Get count of unread notifications.

    Useful for notification badges in the UI.

    Args:
        current_user: The authenticated user

    Returns:
        Count of unread notifications
    """
    from server.api.services.alert_service import AlertService

    alert_service = AlertService()

    count = await alert_service.get_unread_count(current_user.id)

    return {"unread_count": count}


@router.get(
    "/{alert_id}",
    response_model=dict,
    summary="Get Alert Details",
    description="Get details of a specific alert",
    responses={
        200: {"description": "Alert retrieved"},
        404: {"description": "Alert not found"},
    },
)
async def get_alert(
    alert_id: int,
    current_user: UserResponse = Depends(get_current_active_user),
) -> dict:
    """
    Get alert details.

    Args:
        alert_id: The alert ID
        current_user: The authenticated user

    Returns:
        Alert details

    Raises:
        HTTPException 404: If alert not found or not owned by user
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
    summary="Update Alert",
    description="Update an alert configuration",
    responses={
        200: {"description": "Alert updated"},
        404: {"description": "Alert not found"},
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
    Update an alert.

    Args:
        alert_id: The alert ID
        name: New name (optional)
        threshold: New threshold (optional)
        is_active: New active status (optional)
        notification_channels: New channels (optional)
        current_user: The authenticated user

    Returns:
        Updated alert

    Raises:
        HTTPException 404: If alert not found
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
    summary="Delete Alert",
    description="Delete an alert",
    responses={
        200: {"description": "Alert deleted"},
        404: {"description": "Alert not found"},
    },
)
async def delete_alert(
    alert_id: int,
    current_user: UserResponse = Depends(get_current_active_user),
) -> MessageResponse:
    """
    Delete an alert.

    Args:
        alert_id: The alert ID
        current_user: The authenticated user

    Returns:
        Confirmation message

    Raises:
        HTTPException 404: If alert not found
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
    summary="Acknowledge Notification",
    description="Mark a notification as read",
    responses={
        200: {"description": "Notification acknowledged"},
        404: {"description": "Notification not found"},
    },
)
async def acknowledge_notification(
    notification_id: int,
    current_user: UserResponse = Depends(get_current_active_user),
) -> MessageResponse:
    """
    Acknowledge a notification (mark as read).

    Args:
        notification_id: The notification ID
        current_user: The authenticated user

    Returns:
        Confirmation message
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
    summary="Acknowledge All Notifications",
    description="Mark all notifications as read",
    responses={
        200: {"description": "All notifications acknowledged"},
    },
)
async def acknowledge_all_notifications(
    current_user: UserResponse = Depends(get_current_active_user),
) -> MessageResponse:
    """
    Acknowledge all notifications.

    Args:
        current_user: The authenticated user

    Returns:
        Confirmation with count
    """
    from server.api.services.alert_service import AlertService

    alert_service = AlertService()

    count = await alert_service.acknowledge_all_notifications(current_user.id)

    return MessageResponse(
        message=f"{count} notifications acknowledged",
        success=True,
    )
