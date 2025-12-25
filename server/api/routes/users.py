"""
IMDRS V2.0 User Routes

This module provides user management endpoints for profile operations,
skill management, and user settings.

Endpoints:
- GET /users/me: Get current user profile
- PUT /users/me: Update current user profile
- GET /users/me/skills: Get user's skills
- POST /users/me/skills: Add/update skills
- DELETE /users/me/skills/{skill_id}: Remove skill
- POST /users/me/resume: Upload and parse resume
- GET /users/{id}: Get user by ID (admin only)
- GET /users: List users (admin only)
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
    summary="Get Current User Profile",
    description="Get the authenticated user's full profile including skills and stats",
    responses={
        200: {"description": "User profile retrieved"},
        401: {"description": "Not authenticated"},
    },
)
async def get_current_user_profile(
    current_user: UserResponse = Depends(get_current_active_user),
) -> UserProfile:
    """
    Get the current authenticated user's profile.

    Returns the full profile including skills, workspace memberships,
    alert counts, and recommendation scores.

    Args:
        current_user: The authenticated user from JWT

    Returns:
        UserProfile: Complete user profile with computed fields
    """
    from server.api.services.user_service import UserService

    user_service = UserService()
    profile = await user_service.get_user_profile(current_user.id)

    return profile


@router.put(
    "/me",
    response_model=UserResponse,
    summary="Update Current User Profile",
    description="Update the authenticated user's profile information",
    responses={
        200: {"description": "Profile updated successfully"},
        401: {"description": "Not authenticated"},
    },
)
async def update_current_user_profile(
    update_data: UserUpdate,
    current_user: UserResponse = Depends(get_current_active_user),
) -> UserResponse:
    """
    Update the current user's profile.

    Only provided fields will be updated. Email cannot be changed
    through this endpoint.

    Args:
        update_data: Fields to update
        current_user: The authenticated user

    Returns:
        UserResponse: Updated user information
    """
    from server.api.services.user_service import UserService

    user_service = UserService()
    updated_user = await user_service.update_user(current_user.id, update_data)

    logger.info("User profile updated", user_id=current_user.id)

    return updated_user


@router.get(
    "/me/skills",
    response_model=List[UserSkill],
    summary="Get User Skills",
    description="Get all skills in the user's profile",
    responses={
        200: {"description": "Skills retrieved"},
    },
)
async def get_user_skills(
    current_user: UserResponse = Depends(get_current_active_user),
) -> List[UserSkill]:
    """
    Get all skills associated with the current user.

    Returns skills with proficiency levels and experience information.

    Args:
        current_user: The authenticated user

    Returns:
        List of user skills with proficiency information
    """
    from server.api.services.user_service import UserService

    user_service = UserService()
    skills = await user_service.get_user_skills(current_user.id)

    return skills


@router.post(
    "/me/skills",
    response_model=List[UserSkill],
    summary="Add/Update User Skills",
    description="Add new skills or update existing skill proficiencies",
    responses={
        200: {"description": "Skills updated"},
        404: {"description": "Skill not found"},
    },
)
async def update_user_skills(
    skills_data: UserSkillBulkUpdate,
    current_user: UserResponse = Depends(get_current_active_user),
) -> List[UserSkill]:
    """
    Add or update skills in the user's profile.

    If a skill already exists, its proficiency is updated.
    New skills are added to the profile.

    Args:
        skills_data: Skills to add or update
        current_user: The authenticated user

    Returns:
        Updated list of user skills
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
    summary="Remove User Skill",
    description="Remove a skill from the user's profile",
    responses={
        200: {"description": "Skill removed"},
        404: {"description": "Skill not in profile"},
    },
)
async def remove_user_skill(
    skill_id: int,
    current_user: UserResponse = Depends(get_current_active_user),
) -> MessageResponse:
    """
    Remove a skill from the user's profile.

    Args:
        skill_id: ID of the skill to remove
        current_user: The authenticated user

    Returns:
        MessageResponse confirming removal

    Raises:
        HTTPException 404: If skill is not in user's profile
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
    summary="Upload and Parse Resume",
    description="Upload a resume/CV to extract and add skills to profile",
    responses={
        200: {"description": "Resume parsed and skills extracted"},
        400: {"description": "Invalid file format"},
        413: {"description": "File too large"},
    },
)
async def upload_resume(
    file: UploadFile = File(..., description="Resume file (PDF or DOCX)"),
    current_user: UserResponse = Depends(get_current_active_user),
) -> List[UserSkill]:
    """
    Upload and parse a resume to extract skills.

    Accepts PDF or DOCX files. Extracts mathematical and technical
    skills from the resume and adds them to the user's profile.

    Args:
        file: Uploaded resume file
        current_user: The authenticated user

    Returns:
        List of extracted and added skills

    Raises:
        HTTPException 400: If file format is not supported
        HTTPException 413: If file exceeds size limit
    """
    from server.api.services.user_service import UserService
    from server.api.services.resume_parser import ResumeParser

    # Validate file extension
    if file.filename:
        extension = "." + file.filename.rsplit(".", 1)[-1].lower()
        if extension not in settings.ALLOWED_UPLOAD_EXTENSIONS:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"File type not supported. Allowed: {settings.ALLOWED_UPLOAD_EXTENSIONS}",
            )

    # Read file content
    content = await file.read()

    # Check file size
    if len(content) > settings.MAX_UPLOAD_SIZE:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"File too large. Maximum size: {settings.MAX_UPLOAD_SIZE // (1024*1024)}MB",
        )

    # Parse resume and extract skills
    parser = ResumeParser()
    extracted_skills = await parser.parse_and_extract_skills(content, file.filename)

    # Add skills to user profile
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
    summary="Get Personalized Recommendations",
    description="Get skill and career recommendations based on user profile",
    responses={
        200: {"description": "Recommendations retrieved"},
    },
)
async def get_user_recommendations(
    current_user: UserResponse = Depends(get_current_active_user),
    limit: int = Query(10, ge=1, le=50, description="Number of recommendations"),
) -> dict:
    """
    Get personalized recommendations for the current user.

    Based on the user's skills, interests, and market trends,
    provides recommendations for:
    - Skills to learn
    - Industries to target
    - Companies hiring
    - Relevant research papers

    Args:
        current_user: The authenticated user
        limit: Maximum number of recommendations per category

    Returns:
        Dict with recommendations by category
    """
    from server.api.services.recommendation_service import RecommendationService

    rec_service = RecommendationService()
    recommendations = await rec_service.get_user_recommendations(
        user_id=current_user.id,
        limit=limit,
    )

    return recommendations


# =============================================================================
# Admin Routes
# =============================================================================


@router.get(
    "",
    response_model=PaginatedResponse[UserResponse],
    summary="List Users (Admin)",
    description="List all users with pagination (admin only)",
    dependencies=[Depends(require_admin)],
    responses={
        200: {"description": "Users retrieved"},
        403: {"description": "Admin access required"},
    },
)
async def list_users(
    page: int = Query(1, ge=1, description="Page number"),
    page_size: int = Query(20, ge=1, le=100, description="Items per page"),
    search: Optional[str] = Query(None, description="Search by name or email"),
    is_active: Optional[bool] = Query(None, description="Filter by active status"),
) -> PaginatedResponse[UserResponse]:
    """
    List all users with filtering and pagination.

    Admin-only endpoint for user management.

    Args:
        page: Page number (1-indexed)
        page_size: Number of items per page
        search: Optional search query
        is_active: Optional active status filter

    Returns:
        Paginated list of users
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
    summary="Get User by ID (Admin)",
    description="Get a specific user's information (admin only)",
    dependencies=[Depends(require_admin)],
    responses={
        200: {"description": "User retrieved"},
        403: {"description": "Admin access required"},
        404: {"description": "User not found"},
    },
)
async def get_user_by_id(
    user_id: int,
) -> UserResponse:
    """
    Get a user's information by ID.

    Admin-only endpoint for viewing any user's profile.

    Args:
        user_id: The user's ID

    Returns:
        UserResponse with the user's information

    Raises:
        HTTPException 404: If user not found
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
    summary="Update User Status (Admin)",
    description="Enable or disable a user account (admin only)",
    dependencies=[Depends(require_admin)],
    responses={
        200: {"description": "Status updated"},
        403: {"description": "Admin access required"},
        404: {"description": "User not found"},
    },
)
async def update_user_status(
    user_id: int,
    is_active: bool = Query(..., description="New active status"),
) -> UserResponse:
    """
    Enable or disable a user account.

    Admin-only endpoint for managing user access.

    Args:
        user_id: The user's ID
        is_active: Whether the account should be active

    Returns:
        Updated UserResponse

    Raises:
        HTTPException 404: If user not found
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
