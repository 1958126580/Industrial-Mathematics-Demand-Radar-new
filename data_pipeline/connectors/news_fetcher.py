"""
IMDRS V2.0 News & Industry Trend Fetcher

This module provides news and industry report aggregation.
Uses RSS feeds and news APIs to gather industry trends.
"""

from datetime import datetime
from typing import AsyncIterator, Any, Dict, List, Optional
import xml.etree.ElementTree as ET

import structlog

from data_pipeline.connectors.base import BaseConnector, RawDocument
from server.config import settings

logger = structlog.get_logger(__name__)


class NewsIndustryTrendFetcher(BaseConnector):
    """
    News and industry trend aggregator.

    Fetches news articles and industry reports relevant to
    mathematical skills and industry demands.
    """

    # RSS feeds for industry news
    RSS_FEEDS = [
        ("mit_tech_review", "https://www.technologyreview.com/feed/"),
        ("hbr", "https://hbr.org/feed"),
        ("arxiv_cs", "http://arxiv.org/rss/cs.AI"),
    ]

    def __init__(
        self,
        feeds: Optional[List[tuple]] = None,
        **kwargs,
    ):
        """
        Initialize the news fetcher.

        Args:
            feeds: List of (name, url) tuples for RSS feeds
            **kwargs: Base connector arguments
        """
        super().__init__(**kwargs)
        self.feeds = feeds or self.RSS_FEEDS
        self.news_api_key = settings.NEWS_API_KEY

    async def fetch(
        self,
        query: Optional[str] = None,
        max_results: int = 50,
        **kwargs,
    ) -> AsyncIterator[RawDocument]:
        """
        Fetch news from configured sources.

        Args:
            query: Search query for filtering
            max_results: Maximum results per source

        Yields:
            RawDocument for each article
        """
        # Fetch from RSS feeds
        for feed_name, feed_url in self.feeds:
            try:
                async for doc in self._fetch_rss(feed_name, feed_url, max_results):
                    yield doc
            except Exception as e:
                logger.warning(f"RSS feed {feed_name} failed", error=str(e))

        # Fetch from News API if configured
        if self.news_api_key and query:
            try:
                async for doc in self._fetch_news_api(query, max_results):
                    yield doc
            except Exception as e:
                logger.warning("News API fetch failed", error=str(e))

    async def _fetch_rss(
        self,
        feed_name: str,
        feed_url: str,
        max_results: int,
    ) -> AsyncIterator[RawDocument]:
        """
        Fetch articles from an RSS feed.

        Args:
            feed_name: Feed identifier
            feed_url: RSS feed URL
            max_results: Maximum items

        Yields:
            RawDocument for each article
        """
        logger.info(f"Fetching RSS feed: {feed_name}")

        try:
            xml_content = await self._fetch_text(feed_url)

            root = ET.fromstring(xml_content)

            # Handle both RSS and Atom formats
            items = root.findall(".//item") or root.findall(".//{http://www.w3.org/2005/Atom}entry")

            for i, item in enumerate(items[:max_results]):
                try:
                    raw_data = self._parse_rss_item(item, feed_name)
                    if raw_data:
                        yield self.normalize(raw_data)
                except Exception as e:
                    logger.warning("Failed to parse RSS item", error=str(e))

        except Exception as e:
            logger.error(f"RSS fetch failed: {feed_name}", error=str(e))

    def _parse_rss_item(self, item: ET.Element, feed_name: str) -> Optional[Dict]:
        """
        Parse an RSS/Atom item.

        Args:
            item: XML element
            feed_name: Source feed name

        Returns:
            Parsed article data
        """
        try:
            # Try RSS format first
            title_elem = item.find("title")
            title = title_elem.text if title_elem is not None else ""

            desc_elem = item.find("description")
            description = desc_elem.text if desc_elem is not None else ""

            link_elem = item.find("link")
            link = link_elem.text if link_elem is not None else ""

            date_elem = item.find("pubDate")
            pub_date = None
            if date_elem is not None and date_elem.text:
                try:
                    from email.utils import parsedate_to_datetime

                    pub_date = parsedate_to_datetime(date_elem.text)
                except Exception:
                    pass

            # Try Atom format if RSS didn't work
            if not title:
                ns = {"atom": "http://www.w3.org/2005/Atom"}
                title_elem = item.find("atom:title", ns)
                title = title_elem.text if title_elem is not None else ""

                content_elem = item.find("atom:content", ns) or item.find("atom:summary", ns)
                description = content_elem.text if content_elem is not None else ""

                link_elem = item.find("atom:link[@href]", ns)
                link = link_elem.get("href", "") if link_elem is not None else ""

            return {
                "title": title.strip() if title else "",
                "description": description.strip() if description else "",
                "url": link.strip() if link else "",
                "published_date": pub_date,
                "source": feed_name,
            }

        except Exception as e:
            logger.warning("RSS item parsing failed", error=str(e))
            return None

    async def _fetch_news_api(
        self,
        query: str,
        max_results: int,
    ) -> AsyncIterator[RawDocument]:
        """
        Fetch from NewsAPI.

        Args:
            query: Search query
            max_results: Maximum results

        Yields:
            RawDocument for each article
        """
        base_url = "https://newsapi.org/v2/everything"

        params = {
            "q": query,
            "sortBy": "publishedAt",
            "pageSize": min(max_results, 100),
            "apiKey": self.news_api_key,
        }

        try:
            data = await self._fetch_json(base_url, params=params)

            for article in data.get("articles", []):
                try:
                    raw_data = {
                        "title": article.get("title", ""),
                        "description": article.get("description", "") or article.get("content", ""),
                        "url": article.get("url", ""),
                        "published_date": self._parse_date(article.get("publishedAt")),
                        "source": article.get("source", {}).get("name", "news_api"),
                        "author": article.get("author"),
                    }
                    yield self.normalize(raw_data)
                except Exception as e:
                    logger.warning("Failed to parse news article", error=str(e))

        except Exception as e:
            logger.error("News API fetch failed", error=str(e))

    def _parse_date(self, date_str: Optional[str]) -> Optional[datetime]:
        """Parse ISO date string."""
        if not date_str:
            return None
        try:
            return datetime.fromisoformat(date_str.replace("Z", "+00:00"))
        except ValueError:
            return None

    def normalize(self, raw_data: Any) -> RawDocument:
        """
        Normalize article data to RawDocument format.

        Args:
            raw_data: Parsed article data dict

        Returns:
            Normalized RawDocument
        """
        import hashlib

        content = f"{raw_data.get('title', '')}\n\n"
        content += raw_data.get("description", "")

        # Generate ID from URL
        url = raw_data.get("url", "")
        source_id = hashlib.md5(url.encode()).hexdigest()[:16]

        return RawDocument(
            source=raw_data.get("source", "news"),
            source_id=source_id,
            document_type="news_article",
            title=raw_data.get("title", "Untitled"),
            content=content,
            url=url,
            published_date=raw_data.get("published_date"),
            metadata={
                "author": raw_data.get("author"),
            },
        )
