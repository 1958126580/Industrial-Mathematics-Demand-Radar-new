"""
IMDRS V2.0 文档 Schemas

本模块定义了文档实体的 Pydantic 模型:
- 职位发布
- 研究论文
- 专利
- 新闻文章

文档是原始数据源,从中提取和分析技能、行业和趋势。
"""

from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field, HttpUrl


class DocumentType(str, Enum):
    """
    系统中的文档类型。
    """

    JOB_POSTING = "job_posting"
    RESEARCH_PAPER = "research_paper"
    PATENT = "patent"
    NEWS_ARTICLE = "news_article"
    INDUSTRY_REPORT = "industry_report"
    OTHER = "other"


class DocumentSource(str, Enum):
    """
    文档的数据来源。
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
    文档的处理状态。
    """

    RAW = "raw"  # 刚摄入,未处理
    PROCESSING = "processing"  # 正在分析中
    PROCESSED = "processed"  # 分析完成
    FAILED = "failed"  # 处理失败
    ARCHIVED = "archived"  # 旧的,不再活跃


class ExtractedSkill(BaseModel):
    """
    从文档中提取的技能。

    表示 NLP 技能提取的结果。
    """

    skill_id: Optional[int] = Field(
        default=None,
        description="匹配的技能实体 ID(如果匹配)",
    )
    skill_name: str = Field(
        description="提取的技能名称/短语",
        examples=["machine learning"],
    )
    confidence: float = Field(
        ge=0,
        le=1,
        description="提取的置信度分数",
        examples=[0.95],
    )
    context: Optional[str] = Field(
        default=None,
        max_length=500,
        description="周围的文本上下文",
    )
    start_position: Optional[int] = Field(
        default=None,
        description="文本中的起始位置",
    )
    end_position: Optional[int] = Field(
        default=None,
        description="文本中的结束位置",
    )


class DocumentBase(BaseModel):
    """
    具有公共字段的基础文档 schema。
    """

    title: str = Field(
        min_length=1,
        max_length=500,
        description="文档标题",
        examples=["Senior Data Scientist - Machine Learning"],
    )
    document_type: DocumentType = Field(
        description="文档类型",
        examples=[DocumentType.JOB_POSTING],
    )
    source: DocumentSource = Field(
        description="文档来源",
        examples=[DocumentSource.LINKEDIN],
    )
    content: str = Field(
        min_length=1,
        max_length=100000,
        description="完整的文档内容/文本",
    )
    url: Optional[HttpUrl] = Field(
        default=None,
        description="文档的源 URL",
    )
    external_id: Optional[str] = Field(
        default=None,
        max_length=200,
        description="来自源系统的外部 ID",
    )


class DocumentCreate(DocumentBase):
    """
    文档创建 schema。

    用于将新文档摄入系统。
    """

    # 职位发布特定字段
    company_name: Optional[str] = Field(
        default=None,
        max_length=200,
        description="公司名称(用于职位发布)",
    )
    location: Optional[str] = Field(
        default=None,
        max_length=200,
        description="位置(用于职位发布)",
    )
    salary_range: Optional[str] = Field(
        default=None,
        max_length=100,
        description="薪资范围(用于职位发布)",
    )

    # 研究论文特定字段
    authors: Optional[List[str]] = Field(
        default=None,
        max_length=50,
        description="作者(用于论文)",
    )
    abstract: Optional[str] = Field(
        default=None,
        max_length=5000,
        description="摘要(用于论文)",
    )
    doi: Optional[str] = Field(
        default=None,
        max_length=100,
        description="DOI(用于论文)",
    )
    publication_venue: Optional[str] = Field(
        default=None,
        max_length=300,
        description="期刊/会议名称",
    )

    # 专利特定字段
    patent_number: Optional[str] = Field(
        default=None,
        max_length=50,
        description="专利号",
    )
    inventors: Optional[List[str]] = Field(
        default=None,
        max_length=50,
        description="专利发明人",
    )
    assignee: Optional[str] = Field(
        default=None,
        max_length=200,
        description="专利受让人/所有者",
    )

    # 通用元数据
    published_date: Optional[datetime] = Field(
        default=None,
        description="发布/发表日期",
    )
    metadata: Optional[Dict[str, Any]] = Field(
        default=None,
        description="额外的源特定元数据",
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
    文档响应 schema。

    获取文档信息时返回。
    """

    id: int = Field(
        description="唯一文档标识符",
        examples=[1],
    )
    title: str = Field(
        description="文档标题",
    )
    document_type: DocumentType = Field(
        description="文档类型",
    )
    source: DocumentSource = Field(
        description="文档来源",
    )
    status: DocumentStatus = Field(
        description="处理状态",
    )
    url: Optional[HttpUrl] = Field(
        default=None,
        description="源 URL",
    )
    external_id: Optional[str] = Field(
        default=None,
        description="外部 ID",
    )

    # 提取的信息
    extracted_skills: Optional[List[ExtractedSkill]] = Field(
        default=None,
        description="从文档中提取的技能",
    )
    industry_ids: Optional[List[int]] = Field(
        default=None,
        description="分类的行业 ID",
    )
    company_id: Optional[int] = Field(
        default=None,
        description="关联的公司 ID",
    )

    # 类型特定字段(摘要)
    company_name: Optional[str] = Field(
        default=None,
        description="公司名称(职位发布)",
    )
    location: Optional[str] = Field(
        default=None,
        description="位置",
    )
    authors: Optional[List[str]] = Field(
        default=None,
        description="作者(论文)",
    )

    # 时间戳
    published_date: Optional[datetime] = Field(
        default=None,
        description="发布日期",
    )
    ingested_at: datetime = Field(
        description="文档摄入时间",
    )
    processed_at: Optional[datetime] = Field(
        default=None,
        description="处理完成时间",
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
    带完整内容的详细文档响应。

    用于文档详情视图的扩展 schema。
    """

    content: str = Field(
        description="完整的文档内容",
    )
    abstract: Optional[str] = Field(
        default=None,
        description="摘要(论文)",
    )
    salary_range: Optional[str] = Field(
        default=None,
        description="薪资范围(职位)",
    )
    doi: Optional[str] = Field(
        default=None,
        description="DOI(论文)",
    )
    patent_number: Optional[str] = Field(
        default=None,
        description="专利号",
    )
    metadata: Optional[Dict[str, Any]] = Field(
        default=None,
        description="完整的元数据",
    )

    class Config:
        from_attributes = True


class DocumentFilter(BaseModel):
    """
    文档过滤参数。
    """

    document_type: Optional[DocumentType] = Field(
        default=None,
        description="按文档类型过滤",
    )
    source: Optional[DocumentSource] = Field(
        default=None,
        description="按来源过滤",
    )
    status: Optional[DocumentStatus] = Field(
        default=None,
        description="按处理状态过滤",
    )
    industry_id: Optional[int] = Field(
        default=None,
        description="按行业过滤",
    )
    skill_id: Optional[int] = Field(
        default=None,
        description="按技能过滤",
    )
    company_id: Optional[int] = Field(
        default=None,
        description="按公司过滤",
    )
    start_date: Optional[datetime] = Field(
        default=None,
        description="按发布日期过滤(从)",
    )
    end_date: Optional[datetime] = Field(
        default=None,
        description="按发布日期过滤(到)",
    )
    search_query: Optional[str] = Field(
        default=None,
        max_length=500,
        description="全文搜索查询",
    )


class DocumentBulkCreate(BaseModel):
    """
    批量文档创建的 schema。
    """

    documents: List[DocumentCreate] = Field(
        min_length=1,
        max_length=100,
        description="要创建的文档列表(最多100个)",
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
    文档处理的结果。
    """

    document_id: int = Field(
        description="已处理的文档 ID",
    )
    success: bool = Field(
        description="处理是否成功",
    )
    skills_extracted: int = Field(
        ge=0,
        description="提取的技能数量",
    )
    industries_classified: int = Field(
        ge=0,
        description="分类的行业数量",
    )
    processing_time_ms: float = Field(
        ge=0,
        description="处理时间(毫秒)",
    )
    error: Optional[str] = Field(
        default=None,
        description="如果失败则显示错误消息",
    )
