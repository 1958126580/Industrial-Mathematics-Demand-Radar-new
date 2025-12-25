"""
IMDRS V2.0 专利数据摄取器

该模块提供专利数据库的 API 集成。
目标源：USPTO、Espacenet (EPO)、Google Patents。

功能：
- 专利元数据提取
- 权利要求和说明书解析
- 数学概念识别
"""

from datetime import datetime
from typing import AsyncIterator, Any, Dict, List, Optional

import structlog

from data_pipeline.connectors.base import BaseConnector, RawDocument
from server.config import settings

logger = structlog.get_logger(__name__)


class PatentsDataIngester(BaseConnector):
    """
    用于提取专利数据的专利数据库摄取器。

    使用公共 API 获取专利信息，重点关注
    数学方法、算法和计算创新。
    """

    # 数学/计算专利的 CPC 分类代码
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
        初始化专利摄取器。

        Args:
            sources: 要使用的专利数据库
            **kwargs: 基础连接器参数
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
        从配置的数据库获取专利。

        Args:
            query: 搜索查询
            classifications: 要过滤的 CPC/IPC 分类
            max_results: 最大结果数

        Yields:
            每个专利的 RawDocument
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
        从 USPTO API 获取专利。

        Args:
            query: 搜索查询
            classifications: CPC 代码
            max_results: 最大结果数

        Yields:
            每个专利的 RawDocument
        """
        # USPTO PatentsView API 端点
        base_url = "https://api.patentsview.org/patents/query"

        # 构建查询条件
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
        解析 USPTO 专利记录。

        Args:
            patent: USPTO 专利字典

        Returns:
            解析的专利数据
        """
        try:
            patent_number = patent.get("patent_number", "")
            title = patent.get("patent_title", "")
            abstract = patent.get("patent_abstract", "")

            # 提取日期
            date_str = patent.get("patent_date", "")
            patent_date = None
            if date_str:
                try:
                    patent_date = datetime.strptime(date_str, "%Y-%m-%d")
                except ValueError:
                    pass

            # 提取发明人
            inventors = []
            for inv in patent.get("inventors", []):
                name = f"{inv.get('inventor_first_name', '')} {inv.get('inventor_last_name', '')}".strip()
                if name:
                    inventors.append(name)

            # 提取受让人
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
        将专利数据标准化为 RawDocument 格式。

        Args:
            raw_data: 解析的专利数据字典

        Returns:
            标准化的 RawDocument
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
