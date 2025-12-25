"""
IMDRS V2.0 Job Market Scraper

This module provides web scraping/API integration for job market data.
Targets: LinkedIn, Indeed, Glassdoor, specialist job sites.

Features:
- Respectful rate limiting
- robots.txt compliance
- Structured data extraction
- Deduplication support
"""

from datetime import datetime
from typing import AsyncIterator, Any, Dict, List, Optional
from urllib.parse import urljoin, urlparse

from bs4 import BeautifulSoup
import structlog

from data_pipeline.connectors.base import BaseConnector, RawDocument
from server.config import settings

logger = structlog.get_logger(__name__)


class JobMarketScraper(BaseConnector):
    """
    Job market scraper for extracting job postings.

    Supports multiple job sites with configurable extraction rules.
    Each site has specific parsing logic for structured data extraction.

    Attributes:
        site_configs: Configuration for each supported job site
    """

    # Site-specific configurations
    SITE_CONFIGS = {
        "indeed": {
            "base_url": "https://www.indeed.com",
            "search_path": "/jobs",
            "job_selector": ".job_seen_beacon",
            "title_selector": ".jobTitle",
            "company_selector": ".companyName",
            "location_selector": ".companyLocation",
            "description_selector": ".job-snippet",
        },
        "linkedin": {
            "base_url": "https://www.linkedin.com",
            "search_path": "/jobs/search",
            "job_selector": ".job-search-card",
            "title_selector": ".base-search-card__title",
            "company_selector": ".base-search-card__subtitle",
            "location_selector": ".job-search-card__location",
        },
        "glassdoor": {
            "base_url": "https://www.glassdoor.com",
            "search_path": "/Job/jobs.htm",
            "job_selector": ".react-job-listing",
        },
    }

    # Mathematical skill keywords for filtering
    MATH_KEYWORDS = [
        "mathematics", "mathematical", "statistics", "statistical",
        "machine learning", "deep learning", "data science",
        "optimization", "algorithm", "modeling", "quantitative",
        "numerical", "analytics", "probability", "stochastic",
        "linear algebra", "calculus", "differential equations",
        "applied math", "computational", "forecasting",
    ]

    def __init__(
        self,
        sites: Optional[List[str]] = None,
        **kwargs,
    ):
        """
        Initialize the job scraper.

        Args:
            sites: List of sites to scrape (default: all supported)
            **kwargs: Base connector arguments
        """
        super().__init__(**kwargs)
        self.sites = sites or list(self.SITE_CONFIGS.keys())

    async def fetch(
        self,
        query: Optional[str] = None,
        location: Optional[str] = None,
        pages: int = 5,
        **kwargs,
    ) -> AsyncIterator[RawDocument]:
        """
        Fetch job postings from configured sites.

        Args:
            query: Job search query (default: mathematical roles)
            location: Location filter
            pages: Number of pages to fetch per site

        Yields:
            RawDocument for each job posting
        """
        search_query = query or "data scientist mathematician"

        for site in self.sites:
            if site not in self.SITE_CONFIGS:
                logger.warning(f"Unknown site: {site}")
                continue

            try:
                async for doc in self._fetch_from_site(
                    site, search_query, location, pages
                ):
                    yield doc

            except Exception as e:
                logger.error(f"Error fetching from {site}", error=str(e))

    async def _fetch_from_site(
        self,
        site: str,
        query: str,
        location: Optional[str],
        pages: int,
    ) -> AsyncIterator[RawDocument]:
        """
        Fetch from a specific job site.

        Args:
            site: Site identifier
            query: Search query
            location: Location filter
            pages: Pages to fetch

        Yields:
            RawDocument for each job
        """
        config = self.SITE_CONFIGS[site]
        base_url = config["base_url"]

        logger.info(f"Fetching jobs from {site}", query=query, pages=pages)

        for page in range(pages):
            try:
                # Build search URL (simplified - production would use proper API)
                search_url = f"{base_url}{config['search_path']}"
                params = {"q": query, "start": page * 10}
                if location:
                    params["l"] = location

                # Fetch the page
                html = await self._fetch_text(search_url, params=params)

                # Parse job listings
                soup = BeautifulSoup(html, "lxml")
                job_cards = soup.select(config["job_selector"])

                for card in job_cards:
                    try:
                        raw_data = self._extract_job_data(card, config, base_url)
                        if raw_data and self._is_relevant(raw_data):
                            yield self.normalize(raw_data)
                    except Exception as e:
                        logger.warning("Failed to extract job", error=str(e))

            except Exception as e:
                logger.error(f"Failed to fetch page {page} from {site}", error=str(e))

    def _extract_job_data(
        self,
        card: Any,
        config: Dict,
        base_url: str,
    ) -> Optional[Dict]:
        """
        Extract structured data from a job card.

        Args:
            card: BeautifulSoup element
            config: Site configuration
            base_url: Base URL for resolving links

        Returns:
            Extracted job data or None
        """
        try:
            # Extract title
            title_elem = card.select_one(config.get("title_selector", ".title"))
            title = title_elem.get_text(strip=True) if title_elem else ""

            # Extract company
            company_elem = card.select_one(config.get("company_selector", ".company"))
            company = company_elem.get_text(strip=True) if company_elem else ""

            # Extract location
            location_elem = card.select_one(config.get("location_selector", ".location"))
            location = location_elem.get_text(strip=True) if location_elem else ""

            # Extract description snippet
            desc_elem = card.select_one(config.get("description_selector", ".description"))
            description = desc_elem.get_text(strip=True) if desc_elem else ""

            # Extract job URL
            link_elem = card.select_one("a[href]")
            job_url = ""
            if link_elem:
                href = link_elem.get("href", "")
                job_url = urljoin(base_url, href)

            # Extract job ID from URL or generate
            job_id = self._extract_job_id(job_url)

            return {
                "job_id": job_id,
                "title": title,
                "company": company,
                "location": location,
                "description": description,
                "url": job_url,
                "source": urlparse(base_url).netloc,
            }

        except Exception as e:
            logger.warning("Job extraction failed", error=str(e))
            return None

    def _extract_job_id(self, url: str) -> str:
        """Extract job ID from URL."""
        import hashlib

        # Use URL hash as fallback ID
        return hashlib.md5(url.encode()).hexdigest()[:16]

    def _is_relevant(self, job_data: Dict) -> bool:
        """
        Check if job is relevant (contains math-related keywords).

        Args:
            job_data: Extracted job data

        Returns:
            True if relevant
        """
        text = f"{job_data.get('title', '')} {job_data.get('description', '')}".lower()

        return any(keyword in text for keyword in self.MATH_KEYWORDS)

    def normalize(self, raw_data: Any) -> RawDocument:
        """
        Normalize job data to RawDocument format.

        Args:
            raw_data: Extracted job data dict

        Returns:
            Normalized RawDocument
        """
        # Combine title and description for content
        content = f"{raw_data.get('title', '')}\n\n"
        content += f"Company: {raw_data.get('company', 'Unknown')}\n"
        content += f"Location: {raw_data.get('location', 'Unknown')}\n\n"
        content += raw_data.get("description", "")

        return RawDocument(
            source=raw_data.get("source", "unknown"),
            source_id=raw_data.get("job_id", ""),
            document_type="job_posting",
            title=raw_data.get("title", "Untitled"),
            content=content,
            url=raw_data.get("url"),
            published_date=datetime.utcnow(),  # Would extract actual date
            metadata={
                "company": raw_data.get("company"),
                "location": raw_data.get("location"),
                "salary": raw_data.get("salary"),
            },
        )


# Factory function for easy instantiation
def create_job_scraper(**kwargs) -> JobMarketScraper:
    """Create a configured job scraper instance."""
    return JobMarketScraper(**kwargs)
