"""
IMDRS V2.0 NLP Models Package

This package contains NLP models for:
- Skill entity extraction
- Industry classification
- Text embeddings
"""

from ml_models.nlp.skill_extractor import SkillEntityExtractor
from ml_models.nlp.industry_classifier import IndustryClassifier

__all__ = ["SkillEntityExtractor", "IndustryClassifier"]
