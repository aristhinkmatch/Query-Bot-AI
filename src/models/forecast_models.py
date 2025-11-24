"""
Forecast Models - Task 5
Palm Plantation Intelligence System

This module defines data models for production forecasting,
including time-series data structures, forecast results, and model performance tracking.
"""

from sqlalchemy import Column, Integer, String, DateTime, Float, Boolean, Text
from sqlalchemy.sql import func
from database import Base
import json
from typing import Any, Dict

class ProductionForecast(Base):
    """
    Model for storing production forecasts.

    Tracks historical forecasts and their accuracy for continuous model improvement.
    """
    __tablename__ = "production_forecasts"

    id = Column(Integer, primary_key=True, index=True)
    forecast_date = Column(DateTime(timezone=True), nullable=False, index=True)
    forecast_period_start = Column(DateTime(timezone=True), nullable=False)
    forecast_period_end = Column(DateTime(timezone=True), nullable=False)
    estate_id = Column(Integer, nullable=False, index=True)

    # Forecast Types
    forecast_type = Column(String(50), nullable=False)  # 'tbs', 'cpo', 'pk'
    forecast_granularity = Column(String(20), nullable=False)  # 'daily', 'weekly', 'monthly', 'quarterly'

    # Forecast Values (in kg)
    forecasted_value = Column(Float, nullable=False, comment="Predicted production value")
    lower_bound_80 = Column(Float, comment="Lower 80% confidence interval")
    upper_bound_80 = Column(Float, comment="Upper 80% confidence interval")
    lower_bound_95 = Column(Float, comment="Lower 95% confidence interval")
    upper_bound_95 = Column(Float, comment="Upper 95% confidence interval")

    # Scenario Forecasts
    conservative_value = Column(Float, comment="Conservative scenario (P10)")
    optimistic_value = Column(Float, comment="Optimistic scenario (P90)")
    most_likely_value = Column(Float, comment="Most likely scenario (P50)")

    # Model Information
    model_name = Column(String(100), comment="Forecasting model used (e.g., ARIMA, Prophet)")
    model_version = Column(String(50), comment="Model version")
    training_data_start = Column(DateTime(timezone=True), comment="Training data start date")
    training_data_end = Column(DateTime(timezone=True), comment="Training data end date")
    model_parameters = Column(Text, comment="JSON string of model parameters")

    # Forecast Quality Metrics
    forecast_accuracy = Column(Float, comment="Accuracy percentage (when actual data available)")
    mean_absolute_error = Column(Float, comment="MAE when actual data available")
    root_mean_square_error = Column(Float, comment="RMSE when actual data available")

    # Seasonal Information
    has_seasonal_adjustment = Column(Boolean, default=True, comment="Whether seasonal adjustment was applied")
    seasonal_factor = Column(Float, comment="Seasonal adjustment factor")
    trend_component = Column(Float, comment="Trend component")
    cyclical_component = Column(Float, comment="Cyclical component")

    # External Factors
    weather_impact = Column(Float, comment="Weather impact factor")
    disease_impact = Column(Float, comment="Disease impact factor")
    maintenance_impact = Column(Float, comment="Planned maintenance impact")

    # Forecast Metadata
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    is_active = Column(Boolean, default=True, comment="Whether this is the current active forecast")

    # Additional Context
    forecast_notes = Column(Text, comment="Additional notes about the forecast")
    assumptions = Column(Text, comment="Key assumptions made in the forecast")

    def calculate_confidence_intervals(self, standard_deviation: float):
        """Calculate confidence intervals based on standard deviation.

        Args:
            standard_deviation: Standard deviation of forecast errors
        """
        # 80% confidence interval (approximately ±1.28σ)
        confidence_80 = standard_deviation * 1.28
        self.lower_bound_80 = round(self.forecasted_value - confidence_80, 2)
        self.upper_bound_80 = round(self.forecasted_value + confidence_80, 2)

        # 95% confidence interval (approximately ±1.96σ)
        confidence_95 = standard_deviation * 1.96
        self.lower_bound_95 = round(self.forecasted_value - confidence_95, 2)
        self.upper_bound_95 = round(self.forecasted_value + confidence_95, 2)

    def calculate_scenarios(self, historical_std: float):
        """Calculate scenario forecasts based on historical variance.

        Args:
            historical_std: Historical standard deviation
        """
        # Conservative: 10th percentile (approximately -1.28σ)
        self.conservative_value = round(self.forecasted_value - (historical_std * 1.28), 2)

        # Most likely: 50th percentile (median)
        self.most_likely_value = round(self.forecasted_value, 2)

        # Optimistic: 90th percentile (approximately +1.28σ)
        self.optimistic_value = round(self.forecasted_value + (historical_std * 1.28), 2)

    def update_accuracy(self, actual_value: float):
        """Update forecast accuracy metrics.

        Args:
            actual_value: Actual production value that occurred
        """
        error = abs(actual_value - self.forecasted_value)
        percentage_error = (error / actual_value * 100) if actual_value > 0 else 0

        self.forecast_accuracy = round(100 - percentage_error, 2)
        self.mean_absolute_error = round(error, 2)

        # Note: RMSE would need multiple actual values to calculate properly
        # This will be calculated batch-wise in the analyzer

    def to_dict(self) -> Dict[str, Any]:
        """
        Convert forecast to a dictionary aligned with TimeSeriesAnalyzer.generate_forecast output.

        Notes:
        - Ensures stable JSON-safe structure for API responses.
        - Matches keys used by ForecastingAgent and TimeSeriesAnalyzer.
        """
        return {
            "id": self.id,
            "forecast_date": self.forecast_date.isoformat() if self.forecast_date else None,
            "period": {
                "start": self.forecast_period_start.isoformat() if self.forecast_period_start else None,
                "end": self.forecast_period_end.isoformat() if self.forecast_period_end else None,
            },
            "estate_id": self.estate_id,
            "type": self.forecast_type,
            "granularity": self.forecast_granularity,
            "forecast": {
                "value": self.forecasted_value,
                "confidence_intervals": {
                    "80": {
                        "lower": self.lower_bound_80,
                        "upper": self.upper_bound_80,
                    },
                    "95": {
                        "lower": self.lower_bound_95,
                        "upper": self.upper_bound_95,
                    },
                },
                "scenarios": {
                    "conservative": self.conservative_value,
                    "most_likely": self.most_likely_value,
                    "optimistic": self.optimistic_value,
                },
            },
            "model": {
                "name": self.model_name,
                "version": self.model_version,
                "training_period": {
                    "start": self.training_data_start.isoformat() if self.training_data_start else None,
                    "end": self.training_data_end.isoformat() if self.training_data_end else None,
                }
                if self.training_data_start
                else None,
            },
            "quality": {
                "accuracy": self.forecast_accuracy,
                "mae": self.mean_absolute_error,
                "rmse": self.root_mean_square_error,
            },
            "components": {
                "seasonal_factor": self.seasonal_factor,
                "trend": self.trend_component,
                "cyclical": self.cyclical_component,
                "weather_impact": self.weather_impact,
                "disease_impact": self.disease_impact,
                "maintenance_impact": self.maintenance_impact,
            },
            "metadata": {
                "created_at": self.created_at.isoformat() if self.created_at else None,
                "updated_at": self.updated_at.isoformat() if self.updated_at else None,
                "is_active": self.is_active,
                "notes": self.forecast_notes,
                "assumptions": self.assumptions,
            },
        }

    def __repr__(self):
        return f"<ProductionForecast(id={self.id}, type='{self.forecast_type}', date='{self.forecast_period_start.date()}', value={self.forecasted_value})>"


class ForecastModelPerformance(Base):
    """
    Model for tracking overall forecast model performance.

    Stores aggregate statistics for model evaluation and comparison.
    """
    __tablename__ = "forecast_model_performance"

    id = Column(Integer, primary_key=True, index=True)
    model_name = Column(String(100), nullable=False, index=True)
    model_version = Column(String(50), nullable=False)
    forecast_type = Column(String(50), nullable=False)  # 'tbs', 'cpo', 'pk'
    evaluation_date = Column(DateTime(timezone=True), nullable=False, index=True)

    # Performance Metrics
    mean_absolute_error = Column(Float, comment="Average MAE")
    mean_absolute_percentage_error = Column(Float, comment="Average MAPE")
    root_mean_square_error = Column(Float, comment="Average RMSE")
    mean_bias_error = Column(Float, comment="Average bias (MBE)")

    # Accuracy by Horizon
    accuracy_7_day = Column(Float, comment="Accuracy for 7-day forecasts")
    accuracy_30_day = Column(Float, comment="Accuracy for 30-day forecasts")
    accuracy_90_day = Column(Float, comment="Accuracy for 90-day forecasts")
    accuracy_180_day = Column(Float, comment="Accuracy for 180-day forecasts")

    # Data Quality Metrics
    training_samples_count = Column(Integer, comment="Number of samples used for training")
    forecast_count = Column(Integer, comment="Number of forecasts generated")
    evaluation_period_days = Column(Integer, comment="Number of days in evaluation period")

    # Model Complexity
    parameter_count = Column(Integer, comment="Number of parameters in model")
    training_time_seconds = Column(Float, comment="Time taken to train model")

    # Additional Metrics
    r_squared = Column(Float, comment="Coefficient of determination")
    explained_variance = Column(Float, comment="Explained variance score")

    created_at = Column(DateTime(timezone=True), server_default=func.now())

    def to_dict(self):
        """Convert performance metrics to dictionary."""
        return {
            'id': self.id,
            'model': {
                'name': self.model_name,
                'version': self.model_version,
                'type': self.forecast_type
            },
            'evaluation_date': self.evaluation_date.isoformat() if self.evaluation_date else None,
            'accuracy': {
                'mae': self.mean_absolute_error,
                'mape': self.mean_absolute_percentage_error,
                'rmse': self.root_mean_square_error,
                'bias': self.mean_bias_error,
                'r_squared': self.r_squared,
                'explained_variance': self.explained_variance
            },
            'horizon_accuracy': {
                '7_day': self.accuracy_7_day,
                '30_day': self.accuracy_30_day,
                '90_day': self.accuracy_90_day,
                '180_day': self.accuracy_180_day
            },
            'data_quality': {
                'training_samples': self.training_samples_count,
                'forecast_count': self.forecast_count,
                'evaluation_period_days': self.evaluation_period_days
            },
            'complexity': {
                'parameters': self.parameter_count,
                'training_time_seconds': self.training_time_seconds
            },
            'created_at': self.created_at.isoformat() if self.created_at else None
        }

    def __repr__(self):
        return f"<ForecastModelPerformance(id={self.id}, model='{self.model_name} v{self.model_version}', type='{self.forecast_type}', mae={self.mean_absolute_error})>"


class SeasonalPattern(Base):
    """
    Model for storing identified seasonal patterns.

    Captures cyclical behavior in production data for forecasting.
    """
    __tablename__ = "seasonal_patterns"

    id = Column(Integer, primary_key=True, index=True)
    pattern_name = Column(String(100), nullable=False)
    forecast_type = Column(String(50), nullable=False)  # 'tbs', 'cpo', 'pk'
    pattern_type = Column(String(50), nullable=False)  # 'monthly', 'quarterly', 'annual', 'custom'

    # Pattern Definition
    pattern_start_month = Column(Integer, comment="Start month (1-12)")
    pattern_end_month = Column(Integer, comment="End month (1-12)")
    peak_months = Column(String(50), comment="Comma-separated list of peak months")
    trough_months = Column(String(50), comment="Comma-separated list of trough months")

    # Pattern Metrics
    amplitude = Column(Float, comment="Pattern amplitude (peak - trough)")
    average_peak_value = Column(Float, comment="Average value during peak months")
    average_trough_value = Column(Float, comment="Average value during trough months")
    seasonal_index = Column(Float, comment="Seasonal index (1.0 = no seasonality)")

    # Pattern Statistics
    correlation_strength = Column(Float, comment="Correlation strength with time")
    statistical_significance = Column(Float, comment="P-value of the pattern")
    confidence_level = Column(Float, comment="Confidence level (0-1)")

    # Pattern Data
    monthly_factors = Column(Text, comment="JSON string of monthly adjustment factors")
    historical_data_points = Column(Integer, comment="Number of historical data points analyzed")

    # Metadata
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    is_active = Column(Boolean, default=True, comment="Whether pattern is currently used in forecasting")

    created_by = Column(String(100), comment="User or system that created this pattern")

    def to_dict(self):
        """Convert pattern to dictionary."""
        return {
            'id': self.id,
            'name': self.pattern_name,
            'type': self.forecast_type,
            'pattern_type': self.pattern_type,
            'period': {
                'start_month': self.pattern_start_month,
                'end_month': self.pattern_end_month,
                'peak_months': self.peak_months.split(',') if self.peak_months else [],
                'trough_months': self.trough_months.split(',') if self.trough_months else []
            },
            'metrics': {
                'amplitude': self.amplitude,
                'peak_average': self.average_peak_value,
                'trough_average': self.average_trough_value,
                'seasonal_index': self.seasonal_index
            },
            'statistics': {
                'correlation_strength': self.correlation_strength,
                'significance': self.statistical_significance,
                'confidence': self.confidence_level,
                'data_points': self.historical_data_points
            },
            # Parse monthly_factors safely from JSON; never use eval in production paths
            'monthly_factors': self._parse_monthly_factors(),
            'metadata': {
                'is_active': self.is_active,
                'created_at': self.created_at.isoformat() if self.created_at else None,
                'updated_at': self.updated_at.isoformat() if self.updated_at else None,
                'created_by': self.created_by
            }
        }

    def _parse_monthly_factors(self) -> Dict[str, float]:
        """
        Safely parse monthly_factors JSON/text field.

        Supports:
        - Proper JSON objects: {"1": 1.0, "2": 0.95, ...}
        - Fallback to empty dict on any parsing error.
        """
        if not self.monthly_factors:
            return {}
        try:
            # If already JSON-like, load directly
            data = json.loads(self.monthly_factors)
            if isinstance(data, dict):
                return data
            # If it's a list of factors, map 1..12
            if isinstance(data, list):
                return {str(i + 1): float(v) for i, v in enumerate(data)}
        except Exception:
            # Silent fallback; upstream services should handle missing factors gracefully
            pass
        return {}

    def __repr__(self):
        return f"<SeasonalPattern(id={self.id}, name='{self.pattern_name}', type='{self.forecast_type}', amplitude={self.amplitude})>"
