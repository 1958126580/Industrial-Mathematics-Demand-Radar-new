"""
IMDRS V2.0 推荐路由

本模块提供个性化推荐的 endpoint。

Endpoints:
- GET /recommendations/skills: 获取技能推荐
- GET /recommendations/industries: 获取行业推荐
- GET /recommendations/companies: 获取公司推荐
- GET /recommendations/papers: 获取研究论文推荐
- GET /recommendations/personalized: 获取完整的个性化推荐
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
    summary="获取技能推荐",
    description="获取个性化的技能学习推荐",
    responses={
        200: {"description": "推荐已检索"},
    },
)
async def get_skill_recommendations(
    current_user: UserResponse = Depends(get_current_active_user),
    based_on: str = Query("gap", description="依据：gap/trending/profile"),
    industry_id: Optional[int] = Query(None, description="目标行业"),
    limit: int = Query(10, ge=1, le=50, description="最大推荐数"),
) -> List[dict]:
    """
    获取个性化的技能学习推荐。

    基于用户当前技能、兴趣和市场趋势，推荐要学习的技能以促进职业发展。

    Args:
        current_user: 已认证的用户
        based_on: 推荐依据（缺口评分、趋势或资料匹配）
        industry_id: 可选的目标行业
        limit: 最大推荐数

    Returns:
        包含推荐理由的技能列表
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
    summary="获取行业推荐",
    description="基于用户技能获取行业推荐",
    responses={
        200: {"description": "推荐已检索"},
    },
)
async def get_industry_recommendations(
    current_user: UserResponse = Depends(get_current_active_user),
    limit: int = Query(5, ge=1, le=20, description="最大推荐数"),
) -> List[dict]:
    """
    基于用户技能获取行业推荐。

    识别用户技能最有价值且需求旺盛的行业。

    Args:
        current_user: 已认证的用户
        limit: 最大推荐数

    Returns:
        包含匹配评分的推荐行业列表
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
    summary="获取公司推荐",
    description="基于技能匹配获取公司推荐",
    responses={
        200: {"description": "推荐已检索"},
    },
)
async def get_company_recommendations(
    current_user: UserResponse = Depends(get_current_active_user),
    industry_id: Optional[int] = Query(None, description="按行业筛选"),
    limit: int = Query(10, ge=1, le=50, description="最大推荐数"),
) -> List[dict]:
    """
    基于技能匹配获取公司推荐。

    识别正在积极招聘用户拥有的技能的公司，匹配评分最高。

    Args:
        current_user: 已认证的用户
        industry_id: 可选的行业筛选
        limit: 最大推荐数

    Returns:
        包含匹配理由的推荐公司列表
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
    summary="获取研究论文推荐",
    description="获取相关的研究论文推荐",
    responses={
        200: {"description": "推荐已检索"},
    },
)
async def get_paper_recommendations(
    current_user: UserResponse = Depends(get_current_active_user),
    skill_id: Optional[int] = Query(None, description="专注于特定技能"),
    limit: int = Query(10, ge=1, le=50, description="最大推荐数"),
) -> List[dict]:
    """
    获取研究论文推荐。

    基于用户的技能和兴趣，推荐相关的学术论文以促进专业发展。

    Args:
        current_user: 已认证的用户
        skill_id: 可选的技能聚焦
        limit: 最大推荐数

    Returns:
        包含相关性理由的推荐论文列表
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
    summary="获取完整的个性化推荐",
    description="获取所有类别的完整个性化推荐",
    responses={
        200: {"description": "推荐已检索"},
    },
)
async def get_personalized_recommendations(
    current_user: UserResponse = Depends(get_current_active_user),
) -> dict:
    """
    获取完整的个性化推荐。

    返回所有类别的综合推荐集：技能、行业、公司和论文。

    Args:
        current_user: 已认证的用户

    Returns:
        包含所有类别的完整推荐集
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
    summary="获取职业路径推荐",
    description="获取推荐的职业发展路径",
    responses={
        200: {"description": "职业路径已检索"},
    },
)
async def get_career_path_recommendations(
    current_user: UserResponse = Depends(get_current_active_user),
    target_role: Optional[str] = Query(None, description="目标职位角色"),
    target_industry: Optional[int] = Query(None, description="目标行业"),
) -> dict:
    """
    获取职业路径推荐。

    分析用户当前技能并提供职业发展路线图。

    Args:
        current_user: 已认证的用户
        target_role: 可选的目标职位角色
        target_industry: 可选的目标行业

    Returns:
        包含技能里程碑的职业路径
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
    summary="提交推荐反馈",
    description="对推荐提供反馈以改进未来结果",
    responses={
        200: {"description": "反馈已记录"},
    },
)
async def submit_feedback(
    recommendation_id: str = Query(..., description="推荐 ID"),
    feedback_type: str = Query(..., description="反馈类型：helpful/not_helpful/irrelevant"),
    current_user: UserResponse = Depends(get_current_active_user),
) -> dict:
    """
    对推荐提交反馈。

    通过记录用户反馈来帮助改进推荐引擎。

    Args:
        recommendation_id: 推荐的 ID
        feedback_type: 反馈类型
        current_user: 已认证的用户

    Returns:
        反馈记录确认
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
