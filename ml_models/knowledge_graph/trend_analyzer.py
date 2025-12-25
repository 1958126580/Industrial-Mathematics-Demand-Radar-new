"""
IMDRS V2.0 趋势分析器

本模块分析技能需求和行业模式的时间趋势。
提供以下洞察：
- 上升和下降的技能
- 季节性模式
- 趋势速度和加速度
- 趋势聚类

功能特性：
- 多尺度趋势分析
- 异常检测
- 趋势预测
- 比较趋势分析
"""

from typing import List, Dict, Optional, Tuple
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum

import numpy as np
import structlog

logger = structlog.get_logger(__name__)


class TrendDirection(Enum):
    """趋势方向。"""

    RISING = "rising"
    DECLINING = "declining"
    STABLE = "stable"
    VOLATILE = "volatile"


class TrendStrength(Enum):
    """趋势强度/幅度。"""

    WEAK = "weak"
    MODERATE = "moderate"
    STRONG = "strong"
    VERY_STRONG = "very_strong"


@dataclass
class TrendPoint:
    """
    趋势序列中的单个数据点。

    属性：
        timestamp: 时间点
        value: 测量值
        normalized_value: 标准化到 0-100 范围的值
        velocity: 此点的变化率
    """

    timestamp: datetime
    value: float
    normalized_value: float = 0.0
    velocity: float = 0.0


@dataclass
class TrendAnalysis:
    """
    完整的趋势分析结果。

    属性：
        entity_id: 被分析实体的 ID
        entity_type: 实体类型（skill、industry）
        entity_name: 实体名称
        direction: 总体趋势方向
        strength: 趋势强度
        current_value: 最新值
        change_percent: 期间内的百分比变化
        velocity: 当前变化率
        acceleration: 速度的变化率
        seasonality: 检测到的季节性模式
        confidence: 分析的置信度
        data_points: 历史数据点
        forecast_points: 预测的未来点
        anomalies: 检测到的异常时间戳
        analysis_period: 分析的时间段
        generated_at: 分析时间戳
    """

    entity_id: int
    entity_type: str
    entity_name: str
    direction: TrendDirection
    strength: TrendStrength
    current_value: float
    change_percent: float
    velocity: float
    acceleration: float
    seasonality: Dict[str, float] = field(default_factory=dict)
    confidence: float = 0.0
    data_points: List[TrendPoint] = field(default_factory=list)
    forecast_points: List[TrendPoint] = field(default_factory=list)
    anomalies: List[datetime] = field(default_factory=list)
    analysis_period: Tuple[datetime, datetime] = None
    generated_at: datetime = field(default_factory=datetime.utcnow)

    def to_dict(self) -> Dict:
        """将分析转换为字典表示。"""
        return {
            "entity_id": self.entity_id,
            "entity_type": self.entity_type,
            "entity_name": self.entity_name,
            "direction": self.direction.value,
            "strength": self.strength.value,
            "current_value": self.current_value,
            "change_percent": self.change_percent,
            "velocity": self.velocity,
            "acceleration": self.acceleration,
            "seasonality": self.seasonality,
            "confidence": self.confidence,
            "data_points": [
                {
                    "timestamp": p.timestamp.isoformat(),
                    "value": p.value,
                    "normalized_value": p.normalized_value,
                    "velocity": p.velocity,
                }
                for p in self.data_points
            ],
            "forecast_points": [
                {
                    "timestamp": p.timestamp.isoformat(),
                    "value": p.value,
                    "normalized_value": p.normalized_value,
                    "velocity": p.velocity,
                }
                for p in self.forecast_points
            ],
            "anomalies": [a.isoformat() for a in self.anomalies],
            "analysis_period": (
                [self.analysis_period[0].isoformat(), self.analysis_period[1].isoformat()]
                if self.analysis_period else None
            ),
            "generated_at": self.generated_at.isoformat(),
        }


@dataclass
class ComparativeTrend:
    """
    多个实体之间的比较分析。

    属性：
        entities: 被比较的实体 ID 列表
        correlation_matrix: 成对相关性
        leader_laggard: 哪些实体领先/滞后于其他实体
        divergence_points: 趋势分化的地方
        convergence_points: 趋势汇聚的地方
    """

    entities: List[int]
    correlation_matrix: List[List[float]]
    leader_laggard: Dict[int, Dict]
    divergence_points: List[Dict]
    convergence_points: List[Dict]


class TrendAnalyzer:
    """
    分析技能需求和行业模式的时间趋势。

    使用统计方法来：
    - 检测趋势方向和强度
    - 识别季节性
    - 预测未来值
    - 比较多个趋势
    """

    def __init__(
        self,
        min_data_points: int = 10,
        smoothing_window: int = 7,
        seasonality_periods: List[int] = None,
    ):
        """
        初始化趋势分析器。

        参数：
            min_data_points: 分析所需的最小点数
            smoothing_window: 平滑的窗口大小
            seasonality_periods: 要检查季节性的周期（天数）
        """
        self.min_data_points = min_data_points
        self.smoothing_window = smoothing_window
        self.seasonality_periods = seasonality_periods or [7, 30, 90, 365]

    def analyze(
        self,
        entity_id: int,
        entity_type: str,
        entity_name: str,
        data: List[Dict],
        forecast_horizon: int = 30,
    ) -> TrendAnalysis:
        """
        分析单个实体的趋势。

        参数：
            entity_id: 实体标识符
            entity_type: 实体类型（skill、industry）
            entity_name: 实体名称
            data: 历史数据点 [{date, value}]
            forecast_horizon: 预测的天数

        返回：
            完整的趋势分析
        """
        if len(data) < self.min_data_points:
            logger.warning(
                "Insufficient data for trend analysis",
                entity_id=entity_id,
                points=len(data),
                required=self.min_data_points,
            )
            return self._create_minimal_analysis(
                entity_id, entity_type, entity_name, data
            )

        # 按日期排序数据
        sorted_data = sorted(data, key=lambda d: d["date"])

        # 提取值
        timestamps = [d["date"] for d in sorted_data]
        values = np.array([d["value"] for d in sorted_data])

        # 平滑数据
        smoothed_values = self._smooth_series(values)

        # 计算速度（一阶导数）
        velocities = self._calculate_velocity(smoothed_values)

        # 计算加速度（二阶导数）
        acceleration = self._calculate_acceleration(velocities)

        # 确定趋势方向和强度
        direction = self._determine_direction(velocities)
        strength = self._determine_strength(velocities, values)

        # 检测季节性
        seasonality = self._detect_seasonality(values, timestamps)

        # 检测异常
        anomalies = self._detect_anomalies(values, timestamps)

        # 创建趋势点
        trend_points = self._create_trend_points(
            timestamps, values, smoothed_values, velocities
        )

        # 生成预测
        forecast_points = self._generate_forecast(
            timestamps, smoothed_values, velocities, forecast_horizon
        )

        # 计算总体指标
        change_percent = (
            ((values[-1] - values[0]) / values[0] * 100) if values[0] != 0 else 0
        )
        current_velocity = velocities[-1] if len(velocities) > 0 else 0
        current_acceleration = acceleration[-1] if len(acceleration) > 0 else 0

        # 基于数据质量计算置信度
        confidence = self._calculate_confidence(values, len(data))

        analysis_period = (timestamps[0], timestamps[-1])

        return TrendAnalysis(
            entity_id=entity_id,
            entity_type=entity_type,
            entity_name=entity_name,
            direction=direction,
            strength=strength,
            current_value=float(values[-1]),
            change_percent=float(change_percent),
            velocity=float(current_velocity),
            acceleration=float(current_acceleration),
            seasonality=seasonality,
            confidence=confidence,
            data_points=trend_points,
            forecast_points=forecast_points,
            anomalies=anomalies,
            analysis_period=analysis_period,
        )

    def _smooth_series(self, values: np.ndarray) -> np.ndarray:
        """
        对序列应用移动平均平滑。

        参数：
            values: 原始值

        返回：
            平滑后的值
        """
        if len(values) < self.smoothing_window:
            return values

        # 简单移动平均
        kernel = np.ones(self.smoothing_window) / self.smoothing_window
        smoothed = np.convolve(values, kernel, mode="valid")

        # 填充以保持长度
        padding = len(values) - len(smoothed)
        smoothed = np.concatenate([values[:padding], smoothed])

        return smoothed

    def _calculate_velocity(self, values: np.ndarray) -> np.ndarray:
        """
        计算每个点的变化率。

        参数：
            values: 序列值

        返回：
            每个点的速度
        """
        if len(values) < 2:
            return np.array([0.0])

        velocities = np.diff(values)
        # 填充第一个值
        velocities = np.concatenate([[0], velocities])

        return velocities

    def _calculate_acceleration(self, velocities: np.ndarray) -> np.ndarray:
        """
        计算加速度（二阶导数）。

        参数：
            velocities: 速度值

        返回：
            每个点的加速度
        """
        return self._calculate_velocity(velocities)

    def _determine_direction(self, velocities: np.ndarray) -> TrendDirection:
        """
        确定总体趋势方向。

        参数：
            velocities: 速度值

        返回：
            趋势方向
        """
        if len(velocities) < 2:
            return TrendDirection.STABLE

        # 查看最近的速度
        recent_velocities = velocities[-min(30, len(velocities)):]
        avg_velocity = np.mean(recent_velocities)
        velocity_std = np.std(recent_velocities)

        # 检查波动性
        if velocity_std > abs(avg_velocity) * 2:
            return TrendDirection.VOLATILE

        # 基于平均速度确定方向
        velocity_threshold = np.mean(np.abs(velocities)) * 0.1

        if avg_velocity > velocity_threshold:
            return TrendDirection.RISING
        elif avg_velocity < -velocity_threshold:
            return TrendDirection.DECLINING
        else:
            return TrendDirection.STABLE

    def _determine_strength(
        self,
        velocities: np.ndarray,
        values: np.ndarray,
    ) -> TrendStrength:
        """
        确定趋势强度。

        参数：
            velocities: 速度值
            values: 原始值

        返回：
            趋势强度
        """
        if len(values) < 2:
            return TrendStrength.WEAK

        # 计算每个时期的百分比变化
        value_range = np.max(values) - np.min(values)
        if np.mean(values) == 0:
            relative_change = 0
        else:
            relative_change = value_range / np.mean(values)

        # 强度分类的阈值
        if relative_change > 0.5:
            return TrendStrength.VERY_STRONG
        elif relative_change > 0.25:
            return TrendStrength.STRONG
        elif relative_change > 0.1:
            return TrendStrength.MODERATE
        else:
            return TrendStrength.WEAK

    def _detect_seasonality(
        self,
        values: np.ndarray,
        timestamps: List[datetime],
    ) -> Dict[str, float]:
        """
        检测数据中的季节性模式。

        参数：
            values: 序列值
            timestamps: 相应的时间戳

        返回：
            检测到的季节性模式及其强度的字典
        """
        seasonality = {}

        if len(values) < 60:  # 需要足够的数据
            return seasonality

        # 检查每个潜在周期
        for period in self.seasonality_periods:
            if len(values) < period * 2:
                continue

            # 计算周期滞后的自相关
            if len(values) > period:
                autocorr = np.corrcoef(values[:-period], values[period:])[0, 1]

                if not np.isnan(autocorr) and autocorr > 0.3:
                    period_name = self._period_to_name(period)
                    seasonality[period_name] = float(autocorr)

        return seasonality

    def _period_to_name(self, period: int) -> str:
        """将天数周期转换为人类可读的名称。"""
        if period == 7:
            return "weekly"
        elif period == 30:
            return "monthly"
        elif period == 90:
            return "quarterly"
        elif period == 365:
            return "yearly"
        else:
            return f"{period}_day"

    def _detect_anomalies(
        self,
        values: np.ndarray,
        timestamps: List[datetime],
        threshold: float = 2.5,
    ) -> List[datetime]:
        """
        检测异常数据点。

        参数：
            values: 序列值
            timestamps: 相应的时间戳
            threshold: 异常的 Z 分数阈值

        返回：
            异常时间戳列表
        """
        if len(values) < 10:
            return []

        # 计算 z 分数
        mean = np.mean(values)
        std = np.std(values)

        if std == 0:
            return []

        z_scores = np.abs((values - mean) / std)

        # 查找超过阈值的点
        anomaly_indices = np.where(z_scores > threshold)[0]

        return [timestamps[i] for i in anomaly_indices]

    def _create_trend_points(
        self,
        timestamps: List[datetime],
        raw_values: np.ndarray,
        smoothed_values: np.ndarray,
        velocities: np.ndarray,
    ) -> List[TrendPoint]:
        """
        从数组创建 TrendPoint 对象。

        参数：
            timestamps: 点的时间戳
            raw_values: 原始值
            smoothed_values: 平滑值
            velocities: 速度

        返回：
            TrendPoint 对象列表
        """
        # 标准化到 0-100 范围
        min_val = np.min(raw_values)
        max_val = np.max(raw_values)
        value_range = max_val - min_val

        if value_range == 0:
            normalized = np.ones_like(raw_values) * 50
        else:
            normalized = ((raw_values - min_val) / value_range) * 100

        points = []
        for i, ts in enumerate(timestamps):
            points.append(TrendPoint(
                timestamp=ts,
                value=float(raw_values[i]),
                normalized_value=float(normalized[i]),
                velocity=float(velocities[i]) if i < len(velocities) else 0.0,
            ))

        return points

    def _generate_forecast(
        self,
        timestamps: List[datetime],
        values: np.ndarray,
        velocities: np.ndarray,
        horizon: int,
    ) -> List[TrendPoint]:
        """
        基于最近趋势生成简单预测。

        参数：
            timestamps: 历史时间戳
            values: 历史值
            velocities: 历史速度
            horizon: 预测天数

        返回：
            预测 TrendPoint 列表
        """
        if len(values) < 2:
            return []

        # 使用指数平滑进行预测
        last_value = values[-1]
        last_date = timestamps[-1]

        # 计算最近的平均速度
        recent_velocity = np.mean(velocities[-min(14, len(velocities)):])

        # 对较长预测应用阻尼因子
        damping = 0.98

        forecast_points = []
        current_value = last_value
        current_velocity = recent_velocity

        for i in range(1, horizon + 1):
            # 应用阻尼速度
            current_velocity *= damping
            current_value += current_velocity

            # 确保非负
            current_value = max(0, current_value)

            forecast_date = last_date + timedelta(days=i)

            # 假设与历史数据类似的范围进行标准化
            min_val = np.min(values)
            max_val = np.max(values)
            value_range = max_val - min_val if max_val != min_val else 1

            normalized = ((current_value - min_val) / value_range) * 100
            normalized = max(0, min(100, normalized))

            forecast_points.append(TrendPoint(
                timestamp=forecast_date,
                value=float(current_value),
                normalized_value=float(normalized),
                velocity=float(current_velocity),
            ))

        return forecast_points

    def _calculate_confidence(
        self,
        values: np.ndarray,
        data_count: int,
    ) -> float:
        """
        计算分析的置信度。

        参数：
            values: 序列值
            data_count: 数据点数量

        返回：
            置信度分数 (0-1)
        """
        # 基于数据数量的基础置信度
        quantity_score = min(1.0, data_count / 100)

        # 对高方差数据降低置信度
        if len(values) > 1:
            cv = np.std(values) / np.mean(values) if np.mean(values) != 0 else 1
            variance_penalty = max(0, 1 - cv / 2)
        else:
            variance_penalty = 0.5

        confidence = (quantity_score * 0.6 + variance_penalty * 0.4)

        return float(min(0.95, max(0.1, confidence)))

    def _create_minimal_analysis(
        self,
        entity_id: int,
        entity_type: str,
        entity_name: str,
        data: List[Dict],
    ) -> TrendAnalysis:
        """
        数据不足时创建最小分析。

        参数：
            entity_id: 实体 ID
            entity_type: 实体类型
            entity_name: 实体名称
            data: 可用数据

        返回：
            最小 TrendAnalysis
        """
        current_value = data[-1]["value"] if data else 0

        return TrendAnalysis(
            entity_id=entity_id,
            entity_type=entity_type,
            entity_name=entity_name,
            direction=TrendDirection.STABLE,
            strength=TrendStrength.WEAK,
            current_value=current_value,
            change_percent=0.0,
            velocity=0.0,
            acceleration=0.0,
            confidence=0.1,
            data_points=[
                TrendPoint(
                    timestamp=d["date"],
                    value=d["value"],
                    normalized_value=50.0,
                    velocity=0.0,
                )
                for d in data
            ],
        )

    def compare_trends(
        self,
        analyses: List[TrendAnalysis],
    ) -> ComparativeTrend:
        """
        比较多个实体的趋势。

        参数：
            analyses: 要比较的趋势分析列表

        返回：
            比较趋势分析
        """
        if len(analyses) < 2:
            return ComparativeTrend(
                entities=[a.entity_id for a in analyses],
                correlation_matrix=[],
                leader_laggard={},
                divergence_points=[],
                convergence_points=[],
            )

        entity_ids = [a.entity_id for a in analyses]

        # 构建相关性矩阵
        n = len(analyses)
        correlation_matrix = [[0.0] * n for _ in range(n)]

        for i in range(n):
            for j in range(n):
                if i == j:
                    correlation_matrix[i][j] = 1.0
                else:
                    correlation_matrix[i][j] = self._compute_correlation(
                        analyses[i], analyses[j]
                    )

        # 识别领先/滞后关系
        leader_laggard = self._identify_leader_laggard(analyses)

        # 查找分化和汇聚点
        divergence_points = self._find_divergence_points(analyses)
        convergence_points = self._find_convergence_points(analyses)

        return ComparativeTrend(
            entities=entity_ids,
            correlation_matrix=correlation_matrix,
            leader_laggard=leader_laggard,
            divergence_points=divergence_points,
            convergence_points=convergence_points,
        )

    def _compute_correlation(
        self,
        analysis1: TrendAnalysis,
        analysis2: TrendAnalysis,
    ) -> float:
        """计算两个趋势序列之间的相关性。"""
        values1 = [p.value for p in analysis1.data_points]
        values2 = [p.value for p in analysis2.data_points]

        # 对齐到公共长度
        min_len = min(len(values1), len(values2))
        if min_len < 2:
            return 0.0

        values1 = values1[:min_len]
        values2 = values2[:min_len]

        correlation = np.corrcoef(values1, values2)[0, 1]

        return float(correlation) if not np.isnan(correlation) else 0.0

    def _identify_leader_laggard(
        self,
        analyses: List[TrendAnalysis],
    ) -> Dict[int, Dict]:
        """识别哪些趋势领先或滞后于其他趋势。"""
        leader_laggard = {}

        for analysis in analyses:
            leader_laggard[analysis.entity_id] = {
                "velocity_rank": 0,
                "leads": [],
                "lags": [],
            }

        # 按速度排名
        sorted_by_velocity = sorted(
            analyses, key=lambda a: a.velocity, reverse=True
        )

        for rank, analysis in enumerate(sorted_by_velocity):
            leader_laggard[analysis.entity_id]["velocity_rank"] = rank + 1

        return leader_laggard

    def _find_divergence_points(
        self,
        analyses: List[TrendAnalysis],
    ) -> List[Dict]:
        """查找趋势分化的点。"""
        # 简化：查找方向不同的时间戳
        divergences = []
        # 实现将比较每个时间戳的方向
        return divergences

    def _find_convergence_points(
        self,
        analyses: List[TrendAnalysis],
    ) -> List[Dict]:
        """查找趋势汇聚的点。"""
        # 简化：查找趋势汇聚的时间戳
        convergences = []
        # 实现将比较每个时间戳的值
        return convergences
