"""
IMDRS V2.0 Search Service

This module provides Elasticsearch integration for full-text search
and aggregations. It handles:
- Index management
- Document indexing
- Full-text search with highlighting
- Aggregations for analytics

Usage:
    # Initialize at startup
    await init_elasticsearch()

    # Use in services
    es = await get_elasticsearch()
    results = await es.search(index="skills", query=...)
"""

from typing import Any, Dict, List, Optional, Tuple

from elasticsearch import AsyncElasticsearch
import structlog

from server.config import settings

logger = structlog.get_logger(__name__)

# Global Elasticsearch client
_es_client: Optional[AsyncElasticsearch] = None

# Index configurations
INDEX_SETTINGS = {
    "analysis": {
        "analyzer": {
            "skill_analyzer": {
                "type": "custom",
                "tokenizer": "standard",
                "filter": ["lowercase", "snowball", "synonym_filter"],
            }
        },
        "filter": {
            "synonym_filter": {
                "type": "synonym",
                "synonyms": [
                    "ml, machine learning",
                    "ai, artificial intelligence",
                    "dl, deep learning",
                    "nlp, natural language processing",
                    "cv, computer vision",
                    "stats, statistics",
                    "ode, ordinary differential equation",
                    "pde, partial differential equation",
                ],
            }
        },
    }
}


async def init_elasticsearch() -> None:
    """
    Initialize the Elasticsearch connection.

    Creates a client and verifies connectivity.
    Should be called once at application startup.
    """
    global _es_client

    logger.info(
        "Initializing Elasticsearch connection",
        url=settings.ELASTICSEARCH_URL,
    )

    try:
        # Create Elasticsearch client
        client_kwargs = {
            "hosts": [settings.ELASTICSEARCH_URL],
            "request_timeout": settings.ELASTICSEARCH_TIMEOUT,
        }

        # Add authentication if configured
        if settings.ELASTICSEARCH_USERNAME and settings.ELASTICSEARCH_PASSWORD:
            client_kwargs["basic_auth"] = (
                settings.ELASTICSEARCH_USERNAME,
                settings.ELASTICSEARCH_PASSWORD,
            )

        _es_client = AsyncElasticsearch(**client_kwargs)

        # Test the connection
        info = await _es_client.info()
        logger.info(
            "Elasticsearch connection initialized",
            cluster_name=info.get("cluster_name"),
            version=info.get("version", {}).get("number"),
        )

        # Ensure indices exist
        await ensure_indices()

    except Exception as e:
        logger.warning(
            "Failed to initialize Elasticsearch - search disabled",
            error=str(e),
        )
        _es_client = None


async def close_elasticsearch() -> None:
    """
    Close the Elasticsearch connection.
    """
    global _es_client

    if _es_client is not None:
        await _es_client.close()
        _es_client = None
        logger.info("Elasticsearch connection closed")


async def get_elasticsearch() -> Optional[AsyncElasticsearch]:
    """
    Get the Elasticsearch client.

    Returns:
        Elasticsearch client if available, None otherwise
    """
    return _es_client


async def ensure_indices() -> None:
    """
    Ensure all required indices exist with proper mappings.
    """
    if _es_client is None:
        return

    indices = {
        f"{settings.ELASTICSEARCH_INDEX_PREFIX}_skills": {
            "mappings": {
                "properties": {
                    "name": {"type": "text", "analyzer": "skill_analyzer"},
                    "description": {"type": "text"},
                    "category": {"type": "keyword"},
                    "level": {"type": "keyword"},
                    "keywords": {"type": "text"},
                    "aliases": {"type": "text"},
                    "demand_score": {"type": "float"},
                    "trend_direction": {"type": "keyword"},
                    "created_at": {"type": "date"},
                }
            }
        },
        f"{settings.ELASTICSEARCH_INDEX_PREFIX}_documents": {
            "mappings": {
                "properties": {
                    "title": {"type": "text"},
                    "content": {"type": "text"},
                    "document_type": {"type": "keyword"},
                    "source": {"type": "keyword"},
                    "company_name": {"type": "text"},
                    "location": {"type": "text"},
                    "skill_ids": {"type": "integer"},
                    "industry_ids": {"type": "integer"},
                    "published_date": {"type": "date"},
                    "ingested_at": {"type": "date"},
                }
            }
        },
        f"{settings.ELASTICSEARCH_INDEX_PREFIX}_industries": {
            "mappings": {
                "properties": {
                    "name": {"type": "text"},
                    "description": {"type": "text"},
                    "sector": {"type": "keyword"},
                    "keywords": {"type": "text"},
                    "job_posting_count": {"type": "integer"},
                    "company_count": {"type": "integer"},
                }
            }
        },
        f"{settings.ELASTICSEARCH_INDEX_PREFIX}_companies": {
            "mappings": {
                "properties": {
                    "name": {"type": "text"},
                    "industry_ids": {"type": "integer"},
                    "location": {"type": "text"},
                    "job_count": {"type": "integer"},
                }
            }
        },
    }

    for index_name, config in indices.items():
        try:
            exists = await _es_client.indices.exists(index=index_name)
            if not exists:
                await _es_client.indices.create(
                    index=index_name,
                    settings=INDEX_SETTINGS,
                    mappings=config.get("mappings"),
                )
                logger.info(f"Created index: {index_name}")
        except Exception as e:
            logger.error(f"Failed to create index {index_name}", error=str(e))


# =============================================================================
# Search Service Class
# =============================================================================


class SearchService:
    """
    High-level search service for the IMDRS application.

    Provides convenient methods for searching different entity types
    with filtering, highlighting, and aggregations.
    """

    def __init__(self):
        self.prefix = settings.ELASTICSEARCH_INDEX_PREFIX

    async def global_search(
        self,
        query: str,
        types: List[str],
        limit: int = 20,
    ) -> Dict[str, List[dict]]:
        """
        Search across multiple entity types.

        Args:
            query: Search query
            types: Entity types to search
            limit: Results per type

        Returns:
            Results grouped by entity type
        """
        es = await get_elasticsearch()
        if es is None:
            return {t: [] for t in types}

        results = {}

        for entity_type in types:
            index_name = f"{self.prefix}_{entity_type}"

            try:
                response = await es.search(
                    index=index_name,
                    query={
                        "multi_match": {
                            "query": query,
                            "fields": ["name^3", "title^3", "description", "content", "keywords"],
                            "fuzziness": "AUTO",
                        }
                    },
                    size=limit,
                    highlight={
                        "fields": {
                            "name": {},
                            "title": {},
                            "description": {"fragment_size": 150},
                        }
                    },
                )

                hits = response.get("hits", {}).get("hits", [])
                results[entity_type] = [
                    {
                        "id": hit["_id"],
                        "score": hit["_score"],
                        **hit["_source"],
                        "highlights": hit.get("highlight", {}),
                    }
                    for hit in hits
                ]

            except Exception as e:
                logger.error(f"Search failed for {entity_type}", error=str(e))
                results[entity_type] = []

        return results

    async def search_skills(
        self,
        query: str,
        category: Optional[str] = None,
        page: int = 1,
        page_size: int = 20,
        highlight: bool = True,
    ) -> Tuple[List[dict], int]:
        """
        Search skills with filtering.

        Args:
            query: Search query
            category: Optional category filter
            page: Page number
            page_size: Items per page
            highlight: Include highlights

        Returns:
            Tuple of (results, total_count)
        """
        es = await get_elasticsearch()
        if es is None:
            return [], 0

        # Build query
        must = [
            {
                "multi_match": {
                    "query": query,
                    "fields": ["name^3", "description", "keywords", "aliases"],
                    "fuzziness": "AUTO",
                }
            }
        ]

        if category:
            must.append({"term": {"category": category}})

        try:
            response = await es.search(
                index=f"{self.prefix}_skills",
                query={"bool": {"must": must}},
                from_=(page - 1) * page_size,
                size=page_size,
                highlight={
                    "fields": {
                        "name": {},
                        "description": {"fragment_size": 150},
                    }
                } if highlight else None,
            )

            total = response["hits"]["total"]["value"]
            hits = response["hits"]["hits"]

            results = [
                {
                    "id": hit["_id"],
                    "score": hit["_score"],
                    **hit["_source"],
                    "highlights": hit.get("highlight", {}) if highlight else {},
                }
                for hit in hits
            ]

            return results, total

        except Exception as e:
            logger.error("Skill search failed", error=str(e))
            return [], 0

    async def search_documents(
        self,
        query: str,
        document_type: Optional[str] = None,
        source: Optional[str] = None,
        industry_id: Optional[int] = None,
        skill_id: Optional[int] = None,
        page: int = 1,
        page_size: int = 20,
        highlight: bool = True,
    ) -> Tuple[List[dict], int]:
        """
        Search documents with filtering.

        Args:
            query: Search query
            document_type: Filter by type
            source: Filter by source
            industry_id: Filter by industry
            skill_id: Filter by skill
            page: Page number
            page_size: Items per page
            highlight: Include highlights

        Returns:
            Tuple of (results, total_count)
        """
        es = await get_elasticsearch()
        if es is None:
            return [], 0

        # Build query
        must = [
            {
                "multi_match": {
                    "query": query,
                    "fields": ["title^2", "content", "company_name"],
                    "fuzziness": "AUTO",
                }
            }
        ]

        filters = []
        if document_type:
            filters.append({"term": {"document_type": document_type}})
        if source:
            filters.append({"term": {"source": source}})
        if industry_id:
            filters.append({"term": {"industry_ids": industry_id}})
        if skill_id:
            filters.append({"term": {"skill_ids": skill_id}})

        try:
            response = await es.search(
                index=f"{self.prefix}_documents",
                query={
                    "bool": {
                        "must": must,
                        "filter": filters,
                    }
                },
                from_=(page - 1) * page_size,
                size=page_size,
                highlight={
                    "fields": {
                        "title": {},
                        "content": {"fragment_size": 200, "number_of_fragments": 3},
                    }
                } if highlight else None,
            )

            total = response["hits"]["total"]["value"]
            hits = response["hits"]["hits"]

            results = [
                {
                    "id": hit["_id"],
                    "score": hit["_score"],
                    **hit["_source"],
                    "highlights": hit.get("highlight", {}) if highlight else {},
                }
                for hit in hits
            ]

            return results, total

        except Exception as e:
            logger.error("Document search failed", error=str(e))
            return [], 0

    async def get_suggestions(
        self,
        query: str,
        types: List[str],
        limit: int = 10,
    ) -> List[dict]:
        """
        Get autocomplete suggestions.

        Args:
            query: Partial query
            types: Entity types to include
            limit: Maximum suggestions

        Returns:
            List of suggestions
        """
        es = await get_elasticsearch()
        if es is None:
            return []

        suggestions = []

        for entity_type in types:
            index_name = f"{self.prefix}_{entity_type}"

            try:
                response = await es.search(
                    index=index_name,
                    query={
                        "bool": {
                            "should": [
                                {
                                    "prefix": {
                                        "name": {
                                            "value": query.lower(),
                                            "boost": 2,
                                        }
                                    }
                                },
                                {
                                    "match": {
                                        "name": {
                                            "query": query,
                                            "fuzziness": "AUTO",
                                        }
                                    }
                                },
                            ]
                        }
                    },
                    size=limit // len(types),
                    source=["name", "category"] if entity_type == "skills" else ["name"],
                )

                for hit in response["hits"]["hits"]:
                    suggestions.append({
                        "text": hit["_source"].get("name") or hit["_source"].get("title"),
                        "type": entity_type,
                        "id": hit["_id"],
                        "score": hit["_score"],
                    })

            except Exception as e:
                logger.error(f"Suggestions failed for {entity_type}", error=str(e))

        # Sort by score and limit
        suggestions.sort(key=lambda x: x["score"], reverse=True)
        return suggestions[:limit]

    async def advanced_search(
        self,
        query: str,
        page: int = 1,
        page_size: int = 20,
    ) -> dict:
        """
        Advanced search with query parsing.

        Supports operators like AND, OR, NOT, quotes, and field-specific queries.

        Args:
            query: Advanced query string
            page: Page number
            page_size: Items per page

        Returns:
            Search results with query interpretation
        """
        es = await get_elasticsearch()
        if es is None:
            return {"results": [], "total": 0, "query_interpretation": query}

        try:
            # Use query_string parser for advanced syntax
            response = await es.search(
                index=f"{self.prefix}_*",
                query={
                    "query_string": {
                        "query": query,
                        "default_field": "content",
                        "analyze_wildcard": True,
                    }
                },
                from_=(page - 1) * page_size,
                size=page_size,
            )

            total = response["hits"]["total"]["value"]
            hits = response["hits"]["hits"]

            results = [
                {
                    "id": hit["_id"],
                    "index": hit["_index"],
                    "score": hit["_score"],
                    **hit["_source"],
                }
                for hit in hits
            ]

            return {
                "results": results,
                "total": total,
                "query_interpretation": query,
            }

        except Exception as e:
            logger.error("Advanced search failed", error=str(e))
            return {
                "results": [],
                "total": 0,
                "error": str(e),
            }


# =============================================================================
# Indexing Functions
# =============================================================================


async def index_skill(skill_id: int, skill_data: dict) -> bool:
    """
    Index a skill document.

    Args:
        skill_id: Skill ID
        skill_data: Skill data to index

    Returns:
        True if successful
    """
    es = await get_elasticsearch()
    if es is None:
        return False

    try:
        await es.index(
            index=f"{settings.ELASTICSEARCH_INDEX_PREFIX}_skills",
            id=str(skill_id),
            document=skill_data,
        )
        return True
    except Exception as e:
        logger.error("Failed to index skill", skill_id=skill_id, error=str(e))
        return False


async def index_document(doc_id: int, doc_data: dict) -> bool:
    """
    Index a document.

    Args:
        doc_id: Document ID
        doc_data: Document data to index

    Returns:
        True if successful
    """
    es = await get_elasticsearch()
    if es is None:
        return False

    try:
        await es.index(
            index=f"{settings.ELASTICSEARCH_INDEX_PREFIX}_documents",
            id=str(doc_id),
            document=doc_data,
        )
        return True
    except Exception as e:
        logger.error("Failed to index document", doc_id=doc_id, error=str(e))
        return False


async def delete_from_index(index_type: str, doc_id: int) -> bool:
    """
    Delete a document from an index.

    Args:
        index_type: Type of index (skills, documents, etc.)
        doc_id: Document ID

    Returns:
        True if successful
    """
    es = await get_elasticsearch()
    if es is None:
        return False

    try:
        await es.delete(
            index=f"{settings.ELASTICSEARCH_INDEX_PREFIX}_{index_type}",
            id=str(doc_id),
        )
        return True
    except Exception as e:
        logger.error("Failed to delete from index", index_type=index_type, doc_id=doc_id, error=str(e))
        return False
