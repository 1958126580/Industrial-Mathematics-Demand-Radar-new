"""
IMDRS V2.0 NLP 模型包

本包包含以下 NLP 模型：
- 技能实体提取
- 行业分类
- 文本 embedding
"""

from ml_models.nlp.skill_extractor import SkillEntityExtractor
from ml_models.nlp.industry_classifier import IndustryClassifier

__all__ = ["SkillEntityExtractor", "IndustryClassifier"]
