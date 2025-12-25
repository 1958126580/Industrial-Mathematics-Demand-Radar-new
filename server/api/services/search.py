"""
IMDRS V2.0 Search Service

本模块提供 Elasticsearch 集成以支持全文搜索和聚合。主要功能包括：
- 索引管理
- 文档索引
- 带高亮的全文搜索
- 用于分析的聚合

使用方法：
    # 启动时初始化
    await init_elasticsearch()

    # 在服务中使用
    es = await get_elasticsearch()
    results = await es.search(index="skills", query=...)
"""

from typing import Any, Dict, List, Optional, Tuple

from elasticsearch import AsyncElasticsearch
import structlog

from server.config import settings

logger = structlog.get_logger(__name__)

# 全局 Elasticsearch 客户端
_es_client: Optional[AsyncElasticsearch] = None

# 索引配置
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
    初始化 Elasticsearch 连接。

    创建客户端并验证连接性。
    应该在应用启动时调用一次。
    """
    global _es_client

    logger.info(
        "Initializing Elasticsearch connection",
        url=settings.ELASTICSEARCH_URL,
    )

    try:
        # 创建 Elasticsearch 客户端
        client_kwargs = {
            "hosts": [settings.ELASTICSEARCH_URL],
            "request_timeout": settings.ELASTICSEARCH_TIMEOUT,
        }

        # 如果配置了认证信息则添加
        if settings.ELASTICSEARCH_USERNAME and settings.ELASTICSEARCH_PASSWORD:
            client_kwargs["basic_auth"] = (
                settings.ELASTICSEARCH_USERNAME,
                settings.ELASTICSEARCH_PASSWORD,
            )

        _es_client = AsyncElasticsearch(**client_kwargs)

        # 测试连接
        info = await _es_client.info()
        logger.info(
            "Elasticsearch connection initialized",
            cluster_name=info.get("cluster_name"),
            version=info.get("version", {}).get("number"),
        )

        # 确保索引存在
        await ensure_indices()

    except Exception as e:
        logger.warning(
            "Failed to initialize Elasticsearch - search disabled",
            error=str(e),
        )
        _es_client = None


async def close_elasticsearch() -> None:
    """
    关闭 Elasticsearch 连接。
    """
    global _es_client

    if _es_client is not None:
        await _es_client.close()
        _es_client = None
        logger.info("Elasticsearch connection closed")


async def get_elasticsearch() -> Optional[AsyncElasticsearch]:
    """
    获取 Elasticsearch 客户端。

    返回：
        如果可用则返回 Elasticsearch 客户端，否则返回 None
    """
    return _es_client


async def ensure_indices() -> None:
    """
    确保所有必需的索引都存在且具有正确的映射。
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
# 搜索服务类
# =============================================================================


class SearchService:
    """
    IMDRS 应用的高级搜索服务。

    为搜索不同实体类型提供便捷方法，
    支持过滤、高亮和聚合。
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
        跨多个实体类型搜索。

        参数：
            query: 搜索查询
            types: 要搜索的实体类型
            limit: 每种类型的结果数

        返回：
            按实体类型分组的结果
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
        搜索技能，支持过滤。

        参数：
            query: 搜索查询
            category: 可选的分类过滤
            page: 页码
            page_size: 每页项数
            highlight: 是否包含高亮

        返回：
            元组 (结果列表, 总数)
        """
        es = await get_elasticsearch()
        if es is None:
            return [], 0

        # 构建查询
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
        搜索文档，支持过滤。

        参数：
            query: 搜索查询
            document_type: 按类型过滤
            source: 按来源过滤
            industry_id: 按行业过滤
            skill_id: 按技能过滤
            page: 页码
            page_size: 每页项数
            highlight: 是否包含高亮

        返回：
            元组 (结果列表, 总数)
        """
        es = await get_elasticsearch()
        if es is None:
            return [], 0

        # 构建查询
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
        获取自动完成建议。

        参数：
            query: 部分查询
            types: 要包含的实体类型
            limit: 最大建议数

        返回：
            建议列表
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

        # 按分数排序并限制数量
        suggestions.sort(key=lambda x: x["score"], reverse=True)
        return suggestions[:limit]

    async def advanced_search(
        self,
        query: str,
        page: int = 1,
        page_size: int = 20,
    ) -> dict:
        """
        高级搜索，支持查询解析。

        支持 AND、OR、NOT、引号和字段特定查询等操作符。

        参数：
            query: 高级查询字符串
            page: 页码
            page_size: 每页项数

        返回：
            包含查询解释的搜索结果
        """
        es = await get_elasticsearch()
        if es is None:
            return {"results": [], "total": 0, "query_interpretation": query}

        try:
            # 使用 query_string 解析器支持高级语法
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
# 索引函数
# =============================================================================


async def index_skill(skill_id: int, skill_data: dict) -> bool:
    """
    索引技能文档。

    参数：
        skill_id: 技能 ID
        skill_data: 要索引的技能数据

    返回：
        成功返回 True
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
    索引文档。

    参数：
        doc_id: 文档 ID
        doc_data: 要索引的文档数据

    返回：
        成功返回 True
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
    从索引中删除文档。

    参数：
        index_type: 索引类型（skills、documents 等）
        doc_id: 文档 ID

    返回：
        成功返回 True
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
