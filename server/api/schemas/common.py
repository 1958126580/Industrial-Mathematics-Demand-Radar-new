"""
IMDRS V2.0 通用 Schemas

本模块定义了在多个 API 端点中使用的通用 Pydantic 模型:
- 分页参数和响应
- 排序参数
- 健康检查响应
- 通用包装器模型

这些 schemas 确保了整个 API 中通用模式的一致行为。
"""

from datetime import datetime
from typing import Any, Generic, List, Optional, TypeVar

from pydantic import BaseModel, Field, field_validator


# 用于分页响应的泛型类型变量
T = TypeVar("T")


class PaginationParams(BaseModel):
    """
    分页查询参数。

    用于通过查询参数控制列表端点中的分页。

    Attributes:
        page: 当前页码(从1开始)
        page_size: 每页项目数
        offset: 为数据库查询计算的偏移量(只读)
    """

    page: int = Field(
        default=1,
        ge=1,
        description="页码(从1开始)",
        examples=[1],
    )
    page_size: int = Field(
        default=20,
        ge=1,
        le=100,
        description="每页项目数(最多100个)",
        examples=[20],
    )

    @property
    def offset(self) -> int:
        """计算数据库查询的偏移量。"""
        return (self.page - 1) * self.page_size

    @property
    def limit(self) -> int:
        """数据库查询中 page_size 的别名。"""
        return self.page_size


class SortParams(BaseModel):
    """
    排序查询参数。

    用于通过查询参数控制列表端点中的排序。

    Attributes:
        sort_by: 要排序的字段名
        sort_order: 排序方向(asc 或 desc)
    """

    sort_by: Optional[str] = Field(
        default=None,
        description="要排序的字段",
        examples=["created_at", "name"],
    )
    sort_order: str = Field(
        default="desc",
        pattern="^(asc|desc)$",
        description="排序顺序(asc 或 desc)",
        examples=["desc"],
    )

    @field_validator("sort_order")
    @classmethod
    def validate_sort_order(cls, v: str) -> str:
        """确保排序顺序为小写。"""
        return v.lower()


class PaginatedResponse(BaseModel, Generic[T]):
    """
    通用分页响应包装器。

    使用分页元数据包装项目列表,用于列表端点。

    Type Parameters:
        T: 响应中项目的类型

    Attributes:
        items: 响应项目列表
        total: 项目总数(跨所有页面)
        page: 当前页码
        page_size: 每页项目数
        total_pages: 总页数
        has_next: 是否还有更多页面
        has_prev: 是否有之前的页面
    """

    items: List[T] = Field(
        description="当前页面的项目列表",
    )
    total: int = Field(
        ge=0,
        description="所有页面的项目总数",
        examples=[100],
    )
    page: int = Field(
        ge=1,
        description="当前页码",
        examples=[1],
    )
    page_size: int = Field(
        ge=1,
        description="每页项目数",
        examples=[20],
    )
    total_pages: int = Field(
        ge=0,
        description="总页数",
        examples=[5],
    )
    has_next: bool = Field(
        description="是否有更多页面",
        examples=[True],
    )
    has_prev: bool = Field(
        description="是否有之前的页面",
        examples=[False],
    )

    @classmethod
    def create(
        cls,
        items: List[T],
        total: int,
        page: int,
        page_size: int,
    ) -> "PaginatedResponse[T]":
        """
        创建分页响应的工厂方法。

        从提供的值自动计算分页元数据。

        Args:
            items: 当前页面的项目列表
            total: 项目总数
            page: 当前页码
            page_size: 每页项目数

        Returns:
            带有计算元数据的 PaginatedResponse
        """
        total_pages = (total + page_size - 1) // page_size if total > 0 else 0

        return cls(
            items=items,
            total=total,
            page=page,
            page_size=page_size,
            total_pages=total_pages,
            has_next=page < total_pages,
            has_prev=page > 1,
        )

    class Config:
        json_schema_extra = {
            "example": {
                "items": [],
                "total": 100,
                "page": 1,
                "page_size": 20,
                "total_pages": 5,
                "has_next": True,
                "has_prev": False,
            }
        }


class HealthResponse(BaseModel):
    """
    健康检查端点响应。

    提供有关服务健康状况及其依赖项的信息。

    Attributes:
        status: 总体健康状态
        timestamp: 健康检查的时间
        version: 应用程序版本
        services: 各个服务的健康状态
    """

    status: str = Field(
        description="总体健康状态",
        examples=["healthy", "degraded", "unhealthy"],
    )
    timestamp: datetime = Field(
        description="健康检查的时间",
    )
    version: str = Field(
        description="应用程序版本",
        examples=["2.0.0"],
    )
    services: dict[str, dict[str, Any]] = Field(
        description="各个服务的健康状态",
        examples=[
            {
                "database": {"status": "healthy", "latency_ms": 5},
                "redis": {"status": "healthy", "latency_ms": 1},
                "elasticsearch": {"status": "degraded", "error": "High latency"},
            }
        ],
    )

    class Config:
        json_schema_extra = {
            "example": {
                "status": "healthy",
                "timestamp": "2024-01-01T00:00:00Z",
                "version": "2.0.0",
                "services": {
                    "database": {"status": "healthy", "latency_ms": 5},
                    "redis": {"status": "healthy", "latency_ms": 1},
                    "elasticsearch": {"status": "healthy", "latency_ms": 10},
                },
            }
        }


class MessageResponse(BaseModel):
    """
    不返回数据的操作的简单消息响应。

    用于删除操作、状态更新等。

    Attributes:
        message: 人类可读的状态消息
        success: 操作是否成功
    """

    message: str = Field(
        description="状态消息",
        examples=["Resource deleted successfully"],
    )
    success: bool = Field(
        default=True,
        description="操作是否成功",
    )

    class Config:
        json_schema_extra = {
            "example": {
                "message": "Resource deleted successfully",
                "success": True,
            }
        }


class BulkOperationResponse(BaseModel):
    """
    批量操作(批量创建、更新、删除)的响应。

    提供成功和失败操作的摘要。

    Attributes:
        total_requested: 请求的项目总数
        successful: 成功操作的数量
        failed: 失败操作的数量
        errors: 失败项目的错误详情列表
    """

    total_requested: int = Field(
        description="请求中的项目总数",
        examples=[10],
    )
    successful: int = Field(
        description="成功操作的数量",
        examples=[8],
    )
    failed: int = Field(
        description="失败操作的数量",
        examples=[2],
    )
    errors: Optional[List[dict[str, Any]]] = Field(
        default=None,
        description="失败项目的错误详情",
        examples=[[{"index": 3, "error": "Duplicate entry"}]],
    )

    class Config:
        json_schema_extra = {
            "example": {
                "total_requested": 10,
                "successful": 8,
                "failed": 2,
                "errors": [
                    {"index": 3, "error": "Duplicate entry"},
                    {"index": 7, "error": "Invalid data"},
                ],
            }
        }


class DateRangeFilter(BaseModel):
    """
    时间查询的日期范围过滤器。

    用于在特定时间段内过滤结果。

    Attributes:
        start_date: 日期范围的开始(包含)
        end_date: 日期范围的结束(包含)
    """

    start_date: Optional[datetime] = Field(
        default=None,
        description="用于过滤的开始日期(包含)",
    )
    end_date: Optional[datetime] = Field(
        default=None,
        description="用于过滤的结束日期(包含)",
    )

    @field_validator("end_date")
    @classmethod
    def validate_date_range(cls, v: Optional[datetime], info) -> Optional[datetime]:
        """确保 end_date 在 start_date 之后。"""
        if v is not None and info.data.get("start_date") is not None:
            if v < info.data["start_date"]:
                raise ValueError("end_date must be after start_date")
        return v


class SearchQuery(BaseModel):
    """
    全文搜索查询参数。

    用于具有高级过滤选项的搜索端点。

    Attributes:
        query: 搜索查询字符串
        fields: 要搜索的特定字段
        fuzzy: 启用模糊匹配以容忍拼写错误
        highlight: 在结果中包含高亮片段
    """

    query: str = Field(
        min_length=1,
        max_length=500,
        description="搜索查询字符串",
        examples=["machine learning optimization"],
    )
    fields: Optional[List[str]] = Field(
        default=None,
        description="要搜索的特定字段",
        examples=[["title", "description"]],
    )
    fuzzy: bool = Field(
        default=True,
        description="启用模糊匹配以容忍拼写错误",
    )
    highlight: bool = Field(
        default=True,
        description="在结果中包含高亮片段",
    )


class IDList(BaseModel):
    """
    用于批量操作的 ID 列表。

    用于批量删除、批量更新等。

    Attributes:
        ids: 资源 ID 列表
    """

    ids: List[int] = Field(
        min_length=1,
        max_length=100,
        description="资源 ID 列表(最多100个)",
        examples=[[1, 2, 3, 4, 5]],
    )
