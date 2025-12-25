"""
IMDRS V2.0 Patent Data Ingester

This module provides API integration for patent databases.
Targets: USPTO, Espacenet (EPO), Google Patents.

Features:
- Patent metadata extraction
- Claims and description parsing
- Mathematical concept identification
"""

from datetime import datetime
from typing import AsyncIterator, Any, Dict, List, Optional

import structlog

from data_pipeline.connectors.base import BaseConnector, RawDocument
from server.config import settings

logger = structlog.get_logger(__name__)


class PatentsDataIngester(BaseConnector):
    """
    Patent database ingester for extracting patent data.

    Uses public APIs to fetch patent information focusing on
    mathematical methods, algorithms, and computational innovations.
    """

    # CPC classification codes for mathematical/computational patents
    CPC_CLASSIFICATIONS = [
        "G06F",  # Electric digital data processing
        "G06N",  # Computing arrangements based on specific computational models
        "G06Q",  # Data processing systems for business/finance
        "G06K",  # Recognition of data; Record carriers
        "G06T",  # Image data processing
        "G01N",  # Investigating or analysing materials
    ]

    def __init__(
        self,
        sources: Optional[List[str]] = None,
        **kwargs,
    ):
        """
        Initialize the patent ingester.

        Args:
            sources: Patent databases to use
            **kwargs: Base connector arguments
        """
        super().__init__(**kwargs)
        self.sources = sources or ["uspto"]
        self.uspto_api_key = settings.USPTO_API_KEY

    async def fetch(
        self,
        query: Optional[str] = None,
        classifications: Optional[List[str]] = None,
        max_results: int = 100,
        **kwargs,
    ) -> AsyncIterator[RawDocument]:
        """
        Fetch patents from configured databases.

        Args:
            query: Search query
            classifications: CPC/IPC classifications to filter
            max_results: Maximum results

        Yields:
            RawDocument for each patent
        """
        for source in self.sources:
            try:
                if source == "uspto":
                    async for doc in self._fetch_uspto(
                        query,
                        classifications or self.CPC_CLASSIFICATIONS,
                        max_results,
                    ):
                        yield doc

            except Exception as e:
                logger.error(f"Error fetching from {source}", error=str(e))

    async def _fetch_uspto(
        self,
        query: Optional[str],
        classifications: List[str],
        max_results: int,
    ) -> AsyncIterator[RawDocument]:
        """
        Fetch patents from USPTO API.

        Args:
            query: Search query
            classifications: CPC codes
            max_results: Maximum results

        Yields:
            RawDocument for each patent
        """
        # USPTO PatentsView API endpoint
        base_url = "https://api.patentsview.org/patents/query"

        # Build query criteria
        criteria = []

        if query:
            criteria.append({"_text_any": {"patent_abstract": query}})

        if classifications:
            criteria.append({
                "_or": [
                    {"_begins": {"cpc_subgroup_id": cpc}}
                    for cpc in classifications
                ]
            })

        if not criteria:
            criteria = [{"_gte": {"patent_date": "2020-01-01"}}]

        request_body = {
            "q": {"_and": criteria} if len(criteria) > 1 else criteria[0],
            "f": [
                "patent_number",
                "patent_title",
                "patent_abstract",
                "patent_date",
                "inventor_first_name",
                "inventor_last_name",
                "assignee_organization",
            ],
            "o": {"per_page": min(max_results, 100)},
        }

        logger.info("Fetching from USPTO", max_results=max_results)

        try:
            data = await self._fetch_json(
                base_url,
                method="POST",
                json=request_body,
            )

            patents = data.get("patents", [])

            for patent in patents:
                try:
                    raw_data = self._parse_uspto_patent(patent)
                    if raw_data:
                        yield self.normalize(raw_data)
                except Exception as e:
                    logger.warning("Failed to parse USPTO patent", error=str(e))

        except Exception as e:
            logger.error("USPTO fetch failed", error=str(e))

    def _parse_uspto_patent(self, patent: Dict) -> Optional[Dict]:
        """
        Parse a USPTO patent record.

        Args:
            patent: USPTO patent dict

        Returns:
            Parsed patent data
        """
        try:
            patent_number = patent.get("patent_number", "")
            title = patent.get("patent_title", "")
            abstract = patent.get("patent_abstract", "")

            # Extract date
            date_str = patent.get("patent_date", "")
            patent_date = None
            if date_str:
                try:
                    patent_date = datetime.strptime(date_str, "%Y-%m-%d")
                except ValueError:
                    pass

            # Extract inventors
            inventors = []
            for inv in patent.get("inventors", []):
                name = f"{inv.get('inventor_first_name', '')} {inv.get('inventor_last_name', '')}".strip()
                if name:
                    inventors.append(name)

            # Extract assignee
            assignees = []
            for asg in patent.get("assignees", []):
                org = asg.get("assignee_organization", "")
                if org:
                    assignees.append(org)

            url = f"https://patents.google.com/patent/US{patent_number}"

            return {
                "patent_number": patent_number,
                "title": title,
                "abstract": abstract,
                "inventors": inventors,
                "assignees": assignees,
                "patent_date": patent_date,
                "url": url,
                "source": "uspto",
            }

        except Exception as e:
            logger.warning("Patent parsing failed", error=str(e))
            return None

    def normalize(self, raw_data: Any) -> RawDocument:
        """
        Normalize patent data to RawDocument format.

        Args:
            raw_data: Parsed patent data dict

        Returns:
            Normalized RawDocument
        """
        content = f"{raw_data.get('title', '')}\n\n"

        inventors = raw_data.get("inventors", [])
        if inventors:
            content += f"Inventors: {', '.join(inventors)}\n"

        assignees = raw_data.get("assignees", [])
        if assignees:
            content += f"Assignees: {', '.join(assignees)}\n\n"

        content += raw_data.get("abstract", "")

        return RawDocument(
            source=raw_data.get("source", "patent"),
            source_id=raw_data.get("patent_number", ""),
            document_type="patent",
            title=raw_data.get("title", "Untitled"),
            content=content,
            url=raw_data.get("url"),
            published_date=raw_data.get("patent_date"),
            metadata={
                "patent_number": raw_data.get("patent_number"),
                "inventors": raw_data.get("inventors", []),
                "assignees": raw_data.get("assignees", []),
            },
        )
