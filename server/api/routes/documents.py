"""
IMDRS V2.0 Documents Routes

This module provides endpoints for document management and ingestion.

Endpoints:
- GET /documents: List documents with filtering
- POST /documents: Ingest new document
- POST /documents/bulk: Bulk document ingestion
- GET /documents/{id}: Get document details
- POST /documents/{id}/process: Process/reprocess document
- DELETE /documents/{id}: Delete document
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
    summary="List Documents",
    description="Get a paginated list of documents with optional filtering",
    responses={
        200: {"description": "Documents retrieved"},
    },
)
async def list_documents(
    page: int = Query(1, ge=1, description="Page number"),
    page_size: int = Query(20, ge=1, le=100, description="Items per page"),
    document_type: Optional[DocumentType] = Query(None, description="Filter by type"),
    source: Optional[DocumentSource] = Query(None, description="Filter by source"),
    status: Optional[DocumentStatus] = Query(None, description="Filter by status"),
    industry_id: Optional[int] = Query(None, description="Filter by industry"),
    skill_id: Optional[int] = Query(None, description="Filter by skill"),
    search: Optional[str] = Query(None, description="Search in title and content"),
) -> PaginatedResponse[DocumentResponse]:
    """
    List documents with filtering and pagination.

    Args:
        page: Page number
        page_size: Items per page
        document_type: Filter by document type
        source: Filter by data source
        status: Filter by processing status
        industry_id: Filter by classified industry
        skill_id: Filter by extracted skill
        search: Full-text search query

    Returns:
        Paginated list of documents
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
    summary="Ingest Document",
    description="Add a new document to the system",
    dependencies=[Depends(require_admin)],
    responses={
        201: {"description": "Document created"},
        409: {"description": "Document already exists"},
    },
)
async def create_document(
    document_data: DocumentCreate,
    background_tasks: BackgroundTasks,
    current_user: UserResponse = Depends(get_current_active_user),
) -> DocumentResponse:
    """
    Ingest a new document into the system.

    The document will be queued for processing (skill extraction,
    industry classification) in the background.

    Args:
        document_data: Document data
        background_tasks: Background task handler
        current_user: The authenticated user

    Returns:
        The created document
    """
    from server.api.services.document_service import DocumentService

    document_service = DocumentService()

    document = await document_service.create_document(document_data)

    # Queue for background processing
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
    summary="Bulk Ingest Documents",
    description="Add multiple documents at once",
    dependencies=[Depends(require_admin)],
    responses={
        200: {"description": "Bulk operation completed"},
    },
)
async def bulk_create_documents(
    bulk_data: DocumentBulkCreate,
    background_tasks: BackgroundTasks,
    current_user: UserResponse = Depends(get_current_active_user),
) -> BulkOperationResponse:
    """
    Bulk ingest multiple documents.

    All documents are queued for background processing.

    Args:
        bulk_data: List of documents to create
        background_tasks: Background task handler
        current_user: The authenticated user

    Returns:
        Bulk operation result summary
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
    summary="Get Document Details",
    description="Get full details of a document including content",
    responses={
        200: {"description": "Document retrieved"},
        404: {"description": "Document not found"},
    },
)
async def get_document(
    document_id: int,
) -> DocumentDetailResponse:
    """
    Get full document details including content.

    Args:
        document_id: The document's ID

    Returns:
        Full document details

    Raises:
        HTTPException 404: If document not found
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
    summary="Process Document",
    description="Process or reprocess a document for skill extraction",
    dependencies=[Depends(require_admin)],
    responses={
        200: {"description": "Processing completed"},
        404: {"description": "Document not found"},
    },
)
async def process_document(
    document_id: int,
    force: bool = Query(False, description="Force reprocessing even if already processed"),
) -> DocumentProcessingResult:
    """
    Process a document for skill extraction and industry classification.

    Args:
        document_id: The document's ID
        force: Force reprocessing if already done

    Returns:
        Processing result with extracted counts

    Raises:
        HTTPException 404: If document not found
    """
    from server.api.services.document_service import DocumentService

    document_service = DocumentService()

    # Verify document exists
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
    summary="Delete Document",
    description="Delete a document from the system",
    dependencies=[Depends(require_admin)],
    responses={
        200: {"description": "Document deleted"},
        404: {"description": "Document not found"},
    },
)
async def delete_document(
    document_id: int,
    current_user: UserResponse = Depends(get_current_active_user),
) -> MessageResponse:
    """
    Delete a document from the system.

    Args:
        document_id: The document's ID
        current_user: The authenticated user

    Returns:
        Confirmation message

    Raises:
        HTTPException 404: If document not found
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
    summary="Get Document Statistics",
    description="Get summary statistics about ingested documents",
    responses={
        200: {"description": "Statistics retrieved"},
    },
)
async def get_document_stats() -> dict:
    """
    Get summary statistics about documents.

    Returns counts by type, source, and processing status.

    Returns:
        Statistics summary
    """
    from server.api.services.document_service import DocumentService

    document_service = DocumentService()
    stats = await document_service.get_document_stats()

    return stats


# Background task function
async def process_document_task(document_id: int) -> None:
    """
    Background task to process a document.

    Args:
        document_id: Document to process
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
