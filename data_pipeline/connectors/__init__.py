"""
IMDRS V2.0 数据连接器包

该包包含各种数据源的适配器：
- job_scraper: 职位市场爬虫（LinkedIn、Indeed）
- academic_fetcher: 学术库 API（arXiv、CrossRef）
- patent_ingester: 专利数据库 API（USPTO、Espacenet）
- news_fetcher: 新闻和行业报告聚合器
"""

from data_pipeline.connectors.base import BaseConnector
from data_pipeline.connectors.job_scraper import JobMarketScraper
from data_pipeline.connectors.academic_fetcher import AcademicRepositoryFetcher
from data_pipeline.connectors.patent_ingester import PatentsDataIngester
from data_pipeline.connectors.news_fetcher import NewsIndustryTrendFetcher

__all__ = [
    "BaseConnector",
    "JobMarketScraper",
    "AcademicRepositoryFetcher",
    "PatentsDataIngester",
    "NewsIndustryTrendFetcher",
]
