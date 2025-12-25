"""
IMDRS V2.0 Data Connectors Package

This package contains adapters for various data sources:
- job_scraper: Job market scrapers (LinkedIn, Indeed)
- academic_fetcher: Academic repository APIs (arXiv, CrossRef)
- patent_ingester: Patent database APIs (USPTO, Espacenet)
- news_fetcher: News and industry report aggregators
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
