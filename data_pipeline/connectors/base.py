"""
IMDRS V2.0 Base Connector

This module provides the abstract base class for all data source connectors.
All connectors inherit from this class and implement the required methods.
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
    Unified document schema for ingested data.

    All connectors normalize their output to this format before
    passing to the processing pipeline.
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
        Initialize a raw document.

        Args:
            source: Data source identifier (e.g., "linkedin", "arxiv")
            source_id: Unique ID from the source system
            document_type: Type of document (job_posting, paper, patent, news)
            title: Document title
            content: Full document content/text
            url: Source URL
            published_date: Publication/posting date
            metadata: Additional source-specific metadata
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
        """Convert to dictionary for storage."""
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
    Abstract base class for all data source connectors.

    Provides common functionality for:
    - Rate limiting
    - Retry logic
    - Robots.txt compliance
    - Error handling
    - Logging

    Subclasses must implement:
    - fetch(): Main data fetching method
    - normalize(): Convert source data to RawDocument
    """

    def __init__(
        self,
        rate_limit: float = None,
        max_concurrent: int = None,
        respect_robots: bool = None,
    ):
        """
        Initialize the connector.

        Args:
            rate_limit: Seconds between requests (default from settings)
            max_concurrent: Maximum concurrent requests
            respect_robots: Whether to respect robots.txt
        """
        self.rate_limit = rate_limit or settings.SCRAPER_RATE_LIMIT
        self.max_concurrent = max_concurrent or settings.SCRAPER_MAX_CONCURRENT
        self.respect_robots = respect_robots if respect_robots is not None else settings.SCRAPER_RESPECT_ROBOTS_TXT

        self._last_request_time = 0
        self._semaphore = asyncio.Semaphore(self.max_concurrent)
        self._session: Optional[aiohttp.ClientSession] = None
        self._robots_cache: Dict[str, Any] = {}

    async def _get_session(self) -> aiohttp.ClientSession:
        """Get or create HTTP session."""
        if self._session is None or self._session.closed:
            timeout = aiohttp.ClientTimeout(total=settings.SCRAPER_TIMEOUT)
            self._session = aiohttp.ClientSession(
                timeout=timeout,
                headers={"User-Agent": settings.SCRAPER_USER_AGENT},
            )
        return self._session

    async def close(self) -> None:
        """Close the HTTP session."""
        if self._session and not self._session.closed:
            await self._session.close()

    async def _rate_limit_wait(self) -> None:
        """Wait to respect rate limit."""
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
        Make an HTTP request with rate limiting and retries.

        Args:
            url: Request URL
            method: HTTP method
            **kwargs: Additional request arguments

        Returns:
            Response object

        Raises:
            aiohttp.ClientError: On request failure after retries
        """
        async with self._semaphore:
            await self._rate_limit_wait()

            session = await self._get_session()

            logger.debug("Making request", url=url, method=method)

            async with session.request(method, url, **kwargs) as response:
                response.raise_for_status()
                return response

    async def _fetch_text(self, url: str, **kwargs) -> str:
        """Fetch URL and return text content."""
        async with self._semaphore:
            await self._rate_limit_wait()

            session = await self._get_session()

            async with session.get(url, **kwargs) as response:
                response.raise_for_status()
                return await response.text()

    async def _fetch_json(self, url: str, **kwargs) -> Any:
        """Fetch URL and return JSON content."""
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
        Fetch documents from the data source.

        Args:
            query: Search query or filter
            **kwargs: Source-specific parameters

        Yields:
            RawDocument instances
        """
        pass

    @abstractmethod
    def normalize(self, raw_data: Any) -> RawDocument:
        """
        Normalize source data to RawDocument format.

        Args:
            raw_data: Raw data from the source

        Returns:
            Normalized RawDocument
        """
        pass

    async def run(
        self,
        query: Optional[str] = None,
        max_documents: Optional[int] = None,
        **kwargs,
    ) -> List[RawDocument]:
        """
        Run the connector and collect documents.

        Args:
            query: Search query
            max_documents: Maximum documents to fetch
            **kwargs: Additional parameters

        Returns:
            List of fetched documents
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
