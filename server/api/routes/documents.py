"""
IMDRS V2.0 文档路由

本模块提供文档管理和摄取的 endpoint。

Endpoints:
- GET /documents: 列出文档并支持筛选
- POST /documents: 摄取新文档
- POST /documents/bulk: 批量文档摄取
- GET /documents/{id}: 获取文档详情
- POST /documents/{id}/process: 处理/重新处理文档
- DELETE /documents/{id}: 删除文档
"""

from typing import List, Optional

from fastapi import APIRouter, Depends, Query, status, BackgroundTasks
import structlog

from server.api.middleware.auth import get_current_active_user, require_admin
from server.api.schemas.document import (
    DocumentCreate,
    DocumentResponse,
    DocumentDetailResponse,
    DocumentFilter,
    DocumentType,
    DocumentSource,
    DocumentStatus,
    DocumentBulkCreate,
    DocumentProcessingResult,
)
from server.api.schemas.common import PaginatedResponse, MessageResponse, BulkOperationResponse
from server.api.schemas.user import UserResponse
from server.api.middleware.exception_handlers import NotFoundException

logger = structlog.get_logger(__name__)

router = APIRouter()


@router.get(
    "",
    response_model=PaginatedResponse[DocumentResponse],
    summary="列出文档",
    description="获取可选筛选的文档分页列表",
    responses={
        200: {"description": "文档已检索"},
    },
)
async def list_documents(
    page: int = Query(1, ge=1, description="页码"),
    page_size: int = Query(20, ge=1, le=100, description="每页项数"),
    document_type: Optional[DocumentType] = Query(None, description="按类型筛选"),
    source: Optional[DocumentSource] = Query(None, description="按来源筛选"),
    status: Optional[DocumentStatus] = Query(None, description="按状态筛选"),
    industry_id: Optional[int] = Query(None, description="按行业筛选"),
    skill_id: Optional[int] = Query(None, description="按技能筛选"),
    search: Optional[str] = Query(None, description="在标题和内容中搜索"),
) -> PaginatedResponse[DocumentResponse]:
    """
    列出文档并支持筛选和分页。

    Args:
        page: 页码
        page_size: 每页项数
        document_type: 按文档类型筛选
        source: 按数据源筛选
        status: 按处理状态筛选
        industry_id: 按分类行业筛选
        skill_id: 按提取技能筛选
        search: 全文搜索查询

    Returns:
        文档的分页列表
    """
    from server.api.services.document_service import DocumentService

    document_service = DocumentService()

    filters = DocumentFilter(
        document_type=document_type,
        source=source,
        status=status,
        industry_id=industry_id,
        skill_id=skill_id,
        search_query=search,
    )

    documents, total = await document_service.list_documents(
        filters=filters,
        page=page,
        page_size=page_size,
    )

    return PaginatedResponse.create(
        items=documents,
        total=total,
        page=page,
        page_size=page_size,
    )


@router.post(
    "",
    response_model=DocumentResponse,
    status_code=status.HTTP_201_CREATED,
    summary="摄取文档",
    description="向系统添加新文档",
    dependencies=[Depends(require_admin)],
    responses={
        201: {"description": "文档已创建"},
        409: {"description": "文档已存在"},
    },
)
async def create_document(
    document_data: DocumentCreate,
    background_tasks: BackgroundTasks,
    current_user: UserResponse = Depends(get_current_active_user),
) -> DocumentResponse:
    """
    向系统摄取新文档。

    文档将被加入队列，在后台进行处理（技能提取、行业分类）。

    Args:
        document_data: 文档数据
        background_tasks: 后台任务处理器
        current_user: 已认证的用户

    Returns:
        已创建的文档
    """
    from server.api.services.document_service import DocumentService

    document_service = DocumentService()

    document = await document_service.create_document(document_data)

    # 加入队列进行后台处理
    background_tasks.add_task(
        process_document_task,
        document_id=document.id,
    )

    logger.info(
        "Document ingested",
        document_id=document.id,
        document_type=document.document_type,
        source=document.source,
    )

    return document


@router.post(
    "/bulk",
    response_model=BulkOperationResponse,
    summary="批量摄取文档",
    description="一次添加多个文档",
    dependencies=[Depends(require_admin)],
    responses={
        200: {"description": "批量操作已完成"},
    },
)
async def bulk_create_documents(
    bulk_data: DocumentBulkCreate,
    background_tasks: BackgroundTasks,
    current_user: UserResponse = Depends(get_current_active_user),
) -> BulkOperationResponse:
    """
    批量摄取多个文档。

    所有文档都将加入队列进行后台处理。

    Args:
        bulk_data: 要创建的文档列表
        background_tasks: 后台任务处理器
        current_user: 已认证的用户

    Returns:
        批量操作结果摘要
    """
    from server.api.services.document_service import DocumentService

    document_service = DocumentService()

    successful = 0
    failed = 0
    errors = []

    for i, doc_data in enumerate(bulk_data.documents):
        try:
            document = await document_service.create_document(doc_data)
            background_tasks.add_task(
                process_document_task,
                document_id=document.id,
            )
            successful += 1
        except Exception as e:
            failed += 1
            errors.append({"index": i, "error": str(e)})

    logger.info(
        "Bulk document ingestion",
        successful=successful,
        failed=failed,
        created_by=current_user.id,
    )

    return BulkOperationResponse(
        total_requested=len(bulk_data.documents),
        successful=successful,
        failed=failed,
        errors=errors if errors else None,
    )


@router.get(
    "/{document_id}",
    response_model=DocumentDetailResponse,
    summary="获取文档详情",
    description="获取文档的完整详情，包括内容",
    responses={
        200: {"description": "文档已检索"},
        404: {"description": "文档未找到"},
    },
)
async def get_document(
    document_id: int,
) -> DocumentDetailResponse:
    """
    获取文档的完整详情，包括内容。

    Args:
        document_id: 文档的 ID

    Returns:
        完整的文档详情

    Raises:
        HTTPException 404: 如果文档未找到
    """
    from server.api.services.document_service import DocumentService

    document_service = DocumentService()
    document = await document_service.get_document_detail(document_id)

    if not document:
        raise NotFoundException(resource="Document", identifier=document_id)

    return document


@router.post(
    "/{document_id}/process",
    response_model=DocumentProcessingResult,
    summary="处理文档",
    description="处理或重新处理文档以提取技能",
    dependencies=[Depends(require_admin)],
    responses={
        200: {"description": "处理已完成"},
        404: {"description": "文档未找到"},
    },
)
async def process_document(
    document_id: int,
    force: bool = Query(False, description="即使已处理也强制重新处理"),
) -> DocumentProcessingResult:
    """
    处理文档以进行技能提取和行业分类。

    Args:
        document_id: 文档的 ID
        force: 如果已完成也强制重新处理

    Returns:
        包含提取计数的处理结果

    Raises:
        HTTPException 404: 如果文档未找到
    """
    from server.api.services.document_service import DocumentService

    document_service = DocumentService()

    # 验证文档是否存在
    document = await document_service.get_document_by_id(document_id)
    if not document:
        raise NotFoundException(resource="Document", identifier=document_id)

    result = await document_service.process_document(document_id, force=force)

    logger.info(
        "Document processed",
        document_id=document_id,
        skills_extracted=result.skills_extracted,
    )

    return result


@router.delete(
    "/{document_id}",
    response_model=MessageResponse,
    summary="删除文档",
    description="从系统中删除文档",
    dependencies=[Depends(require_admin)],
    responses={
        200: {"description": "文档已删除"},
        404: {"description": "文档未找到"},
    },
)
async def delete_document(
    document_id: int,
    current_user: UserResponse = Depends(get_current_active_user),
) -> MessageResponse:
    """
    从系统中删除文档。

    Args:
        document_id: 文档的 ID
        current_user: 已认证的用户

    Returns:
        确认消息

    Raises:
        HTTPException 404: 如果文档未找到
    """
    from server.api.services.document_service import DocumentService

    document_service = DocumentService()
    success = await document_service.delete_document(document_id)

    if not success:
        raise NotFoundException(resource="Document", identifier=document_id)

    logger.info(
        "Document deleted",
        document_id=document_id,
        deleted_by=current_user.id,
    )

    return MessageResponse(
        message=f"Document {document_id} deleted successfully",
        success=True,
    )


@router.get(
    "/stats/summary",
    response_model=dict,
    summary="获取文档统计",
    description="获取已摄取文档的摘要统计",
    responses={
        200: {"description": "统计已检索"},
    },
)
async def get_document_stats() -> dict:
    """
    获取文档的摘要统计。

    返回按类型、来源和处理状态的计数。

    Returns:
        统计摘要
    """
    from server.api.services.document_service import DocumentService

    document_service = DocumentService()
    stats = await document_service.get_document_stats()

    return stats


# 后台任务函数
async def process_document_task(document_id: int) -> None:
    """
    处理文档的后台任务。

    Args:
        document_id: 要处理的文档
    """
    from server.api.services.document_service import DocumentService

    document_service = DocumentService()
    try:
        await document_service.process_document(document_id)
        logger.info("Document processed in background", document_id=document_id)
    except Exception as e:
        logger.error(
            "Background document processing failed",
            document_id=document_id,
            error=str(e),
        )
