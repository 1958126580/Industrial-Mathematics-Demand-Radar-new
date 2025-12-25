"""
IMDRS V2.0 工作空间路由

本模块提供协作工作空间的 endpoint。

Endpoints:
- GET /workspaces: 列出用户的工作空间
- POST /workspaces: 创建工作空间
- GET /workspaces/{id}: 获取工作空间详情
- PUT /workspaces/{id}: 更新工作空间
- DELETE /workspaces/{id}: 删除工作空间
- POST /workspaces/{id}/members: 添加成员
- DELETE /workspaces/{id}/members/{user_id}: 移除成员
- GET /workspaces/{id}/reports: 获取工作空间报告
- POST /workspaces/{id}/reports: 创建报告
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
    summary="列出工作空间",
    description="获取用户所属的工作空间",
    responses={
        200: {"description": "工作空间已检索"},
    },
)
async def list_workspaces(
    current_user: UserResponse = Depends(get_current_active_user),
) -> List[dict]:
    """
    列出用户作为成员的工作空间。

    返回所有工作空间，包括拥有和加入的工作空间。

    Args:
        current_user: 已认证的用户

    Returns:
        包含成员信息的工作空间列表
    """
    from server.api.services.workspace_service import WorkspaceService

    workspace_service = WorkspaceService()

    workspaces = await workspace_service.get_user_workspaces(current_user.id)

    return workspaces


@router.post(
    "",
    response_model=dict,
    status_code=status.HTTP_201_CREATED,
    summary="创建工作空间",
    description="创建新的协作工作空间",
    responses={
        201: {"description": "工作空间已创建"},
    },
)
async def create_workspace(
    name: str = Query(..., min_length=2, max_length=100, description="工作空间名称"),
    description: Optional[str] = Query(None, max_length=500, description="描述"),
    current_user: UserResponse = Depends(get_current_active_user),
) -> dict:
    """
    创建新的协作工作空间。

    创建用户成为工作空间所有者。

    Args:
        name: 工作空间名称
        description: 可选描述
        current_user: 已认证的用户（成为所有者）

    Returns:
        已创建的工作空间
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
    summary="获取工作空间",
    description="获取工作空间详情",
    responses={
        200: {"description": "工作空间已检索"},
        404: {"description": "工作空间未找到"},
        403: {"description": "非成员"},
    },
)
async def get_workspace(
    workspace_id: int,
    current_user: UserResponse = Depends(get_current_active_user),
) -> dict:
    """
    获取工作空间详情。

    仅工作空间成员可访问。

    Args:
        workspace_id: 工作空间 ID
        current_user: 已认证的用户

    Returns:
        包括成员的工作空间详情

    Raises:
        HTTPException 403: 如果非成员
        HTTPException 404: 如果工作空间未找到
    """
    from server.api.services.workspace_service import WorkspaceService

    workspace_service = WorkspaceService()

    # 检查成员资格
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
    summary="更新工作空间",
    description="更新工作空间详情（仅所有者）",
    responses={
        200: {"description": "工作空间已更新"},
        403: {"description": "非所有者"},
        404: {"description": "工作空间未找到"},
    },
)
async def update_workspace(
    workspace_id: int,
    name: Optional[str] = Query(None, min_length=2, max_length=100),
    description: Optional[str] = Query(None, max_length=500),
    current_user: UserResponse = Depends(get_current_active_user),
) -> dict:
    """
    更新工作空间详情。

    仅工作空间所有者可以更新。

    Args:
        workspace_id: 工作空间 ID
        name: 新名称（可选）
        description: 新描述（可选）
        current_user: 已认证的用户

    Returns:
        更新后的工作空间

    Raises:
        HTTPException 403: 如果非所有者
    """
    from server.api.services.workspace_service import WorkspaceService

    workspace_service = WorkspaceService()

    # 检查所有权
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
    summary="删除工作空间",
    description="删除工作空间（仅所有者）",
    responses={
        200: {"description": "工作空间已删除"},
        403: {"description": "非所有者"},
        404: {"description": "工作空间未找到"},
    },
)
async def delete_workspace(
    workspace_id: int,
    current_user: UserResponse = Depends(get_current_active_user),
) -> MessageResponse:
    """
    删除工作空间。

    仅工作空间所有者可以删除。这将移除所有成员和关联报告。

    Args:
        workspace_id: 工作空间 ID
        current_user: 已认证的用户

    Returns:
        确认消息

    Raises:
        HTTPException 403: 如果非所有者
    """
    from server.api.services.workspace_service import WorkspaceService

    workspace_service = WorkspaceService()

    # 检查所有权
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
    summary="添加成员",
    description="向工作空间添加用户",
    responses={
        200: {"description": "成员已添加"},
        403: {"description": "非所有者"},
        404: {"description": "工作空间或用户未找到"},
    },
)
async def add_member(
    workspace_id: int,
    user_email: str = Query(..., description="要添加的用户邮箱"),
    role: str = Query("member", description="成员角色（member/admin）"),
    current_user: UserResponse = Depends(get_current_active_user),
) -> dict:
    """
    向工作空间添加成员。

    仅所有者或管理员可以添加成员。

    Args:
        workspace_id: 工作空间 ID
        user_email: 要添加的用户邮箱
        role: 要分配的角色（member 或 admin）
        current_user: 已认证的用户

    Returns:
        更新后的成员列表

    Raises:
        HTTPException 403: 如果无权限
        HTTPException 404: 如果用户未找到
    """
    from server.api.services.workspace_service import WorkspaceService

    workspace_service = WorkspaceService()

    # 检查是否可以添加成员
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
    summary="移除成员",
    description="从工作空间移除成员",
    responses={
        200: {"description": "成员已移除"},
        403: {"description": "无权限"},
        404: {"description": "成员未找到"},
    },
)
async def remove_member(
    workspace_id: int,
    user_id: int,
    current_user: UserResponse = Depends(get_current_active_user),
) -> MessageResponse:
    """
    从工作空间移除成员。

    所有者和管理员可以移除成员。成员可以移除自己。

    Args:
        workspace_id: 工作空间 ID
        user_id: 要移除的用户 ID
        current_user: 已认证的用户

    Returns:
        确认消息
    """
    from server.api.services.workspace_service import WorkspaceService

    workspace_service = WorkspaceService()

    # 检查授权（可以管理或移除自己）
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
    summary="获取工作空间报告",
    description="获取工作空间中保存的报告",
    responses={
        200: {"description": "报告已检索"},
        403: {"description": "非成员"},
    },
)
async def get_workspace_reports(
    workspace_id: int,
    current_user: UserResponse = Depends(get_current_active_user),
) -> List[dict]:
    """
    获取工作空间中保存的报告。

    Args:
        workspace_id: 工作空间 ID
        current_user: 已认证的用户

    Returns:
        工作空间报告列表
    """
    from server.api.services.workspace_service import WorkspaceService

    workspace_service = WorkspaceService()

    # 检查成员资格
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
    summary="创建报告",
    description="向工作空间保存报告",
    responses={
        201: {"description": "报告已创建"},
        403: {"description": "非成员"},
    },
)
async def create_report(
    workspace_id: int,
    name: str = Query(..., min_length=2, max_length=100, description="报告名称"),
    report_type: str = Query(..., description="类型：analysis/comparison/forecast"),
    configuration: dict = None,
    current_user: UserResponse = Depends(get_current_active_user),
) -> dict:
    """
    向工作空间保存报告。

    Args:
        workspace_id: 工作空间 ID
        name: 报告名称
        report_type: 报告类型
        configuration: 报告配置/参数
        current_user: 已认证的用户

    Returns:
        已创建的报告
    """
    from server.api.services.workspace_service import WorkspaceService

    workspace_service = WorkspaceService()

    # 检查成员资格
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
