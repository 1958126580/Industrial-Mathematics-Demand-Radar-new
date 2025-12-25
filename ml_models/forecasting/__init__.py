"""
IMDRS V2.0 预测模型包

本包包含时间序列预测模型：
- skill_forecaster: 技能需求预测
"""

from ml_models.forecasting.skill_forecaster import SkillForecaster

__all__ = ["SkillForecaster"]
