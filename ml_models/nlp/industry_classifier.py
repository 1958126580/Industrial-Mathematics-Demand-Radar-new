"""
IMDRS V2.0 行业分类器

本模块提供多标签文本分类功能，用于行业领域分配。
基于内容分析将文档分类到相关的行业类别。

功能特性：
- 多标签分类
- 置信度评分
- 基于关键词和 ML 的方法
"""

from typing import List, Dict, Tuple, Optional
from dataclasses import dataclass

import structlog

logger = structlog.get_logger(__name__)


@dataclass
class IndustryClassification:
    """
    表示行业分类结果。

    属性：
        industry_id: 行业标识符
        industry_name: 行业名称
        confidence: 分类置信度 (0-1)
        evidence: 导致分类的关键词或短语
    """

    industry_id: int
    industry_name: str
    confidence: float
    evidence: List[str]


class IndustryClassifier:
    """
    多标签行业分类器。

    基于内容分析，使用关键词匹配和 ML 模型
    将文档分类到行业领域。
    """

    # 基于规则分类的行业关键词
    INDUSTRY_KEYWORDS = {
        "fintech": {
            "name": "Financial Technology",
            "keywords": [
                "fintech", "financial technology", "payment", "banking",
                "cryptocurrency", "blockchain", "trading", "investment",
                "wealth management", "robo-advisor", "digital banking",
                "insurtech", "regtech", "credit scoring", "fraud detection",
            ],
        },
        "healthcare": {
            "name": "Healthcare",
            "keywords": [
                "healthcare", "medical", "clinical", "patient", "diagnosis",
                "drug discovery", "pharmaceutical", "hospital", "health",
                "biomedical", "genomics", "precision medicine", "telemedicine",
            ],
        },
        "biotech": {
            "name": "Biotechnology",
            "keywords": [
                "biotech", "biotechnology", "bioinformatics", "genomics",
                "protein", "molecular", "cell", "DNA", "RNA", "CRISPR",
                "drug development", "clinical trials", "life sciences",
            ],
        },
        "manufacturing": {
            "name": "Advanced Manufacturing",
            "keywords": [
                "manufacturing", "production", "factory", "industrial",
                "supply chain", "quality control", "automation", "robotics",
                "predictive maintenance", "industry 4.0", "smart factory",
            ],
        },
        "aerospace": {
            "name": "Aerospace & Defense",
            "keywords": [
                "aerospace", "aviation", "aircraft", "space", "satellite",
                "defense", "military", "drone", "UAV", "flight", "navigation",
            ],
        },
        "automotive": {
            "name": "Automotive",
            "keywords": [
                "automotive", "vehicle", "car", "autonomous driving",
                "self-driving", "EV", "electric vehicle", "ADAS",
                "connected car", "telematics", "mobility",
            ],
        },
        "energy": {
            "name": "Energy & Utilities",
            "keywords": [
                "energy", "power", "grid", "renewable", "solar", "wind",
                "oil", "gas", "utilities", "smart grid", "energy storage",
                "carbon", "sustainability", "clean energy",
            ],
        },
        "retail": {
            "name": "Retail & E-commerce",
            "keywords": [
                "retail", "e-commerce", "shopping", "consumer", "inventory",
                "recommendation", "personalization", "demand forecasting",
                "pricing", "customer", "marketplace",
            ],
        },
        "logistics": {
            "name": "Logistics & Supply Chain",
            "keywords": [
                "logistics", "supply chain", "shipping", "warehouse",
                "delivery", "route optimization", "fleet", "transportation",
                "inventory management", "fulfillment",
            ],
        },
        "ai_ml": {
            "name": "AI & Machine Learning",
            "keywords": [
                "artificial intelligence", "machine learning", "deep learning",
                "AI", "ML", "neural network", "NLP", "computer vision",
                "reinforcement learning", "AI platform", "MLOps",
            ],
        },
        "cybersecurity": {
            "name": "Cybersecurity",
            "keywords": [
                "cybersecurity", "security", "threat detection", "malware",
                "encryption", "authentication", "intrusion", "vulnerability",
                "privacy", "data protection", "SIEM",
            ],
        },
        "consulting": {
            "name": "Consulting & Professional Services",
            "keywords": [
                "consulting", "advisory", "strategy", "management consulting",
                "analytics consulting", "data strategy", "transformation",
            ],
        },
    }

    def __init__(
        self,
        use_ml: bool = False,
        confidence_threshold: float = 0.3,
    ):
        """
        初始化行业分类器。

        参数：
            use_ml: 是否使用基于 ML 的分类
            confidence_threshold: 分类的最小置信度阈值
        """
        self.use_ml = use_ml
        self.confidence_threshold = confidence_threshold
        self._ml_model = None

    def classify(
        self,
        text: str,
        top_k: int = 3,
    ) -> List[IndustryClassification]:
        """
        将文本分类到行业领域。

        参数：
            text: 待分类的输入文本
            top_k: 返回的最大行业数量

        返回：
            按置信度排序的行业分类列表
        """
        if not text or not text.strip():
            return []

        text_lower = text.lower()
        classifications = []

        # 基于关键词的分类
        for industry_id, config in self.INDUSTRY_KEYWORDS.items():
            matches = []
            for keyword in config["keywords"]:
                if keyword in text_lower:
                    matches.append(keyword)

            if matches:
                # 根据匹配数量和特异性计算置信度
                confidence = min(1.0, len(matches) * 0.15 + 0.2)

                classifications.append(IndustryClassification(
                    industry_id=hash(industry_id) % 1000,  # 占位符 ID
                    industry_name=config["name"],
                    confidence=confidence,
                    evidence=matches[:5],
                ))

        # 基于 ML 的分类（如果启用且模型已加载）
        if self.use_ml and self._ml_model is not None:
            ml_classifications = self._classify_with_ml(text)
            # 与关键词结果合并
            classifications = self._merge_classifications(classifications, ml_classifications)

        # 按阈值过滤并按置信度排序
        classifications = [c for c in classifications if c.confidence >= self.confidence_threshold]
        classifications.sort(key=lambda c: c.confidence, reverse=True)

        return classifications[:top_k]

    def _classify_with_ml(self, text: str) -> List[IndustryClassification]:
        """
        使用 ML 模型进行分类。

        参数：
            text: 输入文本

        返回：
            基于 ML 的分类结果
        """
        # 基于 ML 分类的占位符
        # 在生产环境中，这将使用训练好的分类器
        return []

    def _merge_classifications(
        self,
        keyword_results: List[IndustryClassification],
        ml_results: List[IndustryClassification],
    ) -> List[IndustryClassification]:
        """
        合并关键词和 ML 分类结果。

        参数：
            keyword_results: 基于关键词的分类结果
            ml_results: 基于 ML 的分类结果

        返回：
            合并后的分类结果
        """
        # 构建用于合并的字典
        merged = {c.industry_name: c for c in keyword_results}

        for ml_class in ml_results:
            if ml_class.industry_name in merged:
                # 对置信度取平均
                existing = merged[ml_class.industry_name]
                existing.confidence = (existing.confidence + ml_class.confidence) / 2
                existing.evidence.extend(ml_class.evidence)
            else:
                merged[ml_class.industry_name] = ml_class

        return list(merged.values())

    async def load_model(self) -> None:
        """加载 ML 分类模型。"""
        if self.use_ml:
            try:
                # 加载基于 transformer 的分类器
                from transformers import pipeline

                self._ml_model = pipeline(
                    "zero-shot-classification",
                    model="facebook/bart-large-mnli",
                )
                logger.info("Industry classification model loaded")
            except Exception as e:
                logger.warning("Failed to load ML classifier", error=str(e))
                self.use_ml = False

    def classify_batch(
        self,
        texts: List[str],
        top_k: int = 3,
    ) -> List[List[IndustryClassification]]:
        """
        对多个文本进行分类。

        参数：
            texts: 待分类的文本列表
            top_k: 每个文本的最大行业数量

        返回：
            分类结果列表
        """
        return [self.classify(text, top_k) for text in texts]
