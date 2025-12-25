"""
IMDRS V2.0 Machine Learning Models Package

This package contains all ML/AI models for the system:
- NLP: Skill extraction, industry classification
- Forecasting: Skill demand forecasting
- Knowledge Graph: Relationship extraction, trend analysis
"""

from ml_models.nlp import SkillEntityExtractor, IndustryClassifier
from ml_models.forecasting import SkillForecaster

__all__ = [
    "SkillEntityExtractor",
    "IndustryClassifier",
    "SkillForecaster",
]

__version__ = "2.0.0"
