"""
IMDRS V2.0 Industry Classifier

This module provides multi-label text classification for
industry sector assignment. Classifies documents into
relevant industry categories based on content analysis.

Features:
- Multi-label classification
- Confidence scoring
- Keyword-based and ML-based approaches
"""

from typing import List, Dict, Tuple, Optional
from dataclasses import dataclass

import structlog

logger = structlog.get_logger(__name__)


@dataclass
class IndustryClassification:
    """
    Represents an industry classification result.

    Attributes:
        industry_id: Industry identifier
        industry_name: Industry name
        confidence: Classification confidence (0-1)
        evidence: Keywords or phrases that led to classification
    """

    industry_id: int
    industry_name: str
    confidence: float
    evidence: List[str]


class IndustryClassifier:
    """
    Multi-label industry classifier.

    Classifies documents into industry sectors based on
    content analysis using keyword matching and ML models.
    """

    # Industry keywords for rule-based classification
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
        Initialize the industry classifier.

        Args:
            use_ml: Whether to use ML-based classification
            confidence_threshold: Minimum confidence for classification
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
        Classify text into industry sectors.

        Args:
            text: Input text to classify
            top_k: Maximum number of industries to return

        Returns:
            List of industry classifications sorted by confidence
        """
        if not text or not text.strip():
            return []

        text_lower = text.lower()
        classifications = []

        # Keyword-based classification
        for industry_id, config in self.INDUSTRY_KEYWORDS.items():
            matches = []
            for keyword in config["keywords"]:
                if keyword in text_lower:
                    matches.append(keyword)

            if matches:
                # Calculate confidence based on match count and specificity
                confidence = min(1.0, len(matches) * 0.15 + 0.2)

                classifications.append(IndustryClassification(
                    industry_id=hash(industry_id) % 1000,  # Placeholder ID
                    industry_name=config["name"],
                    confidence=confidence,
                    evidence=matches[:5],
                ))

        # ML-based classification (if enabled and model loaded)
        if self.use_ml and self._ml_model is not None:
            ml_classifications = self._classify_with_ml(text)
            # Merge with keyword results
            classifications = self._merge_classifications(classifications, ml_classifications)

        # Filter by threshold and sort by confidence
        classifications = [c for c in classifications if c.confidence >= self.confidence_threshold]
        classifications.sort(key=lambda c: c.confidence, reverse=True)

        return classifications[:top_k]

    def _classify_with_ml(self, text: str) -> List[IndustryClassification]:
        """
        Classify using ML model.

        Args:
            text: Input text

        Returns:
            ML-based classifications
        """
        # Placeholder for ML-based classification
        # In production, this would use a trained classifier
        return []

    def _merge_classifications(
        self,
        keyword_results: List[IndustryClassification],
        ml_results: List[IndustryClassification],
    ) -> List[IndustryClassification]:
        """
        Merge keyword and ML classification results.

        Args:
            keyword_results: Keyword-based classifications
            ml_results: ML-based classifications

        Returns:
            Merged classifications
        """
        # Build a dict for merging
        merged = {c.industry_name: c for c in keyword_results}

        for ml_class in ml_results:
            if ml_class.industry_name in merged:
                # Average the confidences
                existing = merged[ml_class.industry_name]
                existing.confidence = (existing.confidence + ml_class.confidence) / 2
                existing.evidence.extend(ml_class.evidence)
            else:
                merged[ml_class.industry_name] = ml_class

        return list(merged.values())

    async def load_model(self) -> None:
        """Load ML classification model."""
        if self.use_ml:
            try:
                # Load transformer-based classifier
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
        Classify multiple texts.

        Args:
            texts: List of texts to classify
            top_k: Maximum industries per text

        Returns:
            List of classification results
        """
        return [self.classify(text, top_k) for text in texts]
