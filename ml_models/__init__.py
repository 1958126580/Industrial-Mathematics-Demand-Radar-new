"""
IMDRS V2.0 机器学习模型包

本包包含系统所有的 ML/AI 模型：
- NLP：技能提取、行业分类
- Forecasting：技能需求预测
- Knowledge Graph：关系提取、趋势分析
"""

from ml_models.nlp import SkillEntityExtractor, IndustryClassifier
from ml_models.forecasting import SkillForecaster

__all__ = [
    "SkillEntityExtractor",
    "IndustryClassifier",
    "SkillForecaster",
]

__version__ = "2.0.0"
