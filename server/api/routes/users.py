"""
IMDRS V2.0 用户路由

本模块提供用户管理 endpoint，用于个人资料操作、技能管理和用户设置。

Endpoints:
- GET /users/me: 获取当前用户资料
- PUT /users/me: 更新当前用户资料
- GET /users/me/skills: 获取用户的技能
- POST /users/me/skills: 添加/更新技能
- DELETE /users/me/skills/{skill_id}: 移除技能
- POST /users/me/resume: 上传并解析简历
- GET /users/{id}: 通过 ID 获取用户（仅管理员）
- GET /users: 列出用户（仅管理员）
"""

from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Query, status
import structlog

from server.config import settings
from server.api.middleware.auth import get_current_user, get_current_active_user, require_admin
from server.api.schemas.user import (
    UserResponse,
    UserUpdate,
    UserProfile,
    UserSkillUpdate,
    UserSkillBulkUpdate,
    UserSkill,
)
from server.api.schemas.common import PaginatedResponse, MessageResponse

logger = structlog.get_logger(__name__)

router = APIRouter()


@router.get(
    "/me",
    response_model=UserProfile,
    summary="获取当前用户资料",
    description="获取已认证用户的完整资料，包括技能和统计数据",
    responses={
        200: {"description": "用户资料已检索"},
        401: {"description": "未认证"},
    },
)
async def get_current_user_profile(
    current_user: UserResponse = Depends(get_current_active_user),
) -> UserProfile:
    """
    获取当前已认证用户的资料。

    返回包括技能、工作空间成员资格、提醒计数和推荐评分的完整资料。

    Args:
        current_user: 从 JWT 获取的已认证用户

    Returns:
        UserProfile: 包含计算字段的完整用户资料
    """
    from server.api.services.user_service import UserService

    user_service = UserService()
    profile = await user_service.get_user_profile(current_user.id)

    return profile


@router.put(
    "/me",
    response_model=UserResponse,
    summary="更新当前用户资料",
    description="更新已认证用户的资料信息",
    responses={
        200: {"description": "资料更新成功"},
        401: {"description": "未认证"},
    },
)
async def update_current_user_profile(
    update_data: UserUpdate,
    current_user: UserResponse = Depends(get_current_active_user),
) -> UserResponse:
    """
    更新当前用户的资料。

    仅更新提供的字段。无法通过此 endpoint 更改邮箱。

    Args:
        update_data: 要更新的字段
        current_user: 已认证的用户

    Returns:
        UserResponse: 更新后的用户信息
    """
    from server.api.services.user_service import UserService

    user_service = UserService()
    updated_user = await user_service.update_user(current_user.id, update_data)

    logger.info("User profile updated", user_id=current_user.id)

    return updated_user


@router.get(
    "/me/skills",
    response_model=List[UserSkill],
    summary="获取用户技能",
    description="获取用户资料中的所有技能",
    responses={
        200: {"description": "技能已检索"},
    },
)
async def get_user_skills(
    current_user: UserResponse = Depends(get_current_active_user),
) -> List[UserSkill]:
    """
    获取与当前用户关联的所有技能。

    返回包含熟练度级别和经验信息的技能。

    Args:
        current_user: 已认证的用户

    Returns:
        包含熟练度信息的用户技能列表
    """
    from server.api.services.user_service import UserService

    user_service = UserService()
    skills = await user_service.get_user_skills(current_user.id)

    return skills


@router.post(
    "/me/skills",
    response_model=List[UserSkill],
    summary="添加/更新用户技能",
    description="添加新技能或更新现有技能熟练度",
    responses={
        200: {"description": "技能已更新"},
        404: {"description": "技能未找到"},
    },
)
async def update_user_skills(
    skills_data: UserSkillBulkUpdate,
    current_user: UserResponse = Depends(get_current_active_user),
) -> List[UserSkill]:
    """
    在用户资料中添加或更新技能。

    如果技能已存在，将更新其熟练度。
    新技能将被添加到资料中。

    Args:
        skills_data: 要添加或更新的技能
        current_user: 已认证的用户

    Returns:
        更新后的用户技能列表
    """
    from server.api.services.user_service import UserService

    user_service = UserService()
    updated_skills = await user_service.update_user_skills(
        current_user.id,
        skills_data.skills,
    )

    logger.info(
        "User skills updated",
        user_id=current_user.id,
        skill_count=len(skills_data.skills),
    )

    return updated_skills


@router.delete(
    "/me/skills/{skill_id}",
    response_model=MessageResponse,
    summary="移除用户技能",
    description="从用户资料中移除技能",
    responses={
        200: {"description": "技能已移除"},
        404: {"description": "技能不在资料中"},
    },
)
async def remove_user_skill(
    skill_id: int,
    current_user: UserResponse = Depends(get_current_active_user),
) -> MessageResponse:
    """
    从用户资料中移除技能。

    Args:
        skill_id: 要移除的技能 ID
        current_user: 已认证的用户

    Returns:
        确认移除的 MessageResponse

    Raises:
        HTTPException 404: 如果技能不在用户资料中
    """
    from server.api.services.user_service import UserService
    from server.api.middleware.exception_handlers import NotFoundException

    user_service = UserService()
    success = await user_service.remove_user_skill(current_user.id, skill_id)

    if not success:
        raise NotFoundException(
            resource="UserSkill",
            identifier=skill_id,
        )

    logger.info("User skill removed", user_id=current_user.id, skill_id=skill_id)

    return MessageResponse(
        message=f"Skill {skill_id} removed from profile",
        success=True,
    )


@router.post(
    "/me/resume",
    response_model=List[UserSkill],
    summary="上传并解析简历",
    description="上传简历/CV 以提取技能并添加到资料中",
    responses={
        200: {"description": "简历已解析并提取技能"},
        400: {"description": "无效的文件格式"},
        413: {"description": "文件过大"},
    },
)
async def upload_resume(
    file: UploadFile = File(..., description="简历文件（PDF 或 DOCX）"),
    current_user: UserResponse = Depends(get_current_active_user),
) -> List[UserSkill]:
    """
    上传并解析简历以提取技能。

    接受 PDF 或 DOCX 文件。从简历中提取数学和技术技能，
    并将其添加到用户资料中。

    Args:
        file: 上传的简历文件
        current_user: 已认证的用户

    Returns:
        提取并添加的技能列表

    Raises:
        HTTPException 400: 如果不支持文件格式
        HTTPException 413: 如果文件超过大小限制
    """
    from server.api.services.user_service import UserService
    from server.api.services.resume_parser import ResumeParser

    # 验证文件扩展名
    if file.filename:
        extension = "." + file.filename.rsplit(".", 1)[-1].lower()
        if extension not in settings.ALLOWED_UPLOAD_EXTENSIONS:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"File type not supported. Allowed: {settings.ALLOWED_UPLOAD_EXTENSIONS}",
            )

    # 读取文件内容
    content = await file.read()

    # 检查文件大小
    if len(content) > settings.MAX_UPLOAD_SIZE:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"File too large. Maximum size: {settings.MAX_UPLOAD_SIZE // (1024*1024)}MB",
        )

    # 解析简历并提取技能
    parser = ResumeParser()
    extracted_skills = await parser.parse_and_extract_skills(content, file.filename)

    # 将技能添加到用户资料
    user_service = UserService()
    added_skills = await user_service.add_skills_from_resume(
        current_user.id,
        extracted_skills,
    )

    logger.info(
        "Resume parsed",
        user_id=current_user.id,
        skills_extracted=len(extracted_skills),
    )

    return added_skills


@router.get(
    "/me/recommendations",
    summary="获取个性化推荐",
    description="基于用户资料获取技能和职业推荐",
    responses={
        200: {"description": "推荐已检索"},
    },
)
async def get_user_recommendations(
    current_user: UserResponse = Depends(get_current_active_user),
    limit: int = Query(10, ge=1, le=50, description="推荐数量"),
) -> dict:
    """
    获取当前用户的个性化推荐。

    基于用户的技能、兴趣和市场趋势，提供以下推荐：
    - 要学习的技能
    - 目标行业
    - 招聘的公司
    - 相关研究论文

    Args:
        current_user: 已认证的用户
        limit: 每个类别的最大推荐数量

    Returns:
        按类别分组的推荐字典
    """
    from server.api.services.recommendation_service import RecommendationService

    rec_service = RecommendationService()
    recommendations = await rec_service.get_user_recommendations(
        user_id=current_user.id,
        limit=limit,
    )

    return recommendations


# =============================================================================
# 管理员路由
# =============================================================================


@router.get(
    "",
    response_model=PaginatedResponse[UserResponse],
    summary="列出用户（管理员）",
    description="列出所有用户并分页（仅管理员）",
    dependencies=[Depends(require_admin)],
    responses={
        200: {"description": "用户已检索"},
        403: {"description": "需要管理员权限"},
    },
)
async def list_users(
    page: int = Query(1, ge=1, description="页码"),
    page_size: int = Query(20, ge=1, le=100, description="每页项数"),
    search: Optional[str] = Query(None, description="按姓名或邮箱搜索"),
    is_active: Optional[bool] = Query(None, description="按激活状态筛选"),
) -> PaginatedResponse[UserResponse]:
    """
    列出所有用户并支持筛选和分页。

    仅管理员的 endpoint，用于用户管理。

    Args:
        page: 页码（从 1 开始）
        page_size: 每页项数
        search: 可选的搜索查询
        is_active: 可选的激活状态筛选

    Returns:
        分页的用户列表
    """
    from server.api.services.user_service import UserService

    user_service = UserService()
    users, total = await user_service.list_users(
        page=page,
        page_size=page_size,
        search=search,
        is_active=is_active,
    )

    return PaginatedResponse.create(
        items=users,
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get(
    "/{user_id}",
    response_model=UserResponse,
    summary="通过 ID 获取用户（管理员）",
    description="获取特定用户的信息（仅管理员）",
    dependencies=[Depends(require_admin)],
    responses={
        200: {"description": "用户已检索"},
        403: {"description": "需要管理员权限"},
        404: {"description": "用户未找到"},
    },
)
async def get_user_by_id(
    user_id: int,
) -> UserResponse:
    """
    通过 ID 获取用户信息。

    仅管理员的 endpoint，用于查看任何用户的资料。

    Args:
        user_id: 用户的 ID

    Returns:
        包含用户信息的 UserResponse

    Raises:
        HTTPException 404: 如果用户未找到
    """
    from server.api.services.user_service import UserService
    from server.api.middleware.exception_handlers import NotFoundException

    user_service = UserService()
    user = await user_service.get_user_by_id(user_id)

    if not user:
        raise NotFoundException(resource="User", identifier=user_id)

    return user


@router.put(
    "/{user_id}/status",
    response_model=UserResponse,
    summary="更新用户状态（管理员）",
    description="启用或禁用用户账户（仅管理员）",
    dependencies=[Depends(require_admin)],
    responses={
        200: {"description": "状态已更新"},
        403: {"description": "需要管理员权限"},
        404: {"description": "用户未找到"},
    },
)
async def update_user_status(
    user_id: int,
    is_active: bool = Query(..., description="新的激活状态"),
) -> UserResponse:
    """
    启用或禁用用户账户。

    仅管理员的 endpoint，用于管理用户访问权限。

    Args:
        user_id: 用户的 ID
        is_active: 账户是否应该激活

    Returns:
        更新后的 UserResponse

    Raises:
        HTTPException 404: 如果用户未找到
    """
    from server.api.services.user_service import UserService
    from server.api.middleware.exception_handlers import NotFoundException

    user_service = UserService()
    user = await user_service.update_user_status(user_id, is_active)

    if not user:
        raise NotFoundException(resource="User", identifier=user_id)

    logger.info(
        "User status updated",
        user_id=user_id,
        is_active=is_active,
    )

    return user
