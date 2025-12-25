"""
IMDRS V2.0 Document Schemas

This module defines Pydantic models for document entities:
- Job postings
- Research papers
- Patents
- News articles

Documents are the raw data sources from which skills, industries,
and trends are extracted and analyzed.
"""

from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field, HttpUrl


class DocumentType(str, Enum):
    """
    Types of documents in the system.
    """

    JOB_POSTING = "job_posting"
    RESEARCH_PAPER = "research_paper"
    PATENT = "patent"
    NEWS_ARTICLE = "news_article"
    INDUSTRY_REPORT = "industry_report"
    OTHER = "other"


class DocumentSource(str, Enum):
    """
    Data sources for documents.
    """

    LINKEDIN = "linkedin"
    INDEED = "indeed"
    GLASSDOOR = "glassdoor"
    ARXIV = "arxiv"
    CROSSREF = "crossref"
    USPTO = "uspto"
    ESPACENET = "espacenet"
    NEWS_API = "news_api"
    MANUAL = "manual"
    OTHER = "other"


class DocumentStatus(str, Enum):
    """
    Processing status of documents.
    """

    RAW = "raw"  # Just ingested, not processed
    PROCESSING = "processing"  # Currently being analyzed
    PROCESSED = "processed"  # Analysis complete
    FAILED = "failed"  # Processing failed
    ARCHIVED = "archived"  # Old, no longer active


class ExtractedSkill(BaseModel):
    """
    A skill extracted from a document.

    Represents the result of NLP skill extraction.
    """

    skill_id: Optional[int] = Field(
        default=None,
        description="ID of matched skill entity (if matched)",
    )
    skill_name: str = Field(
        description="Extracted skill name/phrase",
        examples=["machine learning"],
    )
    confidence: float = Field(
        ge=0,
        le=1,
        description="Extraction confidence score",
        examples=[0.95],
    )
    context: Optional[str] = Field(
        default=None,
        max_length=500,
        description="Surrounding text context",
    )
    start_position: Optional[int] = Field(
        default=None,
        description="Start position in text",
    )
    end_position: Optional[int] = Field(
        default=None,
        description="End position in text",
    )


class DocumentBase(BaseModel):
    """
    Base document schema with common fields.
    """

    title: str = Field(
        min_length=1,
        max_length=500,
        description="Document title",
        examples=["Senior Data Scientist - Machine Learning"],
    )
    document_type: DocumentType = Field(
        description="Type of document",
        examples=[DocumentType.JOB_POSTING],
    )
    source: DocumentSource = Field(
        description="Source of the document",
        examples=[DocumentSource.LINKEDIN],
    )
    content: str = Field(
        min_length=1,
        max_length=100000,
        description="Full document content/text",
    )
    url: Optional[HttpUrl] = Field(
        default=None,
        description="Source URL of the document",
    )
    external_id: Optional[str] = Field(
        default=None,
        max_length=200,
        description="External ID from source system",
    )


class DocumentCreate(DocumentBase):
    """
    Document creation schema.

    Used when ingesting new documents into the system.
    """

    # Job posting specific fields
    company_name: Optional[str] = Field(
        default=None,
        max_length=200,
        description="Company name (for job postings)",
    )
    location: Optional[str] = Field(
        default=None,
        max_length=200,
        description="Location (for job postings)",
    )
    salary_range: Optional[str] = Field(
        default=None,
        max_length=100,
        description="Salary range (for job postings)",
    )

    # Research paper specific fields
    authors: Optional[List[str]] = Field(
        default=None,
        max_length=50,
        description="Authors (for papers)",
    )
    abstract: Optional[str] = Field(
        default=None,
        max_length=5000,
        description="Abstract (for papers)",
    )
    doi: Optional[str] = Field(
        default=None,
        max_length=100,
        description="DOI (for papers)",
    )
    publication_venue: Optional[str] = Field(
        default=None,
        max_length=300,
        description="Journal/conference name",
    )

    # Patent specific fields
    patent_number: Optional[str] = Field(
        default=None,
        max_length=50,
        description="Patent number",
    )
    inventors: Optional[List[str]] = Field(
        default=None,
        max_length=50,
        description="Patent inventors",
    )
    assignee: Optional[str] = Field(
        default=None,
        max_length=200,
        description="Patent assignee/owner",
    )

    # Common metadata
    published_date: Optional[datetime] = Field(
        default=None,
        description="Publication/posting date",
    )
    metadata: Optional[Dict[str, Any]] = Field(
        default=None,
        description="Additional source-specific metadata",
    )

    class Config:
        json_schema_extra = {
            "example": {
                "title": "Senior Data Scientist - Machine Learning",
                "document_type": "job_posting",
                "source": "linkedin",
                "content": "We are looking for a Senior Data Scientist...",
                "company_name": "TechCorp Inc.",
                "location": "San Francisco, CA",
                "url": "https://linkedin.com/jobs/123",
            }
        }


class DocumentResponse(BaseModel):
    """
    Document response schema.

    Returned when fetching document information.
    """

    id: int = Field(
        description="Unique document identifier",
        examples=[1],
    )
    title: str = Field(
        description="Document title",
    )
    document_type: DocumentType = Field(
        description="Type of document",
    )
    source: DocumentSource = Field(
        description="Document source",
    )
    status: DocumentStatus = Field(
        description="Processing status",
    )
    url: Optional[HttpUrl] = Field(
        default=None,
        description="Source URL",
    )
    external_id: Optional[str] = Field(
        default=None,
        description="External ID",
    )

    # Extracted information
    extracted_skills: Optional[List[ExtractedSkill]] = Field(
        default=None,
        description="Skills extracted from document",
    )
    industry_ids: Optional[List[int]] = Field(
        default=None,
        description="Classified industry IDs",
    )
    company_id: Optional[int] = Field(
        default=None,
        description="Associated company ID",
    )

    # Type-specific fields (summarized)
    company_name: Optional[str] = Field(
        default=None,
        description="Company name (job postings)",
    )
    location: Optional[str] = Field(
        default=None,
        description="Location",
    )
    authors: Optional[List[str]] = Field(
        default=None,
        description="Authors (papers)",
    )

    # Timestamps
    published_date: Optional[datetime] = Field(
        default=None,
        description="Publication date",
    )
    ingested_at: datetime = Field(
        description="When document was ingested",
    )
    processed_at: Optional[datetime] = Field(
        default=None,
        description="When processing completed",
    )

    class Config:
        from_attributes = True
        json_schema_extra = {
            "example": {
                "id": 1,
                "title": "Senior Data Scientist",
                "document_type": "job_posting",
                "source": "linkedin",
                "status": "processed",
                "company_name": "TechCorp",
                "extracted_skills": [
                    {"skill_name": "machine learning", "confidence": 0.95}
                ],
                "ingested_at": "2024-01-01T00:00:00Z",
            }
        }


class DocumentDetailResponse(DocumentResponse):
    """
    Detailed document response with full content.

    Extended schema for document detail views.
    """

    content: str = Field(
        description="Full document content",
    )
    abstract: Optional[str] = Field(
        default=None,
        description="Abstract (papers)",
    )
    salary_range: Optional[str] = Field(
        default=None,
        description="Salary range (jobs)",
    )
    doi: Optional[str] = Field(
        default=None,
        description="DOI (papers)",
    )
    patent_number: Optional[str] = Field(
        default=None,
        description="Patent number",
    )
    metadata: Optional[Dict[str, Any]] = Field(
        default=None,
        description="Full metadata",
    )

    class Config:
        from_attributes = True


class DocumentFilter(BaseModel):
    """
    Document filtering parameters.
    """

    document_type: Optional[DocumentType] = Field(
        default=None,
        description="Filter by document type",
    )
    source: Optional[DocumentSource] = Field(
        default=None,
        description="Filter by source",
    )
    status: Optional[DocumentStatus] = Field(
        default=None,
        description="Filter by processing status",
    )
    industry_id: Optional[int] = Field(
        default=None,
        description="Filter by industry",
    )
    skill_id: Optional[int] = Field(
        default=None,
        description="Filter by skill",
    )
    company_id: Optional[int] = Field(
        default=None,
        description="Filter by company",
    )
    start_date: Optional[datetime] = Field(
        default=None,
        description="Filter by publication date (from)",
    )
    end_date: Optional[datetime] = Field(
        default=None,
        description="Filter by publication date (to)",
    )
    search_query: Optional[str] = Field(
        default=None,
        max_length=500,
        description="Full-text search query",
    )


class DocumentBulkCreate(BaseModel):
    """
    Schema for bulk document creation.
    """

    documents: List[DocumentCreate] = Field(
        min_length=1,
        max_length=100,
        description="List of documents to create (max 100)",
    )

    class Config:
        json_schema_extra = {
            "example": {
                "documents": [
                    {
                        "title": "Data Scientist",
                        "document_type": "job_posting",
                        "source": "linkedin",
                        "content": "Job description...",
                    }
                ]
            }
        }


class DocumentProcessingResult(BaseModel):
    """
    Result of document processing.
    """

    document_id: int = Field(
        description="Processed document ID",
    )
    success: bool = Field(
        description="Whether processing succeeded",
    )
    skills_extracted: int = Field(
        ge=0,
        description="Number of skills extracted",
    )
    industries_classified: int = Field(
        ge=0,
        description="Number of industries classified",
    )
    processing_time_ms: float = Field(
        ge=0,
        description="Processing time in milliseconds",
    )
    error: Optional[str] = Field(
        default=None,
        description="Error message if failed",
    )
