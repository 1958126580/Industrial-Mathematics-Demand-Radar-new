"""
IMDRS V2.0 Workspaces Routes

This module provides endpoints for collaborative workspaces.

Endpoints:
- GET /workspaces: List user's workspaces
- POST /workspaces: Create workspace
- GET /workspaces/{id}: Get workspace details
- PUT /workspaces/{id}: Update workspace
- DELETE /workspaces/{id}: Delete workspace
- POST /workspaces/{id}/members: Add member
- DELETE /workspaces/{id}/members/{user_id}: Remove member
- GET /workspaces/{id}/reports: Get workspace reports
- POST /workspaces/{id}/reports: Create report
"""

from typing import List, Optional

from fastapi import APIRouter, Depends, Query, status
import structlog

from server.api.middleware.auth import get_current_active_user
from server.api.schemas.common import PaginatedResponse, MessageResponse
from server.api.schemas.user import UserResponse
from server.api.middleware.exception_handlers import NotFoundException, AuthorizationException

logger = structlog.get_logger(__name__)

router = APIRouter()


@router.get(
    "",
    response_model=List[dict],
    summary="List Workspaces",
    description="Get workspaces the user belongs to",
    responses={
        200: {"description": "Workspaces retrieved"},
    },
)
async def list_workspaces(
    current_user: UserResponse = Depends(get_current_active_user),
) -> List[dict]:
    """
    List workspaces the user is a member of.

    Returns all workspaces including owned and joined workspaces.

    Args:
        current_user: The authenticated user

    Returns:
        List of workspaces with membership info
    """
    from server.api.services.workspace_service import WorkspaceService

    workspace_service = WorkspaceService()

    workspaces = await workspace_service.get_user_workspaces(current_user.id)

    return workspaces


@router.post(
    "",
    response_model=dict,
    status_code=status.HTTP_201_CREATED,
    summary="Create Workspace",
    description="Create a new collaborative workspace",
    responses={
        201: {"description": "Workspace created"},
    },
)
async def create_workspace(
    name: str = Query(..., min_length=2, max_length=100, description="Workspace name"),
    description: Optional[str] = Query(None, max_length=500, description="Description"),
    current_user: UserResponse = Depends(get_current_active_user),
) -> dict:
    """
    Create a new collaborative workspace.

    The creating user becomes the workspace owner.

    Args:
        name: Workspace name
        description: Optional description
        current_user: The authenticated user (becomes owner)

    Returns:
        The created workspace
    """
    from server.api.services.workspace_service import WorkspaceService

    workspace_service = WorkspaceService()

    workspace = await workspace_service.create_workspace(
        name=name,
        description=description,
        owner_id=current_user.id,
    )

    logger.info(
        "Workspace created",
        workspace_id=workspace["id"],
        owner_id=current_user.id,
    )

    return workspace


@router.get(
    "/{workspace_id}",
    response_model=dict,
    summary="Get Workspace",
    description="Get workspace details",
    responses={
        200: {"description": "Workspace retrieved"},
        404: {"description": "Workspace not found"},
        403: {"description": "Not a member"},
    },
)
async def get_workspace(
    workspace_id: int,
    current_user: UserResponse = Depends(get_current_active_user),
) -> dict:
    """
    Get workspace details.

    Only accessible to workspace members.

    Args:
        workspace_id: The workspace ID
        current_user: The authenticated user

    Returns:
        Workspace details including members

    Raises:
        HTTPException 403: If not a member
        HTTPException 404: If workspace not found
    """
    from server.api.services.workspace_service import WorkspaceService

    workspace_service = WorkspaceService()

    # Check membership
    is_member = await workspace_service.is_member(workspace_id, current_user.id)
    if not is_member:
        raise AuthorizationException(
            message="Not a member of this workspace",
        )

    workspace = await workspace_service.get_workspace(workspace_id)

    if not workspace:
        raise NotFoundException(resource="Workspace", identifier=workspace_id)

    return workspace


@router.put(
    "/{workspace_id}",
    response_model=dict,
    summary="Update Workspace",
    description="Update workspace details (owner only)",
    responses={
        200: {"description": "Workspace updated"},
        403: {"description": "Not the owner"},
        404: {"description": "Workspace not found"},
    },
)
async def update_workspace(
    workspace_id: int,
    name: Optional[str] = Query(None, min_length=2, max_length=100),
    description: Optional[str] = Query(None, max_length=500),
    current_user: UserResponse = Depends(get_current_active_user),
) -> dict:
    """
    Update workspace details.

    Only the workspace owner can update.

    Args:
        workspace_id: The workspace ID
        name: New name (optional)
        description: New description (optional)
        current_user: The authenticated user

    Returns:
        Updated workspace

    Raises:
        HTTPException 403: If not the owner
    """
    from server.api.services.workspace_service import WorkspaceService

    workspace_service = WorkspaceService()

    # Check ownership
    is_owner = await workspace_service.is_owner(workspace_id, current_user.id)
    if not is_owner:
        raise AuthorizationException(
            message="Only the workspace owner can update",
        )

    workspace = await workspace_service.update_workspace(
        workspace_id=workspace_id,
        name=name,
        description=description,
    )

    if not workspace:
        raise NotFoundException(resource="Workspace", identifier=workspace_id)

    logger.info("Workspace updated", workspace_id=workspace_id)

    return workspace


@router.delete(
    "/{workspace_id}",
    response_model=MessageResponse,
    summary="Delete Workspace",
    description="Delete a workspace (owner only)",
    responses={
        200: {"description": "Workspace deleted"},
        403: {"description": "Not the owner"},
        404: {"description": "Workspace not found"},
    },
)
async def delete_workspace(
    workspace_id: int,
    current_user: UserResponse = Depends(get_current_active_user),
) -> MessageResponse:
    """
    Delete a workspace.

    Only the workspace owner can delete. This removes all members
    and associated reports.

    Args:
        workspace_id: The workspace ID
        current_user: The authenticated user

    Returns:
        Confirmation message

    Raises:
        HTTPException 403: If not the owner
    """
    from server.api.services.workspace_service import WorkspaceService

    workspace_service = WorkspaceService()

    # Check ownership
    is_owner = await workspace_service.is_owner(workspace_id, current_user.id)
    if not is_owner:
        raise AuthorizationException(
            message="Only the workspace owner can delete",
        )

    success = await workspace_service.delete_workspace(workspace_id)

    if not success:
        raise NotFoundException(resource="Workspace", identifier=workspace_id)

    logger.info("Workspace deleted", workspace_id=workspace_id, deleted_by=current_user.id)

    return MessageResponse(
        message=f"Workspace {workspace_id} deleted",
        success=True,
    )


@router.post(
    "/{workspace_id}/members",
    response_model=dict,
    summary="Add Member",
    description="Add a user to the workspace",
    responses={
        200: {"description": "Member added"},
        403: {"description": "Not the owner"},
        404: {"description": "Workspace or user not found"},
    },
)
async def add_member(
    workspace_id: int,
    user_email: str = Query(..., description="Email of user to add"),
    role: str = Query("member", description="Member role (member/admin)"),
    current_user: UserResponse = Depends(get_current_active_user),
) -> dict:
    """
    Add a member to the workspace.

    Only the owner or admins can add members.

    Args:
        workspace_id: The workspace ID
        user_email: Email of the user to add
        role: Role to assign (member or admin)
        current_user: The authenticated user

    Returns:
        Updated member list

    Raises:
        HTTPException 403: If not authorized
        HTTPException 404: If user not found
    """
    from server.api.services.workspace_service import WorkspaceService

    workspace_service = WorkspaceService()

    # Check if user can add members
    can_manage = await workspace_service.can_manage_members(workspace_id, current_user.id)
    if not can_manage:
        raise AuthorizationException(
            message="Not authorized to add members",
        )

    result = await workspace_service.add_member(
        workspace_id=workspace_id,
        user_email=user_email,
        role=role,
    )

    logger.info(
        "Workspace member added",
        workspace_id=workspace_id,
        user_email=user_email,
        added_by=current_user.id,
    )

    return result


@router.delete(
    "/{workspace_id}/members/{user_id}",
    response_model=MessageResponse,
    summary="Remove Member",
    description="Remove a member from the workspace",
    responses={
        200: {"description": "Member removed"},
        403: {"description": "Not authorized"},
        404: {"description": "Member not found"},
    },
)
async def remove_member(
    workspace_id: int,
    user_id: int,
    current_user: UserResponse = Depends(get_current_active_user),
) -> MessageResponse:
    """
    Remove a member from the workspace.

    Owners and admins can remove members. Members can remove themselves.

    Args:
        workspace_id: The workspace ID
        user_id: ID of the user to remove
        current_user: The authenticated user

    Returns:
        Confirmation message
    """
    from server.api.services.workspace_service import WorkspaceService

    workspace_service = WorkspaceService()

    # Check authorization (can manage or is removing self)
    can_manage = await workspace_service.can_manage_members(workspace_id, current_user.id)
    is_self = user_id == current_user.id

    if not can_manage and not is_self:
        raise AuthorizationException(
            message="Not authorized to remove members",
        )

    success = await workspace_service.remove_member(workspace_id, user_id)

    if not success:
        raise NotFoundException(resource="WorkspaceMember", identifier=user_id)

    logger.info(
        "Workspace member removed",
        workspace_id=workspace_id,
        user_id=user_id,
        removed_by=current_user.id,
    )

    return MessageResponse(
        message=f"Member {user_id} removed from workspace",
        success=True,
    )


@router.get(
    "/{workspace_id}/reports",
    response_model=List[dict],
    summary="Get Workspace Reports",
    description="Get saved reports in the workspace",
    responses={
        200: {"description": "Reports retrieved"},
        403: {"description": "Not a member"},
    },
)
async def get_workspace_reports(
    workspace_id: int,
    current_user: UserResponse = Depends(get_current_active_user),
) -> List[dict]:
    """
    Get saved reports in the workspace.

    Args:
        workspace_id: The workspace ID
        current_user: The authenticated user

    Returns:
        List of workspace reports
    """
    from server.api.services.workspace_service import WorkspaceService

    workspace_service = WorkspaceService()

    # Check membership
    is_member = await workspace_service.is_member(workspace_id, current_user.id)
    if not is_member:
        raise AuthorizationException(
            message="Not a member of this workspace",
        )

    reports = await workspace_service.get_workspace_reports(workspace_id)

    return reports


@router.post(
    "/{workspace_id}/reports",
    response_model=dict,
    status_code=status.HTTP_201_CREATED,
    summary="Create Report",
    description="Save a report to the workspace",
    responses={
        201: {"description": "Report created"},
        403: {"description": "Not a member"},
    },
)
async def create_report(
    workspace_id: int,
    name: str = Query(..., min_length=2, max_length=100, description="Report name"),
    report_type: str = Query(..., description="Type: analysis/comparison/forecast"),
    configuration: dict = None,
    current_user: UserResponse = Depends(get_current_active_user),
) -> dict:
    """
    Save a report to the workspace.

    Args:
        workspace_id: The workspace ID
        name: Report name
        report_type: Type of report
        configuration: Report configuration/parameters
        current_user: The authenticated user

    Returns:
        The created report
    """
    from server.api.services.workspace_service import WorkspaceService

    workspace_service = WorkspaceService()

    # Check membership
    is_member = await workspace_service.is_member(workspace_id, current_user.id)
    if not is_member:
        raise AuthorizationException(
            message="Not a member of this workspace",
        )

    report = await workspace_service.create_report(
        workspace_id=workspace_id,
        name=name,
        report_type=report_type,
        configuration=configuration or {},
        created_by=current_user.id,
    )

    logger.info(
        "Workspace report created",
        workspace_id=workspace_id,
        report_id=report["id"],
    )

    return report
