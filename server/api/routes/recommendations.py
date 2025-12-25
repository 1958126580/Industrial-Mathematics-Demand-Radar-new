"""
IMDRS V2.0 Recommendations Routes

This module provides endpoints for personalized recommendations.

Endpoints:
- GET /recommendations/skills: Get skill recommendations
- GET /recommendations/industries: Get industry recommendations
- GET /recommendations/companies: Get company recommendations
- GET /recommendations/papers: Get research paper recommendations
- GET /recommendations/personalized: Get full personalized recommendations
"""

from typing import List, Optional

from fastapi import APIRouter, Depends, Query
import structlog

from server.api.middleware.auth import get_current_user, get_current_active_user
from server.api.schemas.user import UserResponse

logger = structlog.get_logger(__name__)

router = APIRouter()


@router.get(
    "/skills",
    response_model=List[dict],
    summary="Get Skill Recommendations",
    description="Get personalized skill learning recommendations",
    responses={
        200: {"description": "Recommendations retrieved"},
    },
)
async def get_skill_recommendations(
    current_user: UserResponse = Depends(get_current_active_user),
    based_on: str = Query("gap", description="Basis: gap/trending/profile"),
    industry_id: Optional[int] = Query(None, description="Target industry"),
    limit: int = Query(10, ge=1, le=50, description="Maximum recommendations"),
) -> List[dict]:
    """
    Get personalized skill learning recommendations.

    Based on the user's current skills, interests, and market trends,
    recommends skills to learn for career advancement.

    Args:
        current_user: The authenticated user
        based_on: Recommendation basis (gap scores, trends, or profile match)
        industry_id: Optional target industry
        limit: Maximum number of recommendations

    Returns:
        List of recommended skills with reasons
    """
    from server.api.services.recommendation_service import RecommendationService

    rec_service = RecommendationService()

    recommendations = await rec_service.get_skill_recommendations(
        user_id=current_user.id,
        based_on=based_on,
        industry_id=industry_id,
        limit=limit,
    )

    return recommendations


@router.get(
    "/industries",
    response_model=List[dict],
    summary="Get Industry Recommendations",
    description="Get industry recommendations based on user skills",
    responses={
        200: {"description": "Recommendations retrieved"},
    },
)
async def get_industry_recommendations(
    current_user: UserResponse = Depends(get_current_active_user),
    limit: int = Query(5, ge=1, le=20, description="Maximum recommendations"),
) -> List[dict]:
    """
    Get industry recommendations based on user skills.

    Identifies industries where the user's skills are most valuable
    and in-demand.

    Args:
        current_user: The authenticated user
        limit: Maximum number of recommendations

    Returns:
        List of recommended industries with match scores
    """
    from server.api.services.recommendation_service import RecommendationService

    rec_service = RecommendationService()

    recommendations = await rec_service.get_industry_recommendations(
        user_id=current_user.id,
        limit=limit,
    )

    return recommendations


@router.get(
    "/companies",
    response_model=List[dict],
    summary="Get Company Recommendations",
    description="Get company recommendations based on skill match",
    responses={
        200: {"description": "Recommendations retrieved"},
    },
)
async def get_company_recommendations(
    current_user: UserResponse = Depends(get_current_active_user),
    industry_id: Optional[int] = Query(None, description="Filter by industry"),
    limit: int = Query(10, ge=1, le=50, description="Maximum recommendations"),
) -> List[dict]:
    """
    Get company recommendations based on skill match.

    Identifies companies actively hiring for skills the user has,
    with the highest match scores.

    Args:
        current_user: The authenticated user
        industry_id: Optional industry filter
        limit: Maximum number of recommendations

    Returns:
        List of recommended companies with match reasons
    """
    from server.api.services.recommendation_service import RecommendationService

    rec_service = RecommendationService()

    recommendations = await rec_service.get_company_recommendations(
        user_id=current_user.id,
        industry_id=industry_id,
        limit=limit,
    )

    return recommendations


@router.get(
    "/papers",
    response_model=List[dict],
    summary="Get Research Paper Recommendations",
    description="Get relevant research paper recommendations",
    responses={
        200: {"description": "Recommendations retrieved"},
    },
)
async def get_paper_recommendations(
    current_user: UserResponse = Depends(get_current_active_user),
    skill_id: Optional[int] = Query(None, description="Focus on specific skill"),
    limit: int = Query(10, ge=1, le=50, description="Maximum recommendations"),
) -> List[dict]:
    """
    Get research paper recommendations.

    Based on user's skills and interests, recommends relevant
    academic papers for professional development.

    Args:
        current_user: The authenticated user
        skill_id: Optional skill focus
        limit: Maximum number of recommendations

    Returns:
        List of recommended papers with relevance reasons
    """
    from server.api.services.recommendation_service import RecommendationService

    rec_service = RecommendationService()

    recommendations = await rec_service.get_paper_recommendations(
        user_id=current_user.id,
        skill_id=skill_id,
        limit=limit,
    )

    return recommendations


@router.get(
    "/personalized",
    response_model=dict,
    summary="Get Full Personalized Recommendations",
    description="Get complete personalized recommendations across all categories",
    responses={
        200: {"description": "Recommendations retrieved"},
    },
)
async def get_personalized_recommendations(
    current_user: UserResponse = Depends(get_current_active_user),
) -> dict:
    """
    Get complete personalized recommendations.

    Returns a comprehensive set of recommendations across all
    categories: skills, industries, companies, and papers.

    Args:
        current_user: The authenticated user

    Returns:
        Complete recommendation set with all categories
    """
    from server.api.services.recommendation_service import RecommendationService

    rec_service = RecommendationService()

    recommendations = await rec_service.get_personalized_recommendations(
        user_id=current_user.id,
    )

    logger.info(
        "Personalized recommendations generated",
        user_id=current_user.id,
    )

    return recommendations


@router.get(
    "/career-path",
    response_model=dict,
    summary="Get Career Path Recommendations",
    description="Get recommended career development paths",
    responses={
        200: {"description": "Career paths retrieved"},
    },
)
async def get_career_path_recommendations(
    current_user: UserResponse = Depends(get_current_active_user),
    target_role: Optional[str] = Query(None, description="Target job role"),
    target_industry: Optional[int] = Query(None, description="Target industry"),
) -> dict:
    """
    Get career path recommendations.

    Analyzes the user's current skills and provides a roadmap
    for career advancement.

    Args:
        current_user: The authenticated user
        target_role: Optional target job role
        target_industry: Optional target industry

    Returns:
        Career path with skill milestones
    """
    from server.api.services.recommendation_service import RecommendationService

    rec_service = RecommendationService()

    career_path = await rec_service.get_career_path(
        user_id=current_user.id,
        target_role=target_role,
        target_industry=target_industry,
    )

    return career_path


@router.post(
    "/feedback",
    response_model=dict,
    summary="Submit Recommendation Feedback",
    description="Provide feedback on a recommendation to improve future results",
    responses={
        200: {"description": "Feedback recorded"},
    },
)
async def submit_feedback(
    recommendation_id: str = Query(..., description="Recommendation ID"),
    feedback_type: str = Query(..., description="Feedback type: helpful/not_helpful/irrelevant"),
    current_user: UserResponse = Depends(get_current_active_user),
) -> dict:
    """
    Submit feedback on a recommendation.

    Helps improve the recommendation engine by recording user feedback.

    Args:
        recommendation_id: ID of the recommendation
        feedback_type: Type of feedback
        current_user: The authenticated user

    Returns:
        Confirmation of feedback recording
    """
    from server.api.services.recommendation_service import RecommendationService

    rec_service = RecommendationService()

    await rec_service.record_feedback(
        user_id=current_user.id,
        recommendation_id=recommendation_id,
        feedback_type=feedback_type,
    )

    logger.info(
        "Recommendation feedback recorded",
        user_id=current_user.id,
        recommendation_id=recommendation_id,
        feedback_type=feedback_type,
    )

    return {
        "message": "Feedback recorded successfully",
        "recommendation_id": recommendation_id,
    }
