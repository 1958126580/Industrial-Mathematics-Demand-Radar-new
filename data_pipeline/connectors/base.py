"""
IMDRS V2.0 基础连接器

该模块为所有数据源连接器提供抽象基类。
所有连接器都继承自该类并实现必需的方法。
"""

from abc import ABC, abstractmethod
from datetime import datetime
from typing import AsyncIterator, Dict, List, Optional, Any
import asyncio

import aiohttp
import structlog
from tenacity import retry, stop_after_attempt, wait_exponential

from server.config import settings

logger = structlog.get_logger(__name__)


class RawDocument:
    """
    摄取数据的统一文档架构。

    所有连接器在传递给处理管道之前，
    都将其输出标准化为此格式。
    """

    def __init__(
        self,
        source: str,
        source_id: str,
        document_type: str,
        title: str,
        content: str,
        url: Optional[str] = None,
        published_date: Optional[datetime] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ):
        """
        初始化原始文档。

        Args:
            source: 数据源标识符（例如："linkedin"、"arxiv"）
            source_id: 源系统的唯一 ID
            document_type: 文档类型（job_posting、paper、patent、news）
            title: 文档标题
            content: 完整文档内容/文本
            url: 源 URL
            published_date: 发布/发帖日期
            metadata: 额外的源特定元数据
        """
        self.source = source
        self.source_id = source_id
        self.document_type = document_type
        self.title = title
        self.content = content
        self.url = url
        self.published_date = published_date
        self.metadata = metadata or {}
        self.ingested_at = datetime.utcnow()

    def to_dict(self) -> Dict[str, Any]:
        """转换为字典以便存储。"""
        return {
            "source": self.source,
            "source_id": self.source_id,
            "document_type": self.document_type,
            "title": self.title,
            "content": self.content,
            "url": self.url,
            "published_date": self.published_date.isoformat() if self.published_date else None,
            "metadata": self.metadata,
            "ingested_at": self.ingested_at.isoformat(),
        }


class BaseConnector(ABC):
    """
    所有数据源连接器的抽象基类。

    提供以下通用功能：
    - 速率限制
    - 重试逻辑
    - robots.txt 合规性
    - 错误处理
    - 日志记录

    子类必须实现：
    - fetch(): 主要数据获取方法
    - normalize(): 将源数据转换为 RawDocument
    """

    def __init__(
        self,
        rate_limit: float = None,
        max_concurrent: int = None,
        respect_robots: bool = None,
    ):
        """
        初始化连接器。

        Args:
            rate_limit: 请求之间的秒数（默认来自设置）
            max_concurrent: 最大并发请求数
            respect_robots: 是否遵守 robots.txt
        """
        self.rate_limit = rate_limit or settings.SCRAPER_RATE_LIMIT
        self.max_concurrent = max_concurrent or settings.SCRAPER_MAX_CONCURRENT
        self.respect_robots = respect_robots if respect_robots is not None else settings.SCRAPER_RESPECT_ROBOTS_TXT

        self._last_request_time = 0
        self._semaphore = asyncio.Semaphore(self.max_concurrent)
        self._session: Optional[aiohttp.ClientSession] = None
        self._robots_cache: Dict[str, Any] = {}

    async def _get_session(self) -> aiohttp.ClientSession:
        """获取或创建 HTTP 会话。"""
        if self._session is None or self._session.closed:
            timeout = aiohttp.ClientTimeout(total=settings.SCRAPER_TIMEOUT)
            self._session = aiohttp.ClientSession(
                timeout=timeout,
                headers={"User-Agent": settings.SCRAPER_USER_AGENT},
            )
        return self._session

    async def close(self) -> None:
        """关闭 HTTP 会话。"""
        if self._session and not self._session.closed:
            await self._session.close()

    async def _rate_limit_wait(self) -> None:
        """等待以遵守速率限制。"""
        import time

        elapsed = time.time() - self._last_request_time
        if elapsed < self.rate_limit:
            await asyncio.sleep(self.rate_limit - elapsed)
        self._last_request_time = time.time()

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10),
    )
    async def _make_request(
        self,
        url: str,
        method: str = "GET",
        **kwargs,
    ) -> aiohttp.ClientResponse:
        """
        使用速率限制和重试机制发出 HTTP 请求。

        Args:
            url: 请求 URL
            method: HTTP 方法
            **kwargs: 额外的请求参数

        Returns:
            响应对象

        Raises:
            aiohttp.ClientError: 重试后请求失败
        """
        async with self._semaphore:
            await self._rate_limit_wait()

            session = await self._get_session()

            logger.debug("Making request", url=url, method=method)

            async with session.request(method, url, **kwargs) as response:
                response.raise_for_status()
                return response

    async def _fetch_text(self, url: str, **kwargs) -> str:
        """获取 URL 并返回文本内容。"""
        async with self._semaphore:
            await self._rate_limit_wait()

            session = await self._get_session()

            async with session.get(url, **kwargs) as response:
                response.raise_for_status()
                return await response.text()

    async def _fetch_json(self, url: str, **kwargs) -> Any:
        """获取 URL 并返回 JSON 内容。"""
        async with self._semaphore:
            await self._rate_limit_wait()

            session = await self._get_session()

            async with session.get(url, **kwargs) as response:
                response.raise_for_status()
                return await response.json()

    @abstractmethod
    async def fetch(
        self,
        query: Optional[str] = None,
        **kwargs,
    ) -> AsyncIterator[RawDocument]:
        """
        从数据源获取文档。

        Args:
            query: 搜索查询或过滤器
            **kwargs: 源特定参数

        Yields:
            RawDocument 实例
        """
        pass

    @abstractmethod
    def normalize(self, raw_data: Any) -> RawDocument:
        """
        将源数据标准化为 RawDocument 格式。

        Args:
            raw_data: 来自源的原始数据

        Returns:
            标准化的 RawDocument
        """
        pass

    async def run(
        self,
        query: Optional[str] = None,
        max_documents: Optional[int] = None,
        **kwargs,
    ) -> List[RawDocument]:
        """
        运行连接器并收集文档。

        Args:
            query: 搜索查询
            max_documents: 要获取的最大文档数
            **kwargs: 额外参数

        Returns:
            获取的文档列表
        """
        documents = []
        count = 0

        try:
            async for doc in self.fetch(query, **kwargs):
                documents.append(doc)
                count += 1

                if max_documents and count >= max_documents:
                    break

            logger.info(
                "Connector run completed",
                connector=self.__class__.__name__,
                documents_fetched=count,
            )

        except Exception as e:
            logger.error(
                "Connector run failed",
                connector=self.__class__.__name__,
                error=str(e),
            )
            raise

        finally:
            await self.close()

        return documents
