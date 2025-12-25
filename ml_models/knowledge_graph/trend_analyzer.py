"""
IMDRS V2.0 Trend Analyzer

This module analyzes temporal trends in skill demand and industry patterns.
Provides insights on:
- Rising and declining skills
- Seasonal patterns
- Trend velocity and acceleration
- Trend clustering

Features:
- Multi-scale trend analysis
- Anomaly detection
- Trend forecasting
- Comparative trend analysis
"""

from typing import List, Dict, Optional, Tuple
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum

import numpy as np
import structlog

logger = structlog.get_logger(__name__)


class TrendDirection(Enum):
    """Direction of a trend."""

    RISING = "rising"
    DECLINING = "declining"
    STABLE = "stable"
    VOLATILE = "volatile"


class TrendStrength(Enum):
    """Strength/magnitude of a trend."""

    WEAK = "weak"
    MODERATE = "moderate"
    STRONG = "strong"
    VERY_STRONG = "very_strong"


@dataclass
class TrendPoint:
    """
    A single data point in a trend series.

    Attributes:
        timestamp: Point in time
        value: Measured value
        normalized_value: Value normalized to 0-100 scale
        velocity: Rate of change at this point
    """

    timestamp: datetime
    value: float
    normalized_value: float = 0.0
    velocity: float = 0.0


@dataclass
class TrendAnalysis:
    """
    Complete trend analysis result.

    Attributes:
        entity_id: ID of the entity being analyzed
        entity_type: Type of entity (skill, industry)
        entity_name: Name of the entity
        direction: Overall trend direction
        strength: Trend strength
        current_value: Most recent value
        change_percent: Percentage change over period
        velocity: Current rate of change
        acceleration: Rate of velocity change
        seasonality: Detected seasonal patterns
        confidence: Confidence in the analysis
        data_points: Historical data points
        forecast_points: Projected future points
        anomalies: Detected anomaly timestamps
        analysis_period: Time period analyzed
        generated_at: Analysis timestamp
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
        """Convert analysis to dictionary representation."""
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
    Comparative analysis between multiple entities.

    Attributes:
        entities: List of entity IDs being compared
        correlation_matrix: Pairwise correlations
        leader_laggard: Which entities lead/lag others
        divergence_points: Where trends diverged
        convergence_points: Where trends converged
    """

    entities: List[int]
    correlation_matrix: List[List[float]]
    leader_laggard: Dict[int, Dict]
    divergence_points: List[Dict]
    convergence_points: List[Dict]


class TrendAnalyzer:
    """
    Analyzes temporal trends in skill demand and industry patterns.

    Uses statistical methods to:
    - Detect trend direction and strength
    - Identify seasonality
    - Forecast future values
    - Compare multiple trends
    """

    def __init__(
        self,
        min_data_points: int = 10,
        smoothing_window: int = 7,
        seasonality_periods: List[int] = None,
    ):
        """
        Initialize the trend analyzer.

        Args:
            min_data_points: Minimum points required for analysis
            smoothing_window: Window size for smoothing
            seasonality_periods: Periods to check for seasonality (days)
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
        Analyze trend for a single entity.

        Args:
            entity_id: Entity identifier
            entity_type: Type of entity (skill, industry)
            entity_name: Name of the entity
            data: Historical data points [{date, value}]
            forecast_horizon: Days to forecast ahead

        Returns:
            Complete trend analysis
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

        # Sort data by date
        sorted_data = sorted(data, key=lambda d: d["date"])

        # Extract values
        timestamps = [d["date"] for d in sorted_data]
        values = np.array([d["value"] for d in sorted_data])

        # Smooth the data
        smoothed_values = self._smooth_series(values)

        # Calculate velocity (first derivative)
        velocities = self._calculate_velocity(smoothed_values)

        # Calculate acceleration (second derivative)
        acceleration = self._calculate_acceleration(velocities)

        # Determine trend direction and strength
        direction = self._determine_direction(velocities)
        strength = self._determine_strength(velocities, values)

        # Detect seasonality
        seasonality = self._detect_seasonality(values, timestamps)

        # Detect anomalies
        anomalies = self._detect_anomalies(values, timestamps)

        # Create trend points
        trend_points = self._create_trend_points(
            timestamps, values, smoothed_values, velocities
        )

        # Generate forecast
        forecast_points = self._generate_forecast(
            timestamps, smoothed_values, velocities, forecast_horizon
        )

        # Calculate overall metrics
        change_percent = (
            ((values[-1] - values[0]) / values[0] * 100) if values[0] != 0 else 0
        )
        current_velocity = velocities[-1] if len(velocities) > 0 else 0
        current_acceleration = acceleration[-1] if len(acceleration) > 0 else 0

        # Calculate confidence based on data quality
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
        Apply moving average smoothing to the series.

        Args:
            values: Raw values

        Returns:
            Smoothed values
        """
        if len(values) < self.smoothing_window:
            return values

        # Simple moving average
        kernel = np.ones(self.smoothing_window) / self.smoothing_window
        smoothed = np.convolve(values, kernel, mode="valid")

        # Pad to maintain length
        padding = len(values) - len(smoothed)
        smoothed = np.concatenate([values[:padding], smoothed])

        return smoothed

    def _calculate_velocity(self, values: np.ndarray) -> np.ndarray:
        """
        Calculate rate of change at each point.

        Args:
            values: Series values

        Returns:
            Velocity at each point
        """
        if len(values) < 2:
            return np.array([0.0])

        velocities = np.diff(values)
        # Pad first value
        velocities = np.concatenate([[0], velocities])

        return velocities

    def _calculate_acceleration(self, velocities: np.ndarray) -> np.ndarray:
        """
        Calculate acceleration (second derivative).

        Args:
            velocities: Velocity values

        Returns:
            Acceleration at each point
        """
        return self._calculate_velocity(velocities)

    def _determine_direction(self, velocities: np.ndarray) -> TrendDirection:
        """
        Determine overall trend direction.

        Args:
            velocities: Velocity values

        Returns:
            Trend direction
        """
        if len(velocities) < 2:
            return TrendDirection.STABLE

        # Look at recent velocities
        recent_velocities = velocities[-min(30, len(velocities)):]
        avg_velocity = np.mean(recent_velocities)
        velocity_std = np.std(recent_velocities)

        # Check for volatility
        if velocity_std > abs(avg_velocity) * 2:
            return TrendDirection.VOLATILE

        # Determine direction based on average velocity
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
        Determine trend strength.

        Args:
            velocities: Velocity values
            values: Original values

        Returns:
            Trend strength
        """
        if len(values) < 2:
            return TrendStrength.WEAK

        # Calculate percentage change per period
        value_range = np.max(values) - np.min(values)
        if np.mean(values) == 0:
            relative_change = 0
        else:
            relative_change = value_range / np.mean(values)

        # Thresholds for strength classification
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
        Detect seasonal patterns in the data.

        Args:
            values: Series values
            timestamps: Corresponding timestamps

        Returns:
            Dict of detected seasonal patterns and their strengths
        """
        seasonality = {}

        if len(values) < 60:  # Need sufficient data
            return seasonality

        # Check each potential period
        for period in self.seasonality_periods:
            if len(values) < period * 2:
                continue

            # Compute autocorrelation at the period lag
            if len(values) > period:
                autocorr = np.corrcoef(values[:-period], values[period:])[0, 1]

                if not np.isnan(autocorr) and autocorr > 0.3:
                    period_name = self._period_to_name(period)
                    seasonality[period_name] = float(autocorr)

        return seasonality

    def _period_to_name(self, period: int) -> str:
        """Convert period in days to human-readable name."""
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
        Detect anomalous data points.

        Args:
            values: Series values
            timestamps: Corresponding timestamps
            threshold: Z-score threshold for anomaly

        Returns:
            List of anomaly timestamps
        """
        if len(values) < 10:
            return []

        # Calculate z-scores
        mean = np.mean(values)
        std = np.std(values)

        if std == 0:
            return []

        z_scores = np.abs((values - mean) / std)

        # Find points exceeding threshold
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
        Create TrendPoint objects from arrays.

        Args:
            timestamps: Point timestamps
            raw_values: Original values
            smoothed_values: Smoothed values
            velocities: Velocities

        Returns:
            List of TrendPoint objects
        """
        # Normalize to 0-100 scale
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
        Generate simple forecast based on recent trends.

        Args:
            timestamps: Historical timestamps
            values: Historical values
            velocities: Historical velocities
            horizon: Days to forecast

        Returns:
            List of forecast TrendPoints
        """
        if len(values) < 2:
            return []

        # Use exponential smoothing for forecast
        last_value = values[-1]
        last_date = timestamps[-1]

        # Calculate average recent velocity
        recent_velocity = np.mean(velocities[-min(14, len(velocities)):])

        # Apply damping factor for longer forecasts
        damping = 0.98

        forecast_points = []
        current_value = last_value
        current_velocity = recent_velocity

        for i in range(1, horizon + 1):
            # Apply damped velocity
            current_velocity *= damping
            current_value += current_velocity

            # Ensure non-negative
            current_value = max(0, current_value)

            forecast_date = last_date + timedelta(days=i)

            # Normalize assuming similar scale as historical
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
        Calculate confidence in the analysis.

        Args:
            values: Series values
            data_count: Number of data points

        Returns:
            Confidence score (0-1)
        """
        # Base confidence on data quantity
        quantity_score = min(1.0, data_count / 100)

        # Reduce confidence for high variance data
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
        Create minimal analysis when insufficient data.

        Args:
            entity_id: Entity ID
            entity_type: Entity type
            entity_name: Entity name
            data: Available data

        Returns:
            Minimal TrendAnalysis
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
        Compare trends across multiple entities.

        Args:
            analyses: List of trend analyses to compare

        Returns:
            Comparative trend analysis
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

        # Build correlation matrix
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

        # Identify leader/laggard relationships
        leader_laggard = self._identify_leader_laggard(analyses)

        # Find divergence and convergence points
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
        """Compute correlation between two trend series."""
        values1 = [p.value for p in analysis1.data_points]
        values2 = [p.value for p in analysis2.data_points]

        # Align to common length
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
        """Identify which trends lead or lag others."""
        leader_laggard = {}

        for analysis in analyses:
            leader_laggard[analysis.entity_id] = {
                "velocity_rank": 0,
                "leads": [],
                "lags": [],
            }

        # Rank by velocity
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
        """Find points where trends diverged."""
        # Simplified: Find timestamps where directions differed
        divergences = []
        # Implementation would compare directions at each timestamp
        return divergences

    def _find_convergence_points(
        self,
        analyses: List[TrendAnalysis],
    ) -> List[Dict]:
        """Find points where trends converged."""
        # Simplified: Find timestamps where trends came together
        convergences = []
        # Implementation would compare values at each timestamp
        return convergences
