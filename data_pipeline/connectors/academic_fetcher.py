"""
IMDRS V2.0 学术库数据获取器

该模块提供学术库的 API 集成。
目标源：arXiv、CrossRef、Semantic Scholar、机构库。

功能：
- 基于 API 的获取（无爬取）
- 元数据提取（作者、摘要、关键词）
- 数学/应用数学主题过滤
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
    用于获取研究论文的学术库数据获取器。

    使用 API 从学术来源获取论文元数据，包括标题、摘要、
    作者和关键词。
    """

    # arXiv 数学及相关领域的分类代码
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
        初始化学术数据获取器。

        Args:
            sources: 要使用的源列表（默认：["arxiv", "crossref"]）
            **kwargs: 基础连接器参数
        """
        # 学术 API 更加宽容，但仍要保持友好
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
        从学术库获取论文。

        Args:
            query: 搜索查询
            categories: 要获取的 arXiv 分类
            max_results: 每个源的最大结果数

        Yields:
            每篇论文的 RawDocument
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
        从 arXiv API 获取论文。

        Args:
            query: 搜索查询
            categories: arXiv 分类
            max_results: 最大结果数

        Yields:
            每篇论文的 RawDocument
        """
        base_url = "http://export.arxiv.org/api/query"

        # 构建分类查询
        cat_query = " OR ".join(f"cat:{cat}" for cat in categories)

        # 如果提供了搜索词，则添加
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

            # 解析 XML 响应
            root = ET.fromstring(xml_content)

            # arXiv 使用 Atom 命名空间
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
        解析 arXiv 条目元素。

        Args:
            entry: XML 元素
            ns: 命名空间字典

        Returns:
            解析的论文数据
        """
        try:
            # 提取 ID
            id_elem = entry.find("atom:id", ns)
            arxiv_id = id_elem.text if id_elem is not None else ""
            # 仅提取 ID 部分
            arxiv_id = arxiv_id.split("/abs/")[-1] if arxiv_id else ""

            # 提取标题
            title_elem = entry.find("atom:title", ns)
            title = title_elem.text.strip() if title_elem is not None else ""

            # 提取摘要
            summary_elem = entry.find("atom:summary", ns)
            abstract = summary_elem.text.strip() if summary_elem is not None else ""

            # 提取作者
            authors = []
            for author_elem in entry.findall("atom:author", ns):
                name_elem = author_elem.find("atom:name", ns)
                if name_elem is not None:
                    authors.append(name_elem.text)

            # 提取分类
            categories = []
            for cat_elem in entry.findall("arxiv:primary_category", ns):
                categories.append(cat_elem.get("term", ""))
            for cat_elem in entry.findall("atom:category", ns):
                term = cat_elem.get("term", "")
                if term and term not in categories:
                    categories.append(term)

            # 提取发布日期
            published_elem = entry.find("atom:published", ns)
            published_date = None
            if published_elem is not None:
                try:
                    published_date = datetime.fromisoformat(
                        published_elem.text.replace("Z", "+00:00")
                    )
                except ValueError:
                    pass

            # 提取 URL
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
        从 CrossRef API 获取论文。

        Args:
            query: 搜索查询
            max_results: 最大结果数

        Yields:
            每篇论文的 RawDocument
        """
        base_url = "https://api.crossref.org/works"

        # 为数学主题构建查询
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
        解析 CrossRef 工作项。

        Args:
            item: CrossRef 工作字典

        Returns:
            解析的论文数据
        """
        try:
            # 提取 DOI
            doi = item.get("DOI", "")

            # 提取标题
            titles = item.get("title", [])
            title = titles[0] if titles else ""

            # 提取摘要
            abstract = item.get("abstract", "")

            # 提取作者
            authors = []
            for author in item.get("author", []):
                name = f"{author.get('given', '')} {author.get('family', '')}".strip()
                if name:
                    authors.append(name)

            # 提取发布日期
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

            # 提取 URL
            url = f"https://doi.org/{doi}" if doi else ""

            # 提取主题/关键词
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
        将论文数据标准化为 RawDocument 格式。

        Args:
            raw_data: 解析的论文数据字典

        Returns:
            标准化的 RawDocument
        """
        # 从标题、摘要和作者构建内容
        content = f"{raw_data.get('title', '')}\n\n"

        authors = raw_data.get("authors", [])
        if authors:
            content += f"Authors: {', '.join(authors)}\n\n"

        content += raw_data.get("abstract", "")

        # 确定源 ID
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
