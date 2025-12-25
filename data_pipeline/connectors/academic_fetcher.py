"""
IMDRS V2.0 Academic Repository Fetcher

This module provides API integration for academic repositories.
Targets: arXiv, CrossRef, Semantic Scholar, institutional repositories.

Features:
- API-based fetching (no scraping)
- Metadata extraction (authors, abstracts, keywords)
- Math/applied math subject filtering
"""

from datetime import datetime
from typing import AsyncIterator, Any, Dict, List, Optional
import xml.etree.ElementTree as ET

import structlog

from data_pipeline.connectors.base import BaseConnector, RawDocument
from server.config import settings

logger = structlog.get_logger(__name__)


class AcademicRepositoryFetcher(BaseConnector):
    """
    Academic repository fetcher for research papers.

    Uses APIs to fetch paper metadata including titles, abstracts,
    authors, and keywords from academic sources.
    """

    # arXiv category codes for mathematics and related fields
    ARXIV_CATEGORIES = [
        "math.NA",  # Numerical Analysis
        "math.OC",  # Optimization and Control
        "math.ST",  # Statistics Theory
        "math.PR",  # Probability
        "math.DS",  # Dynamical Systems
        "stat.ML",  # Machine Learning
        "cs.LG",  # Learning
        "cs.AI",  # Artificial Intelligence
        "cs.NA",  # Numerical Analysis
        "q-fin.CP",  # Computational Finance
    ]

    def __init__(
        self,
        sources: Optional[List[str]] = None,
        **kwargs,
    ):
        """
        Initialize the academic fetcher.

        Args:
            sources: List of sources to use (default: ["arxiv", "crossref"])
            **kwargs: Base connector arguments
        """
        # Academic APIs are more lenient, but still be respectful
        kwargs.setdefault("rate_limit", settings.ARXIV_API_RATE_LIMIT)
        super().__init__(**kwargs)

        self.sources = sources or ["arxiv", "crossref"]
        self.crossref_mailto = settings.CROSSREF_MAILTO

    async def fetch(
        self,
        query: Optional[str] = None,
        categories: Optional[List[str]] = None,
        max_results: int = 100,
        **kwargs,
    ) -> AsyncIterator[RawDocument]:
        """
        Fetch papers from academic repositories.

        Args:
            query: Search query
            categories: arXiv categories to fetch
            max_results: Maximum results per source

        Yields:
            RawDocument for each paper
        """
        for source in self.sources:
            try:
                if source == "arxiv":
                    async for doc in self._fetch_arxiv(
                        query, categories or self.ARXIV_CATEGORIES, max_results
                    ):
                        yield doc

                elif source == "crossref":
                    async for doc in self._fetch_crossref(query, max_results):
                        yield doc

            except Exception as e:
                logger.error(f"Error fetching from {source}", error=str(e))

    async def _fetch_arxiv(
        self,
        query: Optional[str],
        categories: List[str],
        max_results: int,
    ) -> AsyncIterator[RawDocument]:
        """
        Fetch papers from arXiv API.

        Args:
            query: Search query
            categories: arXiv categories
            max_results: Maximum results

        Yields:
            RawDocument for each paper
        """
        base_url = "http://export.arxiv.org/api/query"

        # Build category query
        cat_query = " OR ".join(f"cat:{cat}" for cat in categories)

        # Add search terms if provided
        if query:
            search_query = f"({cat_query}) AND all:{query}"
        else:
            search_query = cat_query

        params = {
            "search_query": search_query,
            "start": 0,
            "max_results": max_results,
            "sortBy": "submittedDate",
            "sortOrder": "descending",
        }

        logger.info("Fetching from arXiv", categories=len(categories), max_results=max_results)

        try:
            xml_content = await self._fetch_text(base_url, params=params)

            # Parse XML response
            root = ET.fromstring(xml_content)

            # arXiv uses Atom namespace
            ns = {"atom": "http://www.w3.org/2005/Atom", "arxiv": "http://arxiv.org/schemas/atom"}

            for entry in root.findall("atom:entry", ns):
                try:
                    raw_data = self._parse_arxiv_entry(entry, ns)
                    if raw_data:
                        yield self.normalize(raw_data)
                except Exception as e:
                    logger.warning("Failed to parse arXiv entry", error=str(e))

        except Exception as e:
            logger.error("arXiv fetch failed", error=str(e))

    def _parse_arxiv_entry(self, entry: ET.Element, ns: Dict) -> Optional[Dict]:
        """
        Parse an arXiv entry element.

        Args:
            entry: XML element
            ns: Namespace dict

        Returns:
            Parsed paper data
        """
        try:
            # Extract ID
            id_elem = entry.find("atom:id", ns)
            arxiv_id = id_elem.text if id_elem is not None else ""
            # Extract just the ID part
            arxiv_id = arxiv_id.split("/abs/")[-1] if arxiv_id else ""

            # Extract title
            title_elem = entry.find("atom:title", ns)
            title = title_elem.text.strip() if title_elem is not None else ""

            # Extract abstract
            summary_elem = entry.find("atom:summary", ns)
            abstract = summary_elem.text.strip() if summary_elem is not None else ""

            # Extract authors
            authors = []
            for author_elem in entry.findall("atom:author", ns):
                name_elem = author_elem.find("atom:name", ns)
                if name_elem is not None:
                    authors.append(name_elem.text)

            # Extract categories
            categories = []
            for cat_elem in entry.findall("arxiv:primary_category", ns):
                categories.append(cat_elem.get("term", ""))
            for cat_elem in entry.findall("atom:category", ns):
                term = cat_elem.get("term", "")
                if term and term not in categories:
                    categories.append(term)

            # Extract published date
            published_elem = entry.find("atom:published", ns)
            published_date = None
            if published_elem is not None:
                try:
                    published_date = datetime.fromisoformat(
                        published_elem.text.replace("Z", "+00:00")
                    )
                except ValueError:
                    pass

            # Extract URL
            url = f"https://arxiv.org/abs/{arxiv_id}"

            return {
                "arxiv_id": arxiv_id,
                "title": title,
                "abstract": abstract,
                "authors": authors,
                "categories": categories,
                "published_date": published_date,
                "url": url,
                "source": "arxiv",
            }

        except Exception as e:
            logger.warning("arXiv entry parsing failed", error=str(e))
            return None

    async def _fetch_crossref(
        self,
        query: Optional[str],
        max_results: int,
    ) -> AsyncIterator[RawDocument]:
        """
        Fetch papers from CrossRef API.

        Args:
            query: Search query
            max_results: Maximum results

        Yields:
            RawDocument for each paper
        """
        base_url = "https://api.crossref.org/works"

        # Build query for mathematical subjects
        search_query = query or "mathematics statistics machine learning"

        params = {
            "query": search_query,
            "rows": min(max_results, 100),
            "sort": "published",
            "order": "desc",
            "mailto": self.crossref_mailto,
        }

        logger.info("Fetching from CrossRef", query=search_query, max_results=max_results)

        try:
            data = await self._fetch_json(base_url, params=params)

            items = data.get("message", {}).get("items", [])

            for item in items:
                try:
                    raw_data = self._parse_crossref_item(item)
                    if raw_data:
                        yield self.normalize(raw_data)
                except Exception as e:
                    logger.warning("Failed to parse CrossRef item", error=str(e))

        except Exception as e:
            logger.error("CrossRef fetch failed", error=str(e))

    def _parse_crossref_item(self, item: Dict) -> Optional[Dict]:
        """
        Parse a CrossRef work item.

        Args:
            item: CrossRef work dict

        Returns:
            Parsed paper data
        """
        try:
            # Extract DOI
            doi = item.get("DOI", "")

            # Extract title
            titles = item.get("title", [])
            title = titles[0] if titles else ""

            # Extract abstract
            abstract = item.get("abstract", "")

            # Extract authors
            authors = []
            for author in item.get("author", []):
                name = f"{author.get('given', '')} {author.get('family', '')}".strip()
                if name:
                    authors.append(name)

            # Extract published date
            published_date = None
            date_parts = item.get("published-print", {}).get("date-parts", [[]])
            if date_parts and date_parts[0]:
                parts = date_parts[0]
                try:
                    year = parts[0]
                    month = parts[1] if len(parts) > 1 else 1
                    day = parts[2] if len(parts) > 2 else 1
                    published_date = datetime(year, month, day)
                except (ValueError, IndexError):
                    pass

            # Extract URL
            url = f"https://doi.org/{doi}" if doi else ""

            # Extract subjects/keywords
            subjects = item.get("subject", [])

            return {
                "doi": doi,
                "title": title,
                "abstract": abstract,
                "authors": authors,
                "subjects": subjects,
                "published_date": published_date,
                "url": url,
                "source": "crossref",
                "container_title": item.get("container-title", [None])[0],
            }

        except Exception as e:
            logger.warning("CrossRef item parsing failed", error=str(e))
            return None

    def normalize(self, raw_data: Any) -> RawDocument:
        """
        Normalize paper data to RawDocument format.

        Args:
            raw_data: Parsed paper data dict

        Returns:
            Normalized RawDocument
        """
        # Build content from title, abstract, and authors
        content = f"{raw_data.get('title', '')}\n\n"

        authors = raw_data.get("authors", [])
        if authors:
            content += f"Authors: {', '.join(authors)}\n\n"

        content += raw_data.get("abstract", "")

        # Determine source ID
        source_id = raw_data.get("doi") or raw_data.get("arxiv_id", "")

        return RawDocument(
            source=raw_data.get("source", "academic"),
            source_id=source_id,
            document_type="research_paper",
            title=raw_data.get("title", "Untitled"),
            content=content,
            url=raw_data.get("url"),
            published_date=raw_data.get("published_date"),
            metadata={
                "authors": raw_data.get("authors", []),
                "categories": raw_data.get("categories", []),
                "subjects": raw_data.get("subjects", []),
                "doi": raw_data.get("doi"),
                "arxiv_id": raw_data.get("arxiv_id"),
                "container_title": raw_data.get("container_title"),
            },
        )
