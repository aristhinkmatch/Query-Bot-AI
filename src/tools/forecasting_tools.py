"""
Forecasting Tools - Task 5
Palm Plantation Intelligence System

This module provides utility functions for production forecasting,
including time-series analysis, seasonal adjustment, and statistical calculations.
"""

import math
import statistics
from typing import Dict, List, Tuple, Optional
import numpy as np
from datetime import datetime, timedelta

class TimeSeriesDecomposer:
    """
    Utility class for decomposing time series into trend, seasonal, and residual components.
    """

    @staticmethod
    def decompose(data: List[float], period: int = 12) -> Dict[str, List[float]]:
        """
        Decompose time series into trend, seasonal, and residual components.

        Args:
            data: Time series data
            period: Seasonal period (e.g., 12 for monthly data with yearly seasonality)

        Returns:
            Dictionary with trend, seasonal, and residual components
        """
        if len(data) < period * 2:
            return {
                'trend': data.copy(),
                'seasonal': [1.0] * len(data),
                'residual': [0.0] * len(data)
            }

        # Calculate trend using moving average
        trend = TimeSeriesDecomposer._calculate_trend(data, period)

        # Detrend the data
        detrended = [data[i] / trend[i] if trend[i] != 0 else 1.0 for i in range(len(data))]

        # Calculate seasonal component
        seasonal = TimeSeriesDecomposer._calculate_seasonal(detrended, period)

        # Calculate residuals
        residual = []
        for i in range(len(data)):
            expected = trend[i] * seasonal[i]
            residual.append(data[i] - expected if expected != 0 else 0)

        return {
            'trend': trend,
            'seasonal': seasonal,
            'residual': residual
        }

    @staticmethod
    def _calculate_trend(data: List[float], period: int) -> List[float]:
        """Calculate trend component using centered moving average."""
        trend = []
        half_period = period // 2

        for i in range(len(data)):
            if i < half_period or i >= len(data) - half_period:
                # Use simple moving average for edge points
                start = max(0, i - half_period)
                end = min(len(data), i + half_period + 1)
                trend.append(statistics.mean(data[start:end]))
            else:
                # Use centered moving average
                start = i - half_period
                end = i + half_period + 1
                avg = statistics.mean(data[start:end])

                # Adjust for even period
                if period % 2 == 0:
                    avg = statistics.mean([avg, statistics.mean(data[start-1:end])])

                trend.append(avg)

        return trend

    @staticmethod
    def _calculate_seasonal(detrended: List[float], period: int) -> List[float]:
        """Calculate seasonal component."""
        seasonal_averages = [1.0] * period

        # Calculate average for each season
        for season in range(period):
            season_values = []
            for i in range(season, len(detrended), period):
                season_values.append(detrended[i])

            if season_values:
                seasonal_averages[season] = statistics.mean(season_values)
            else:
                seasonal_averages[season] = 1.0

        # Normalize seasonal factors to average 1.0
        avg_factor = statistics.mean(seasonal_averages)
        if avg_factor != 0:
            seasonal_averages = [x / avg_factor for x in seasonal_averages]

        # Expand to full series
        seasonal = []
        for i in range(len(detrended)):
            seasonal.append(seasonal_averages[i % period])

        return seasonal


class SeasonalAdjuster:
    """
    Utility class for seasonal adjustment of time series data.
    """

    @staticmethod
    def adjust(data: List[float], seasonal_factors: List[float]) -> List[float]:
        """
        Apply seasonal adjustment to data.

        Args:
            data: Original time series data
            seasonal_factors: Seasonal adjustment factors

        Returns:
            Seasonally adjusted data
        """
        if len(data) != len(seasonal_factors):
            raise ValueError("Data and seasonal factors must have same length")

        adjusted = []
        for i in range(len(data)):
            adjustment = data[i] / seasonal_factors[i] if seasonal_factors[i] != 0 else data[i]
            adjusted.append(adjustment)

        return adjusted

    @staticmethod
    def generate_monthly_factors(monthly_averages: Dict[int, float]) -> Dict[int, float]:
        """
        Generate monthly seasonal factors from monthly averages.

        Args:
            monthly_averages: Dictionary mapping month (1-12) to average value

        Returns:
            Dictionary mapping month to seasonal factor
        """
        if not monthly_averages:
            return {i: 1.0 for i in range(1, 13)}

        # Calculate overall average
        avg = statistics.mean(monthly_averages.values())

        # Calculate factors
        factors = {}
        for month in range(1, 13):
            if month in monthly_averages:
                factors[month] = monthly_averages[month] / avg if avg != 0 else 1.0
            else:
                # Use interpolation or default to 1.0
                factors[month] = 1.0

        return factors

    @staticmethod
    def get_quarterly_factors(monthly_factors: Dict[int, float]) -> Dict[str, float]:
        """
        Convert monthly factors to quarterly factors.

        Args:
            monthly_factors: Dictionary mapping month to seasonal factor

        Returns:
            Dictionary mapping quarter to seasonal factor
        """
        quarters = {
            'Q1': statistics.mean([monthly_factors.get(1, 1.0), monthly_factors.get(2, 1.0), monthly_factors.get(3, 1.0)]),
            'Q2': statistics.mean([monthly_factors.get(4, 1.0), monthly_factors.get(5, 1.0), monthly_factors.get(6, 1.0)]),
            'Q3': statistics.mean([monthly_factors.get(7, 1.0), monthly_factors.get(8, 1.0), monthly_factors.get(9, 1.0)]),
            'Q4': statistics.mean([monthly_factors.get(10, 1.0), monthly_factors.get(11, 1.0), monthly_factors.get(12, 1.0)])
        }

        return quarters


class ForecastEvaluator:
    """
    Utility class for evaluating forecast accuracy.
    """

    @staticmethod
    def calculate_accuracy(actual: List[float], predicted: List[float]) -> Dict[str, float]:
        """
        Calculate various accuracy metrics.

        Args:
            actual: Actual values
            predicted: Predicted values

        Returns:
            Dictionary with accuracy metrics
        """
        if len(actual) != len(predicted):
            raise ValueError("Actual and predicted must have same length")

        if len(actual) == 0:
            return {'mae': 0, 'rmse': 0, 'mape': 0, 'bias': 0, 'r2': 0}

        # Mean Absolute Error (MAE)
        mae = statistics.mean([abs(actual[i] - predicted[i]) for i in range(len(actual))])

        # Root Mean Square Error (RMSE)
        mse = statistics.mean([(actual[i] - predicted[i]) ** 2 for i in range(len(actual))])
        rmse = math.sqrt(mse)

        # Mean Absolute Percentage Error (MAPE)
        non_zero_actuals = [i for i in range(len(actual)) if actual[i] != 0]
        if non_zero_actuals:
            mape = statistics.mean([abs((actual[i] - predicted[i]) / actual[i]) * 100
                                  for i in non_zero_actuals])
        else:
            mape = 0

        # Mean Bias Error (MBE)
        bias = statistics.mean([predicted[i] - actual[i] for i in range(len(actual))])

        # R-squared
        actual_mean = statistics.mean(actual)
        ss_tot = sum((actual[i] - actual_mean) ** 2 for i in range(len(actual)))
        ss_res = sum((actual[i] - predicted[i]) ** 2 for i in range(len(actual)))
        r2 = 1 - (ss_res / ss_tot) if ss_tot != 0 else 0

        return {
            'mae': round(mae, 2),
            'rmse': round(rmse, 2),
            'mape': round(mape, 2),
            'bias': round(bias, 2),
            'r2': round(r2, 4)
        }

    @staticmethod
    def calculate_confidence_intervals(predictions: List[float],
                                      residuals: List[float],
                                      confidence_level: float = 0.95) -> Tuple[List[float], List[float]]:
        """
        Calculate confidence intervals for predictions.

        Args:
            predictions: Forecast values
            residuals: Forecast errors
            confidence_level: Confidence level (0.95 for 95%)

        Returns:
            Tuple of (lower_bounds, upper_bounds)
        """
        if len(residuals) == 0:
            return predictions.copy(), predictions.copy()

        # Calculate standard deviation of residuals
        residual_std = statistics.stdev(residuals) if len(residuals) > 1 else 0

        # Z-score for confidence level
        z_score = 1.96 if confidence_level == 0.95 else 1.28  # Approximate

        lower_bounds = []
        upper_bounds = []

        for pred in predictions:
            margin = z_score * residual_std
            lower_bounds.append(pred - margin)
            upper_bounds.append(pred + margin)

        return lower_bounds, upper_bounds

    @staticmethod
    def evaluate_by_horizon(actual: Dict[int, List[float]],
                           predicted: Dict[int, List[float]]) -> Dict[int, Dict[str, float]]:
        """
        Evaluate forecast accuracy by forecast horizon.

        Args:
            actual: Dictionary mapping horizon days to actual values
            predicted: Dictionary mapping horizon days to predicted values

        Returns:
            Dictionary mapping horizon to accuracy metrics
        """
        results = {}

        for horizon in actual.keys():
            if horizon in predicted and actual[horizon] and predicted[horizon]:
                results[horizon] = ForecastEvaluator.calculate_accuracy(
                    actual[horizon], predicted[horizon]
                )

        return results


class TrendAnalyzer:
    """
    Utility class for analyzing trends in time series data.
    """

    @staticmethod
    def calculate_linear_trend(data: List[float]) -> Tuple[float, float]:
        """
        Calculate linear trend using least squares.

        Args:
            data: Time series data

        Returns:
            Tuple of (slope, intercept)
        """
        if len(data) < 2:
            return 0, data[0] if data else 0

        n = len(data)
        x = list(range(n))

        # Calculate means
        x_mean = statistics.mean(x)
        y_mean = statistics.mean(data)

        # Calculate slope and intercept
        numerator = sum((x[i] - x_mean) * (data[i] - y_mean) for i in range(n))
        denominator = sum((x[i] - x_mean) ** 2 for i in range(n))

        slope = numerator / denominator if denominator != 0 else 0
        intercept = y_mean - slope * x_mean

        return slope, intercept

    @staticmethod
    def detect_trend_direction(slope: float, threshold: float = 0.01) -> str:
        """
        Detect trend direction based on slope.

        Args:
            slope: Calculated slope
            threshold: Minimum slope magnitude to detect trend

        Returns:
            'increasing', 'decreasing', or 'stable'
        """
        if slope > threshold:
            return 'increasing'
        elif slope < -threshold:
            return 'decreasing'
        else:
            return 'stable'

    @staticmethod
    def project_trend(slope: float, intercept: float, periods: int) -> List[float]:
        """
        Project trend for future periods.

        Args:
            slope: Calculated slope
            intercept: Calculated intercept
            periods: Number of periods to project

        Returns:
            List of projected values
        """
        projections = []
        start_point = intercept  # Assuming we start from period 0

        for i in range(periods):
            projected = slope * i + start_point
            projections.append(projected)

        return projections


class ScenarioGenerator:
    """
    Utility class for generating forecast scenarios.
    """

    @staticmethod
    def generate_scenarios(base_forecast: float,
                          historical_std: float,
                          scenarios: List[str] = None) -> Dict[str, float]:
        """
        Generate forecast scenarios from base forecast.

        Args:
            base_forecast: Base forecast value
            historical_std: Historical standard deviation
            scenarios: List of scenario names

        Returns:
            Dictionary mapping scenario to value
        """
        if scenarios is None:
            scenarios = ['conservative', 'most_likely', 'optimistic']

        results = {}

        if 'conservative' in scenarios:
            # Conservative: 10th percentile (approximately -1.28 standard deviations)
            results['conservative'] = base_forecast - (historical_std * 1.28)

        if 'most_likely' in scenarios:
            # Most likely: base forecast
            results['most_likely'] = base_forecast

        if 'optimistic' in scenarios:
            # Optimistic: 90th percentile (approximately +1.28 standard deviations)
            results['optimistic'] = base_forecast + (historical_std * 1.28)

        # Additional scenarios
        if 'pessimistic' in scenarios:
            # Pessimistic: 5th percentile (approximately -1.64 standard deviations)
            results['pessimistic'] = base_forecast - (historical_std * 1.64)

        if 'best_case' in scenarios:
            # Best case: 95th percentile (approximately +1.64 standard deviations)
            results['best_case'] = base_forecast + (historical_std * 1.64)

        return results

    @staticmethod
    def calculate_probability(value: float, scenarios: Dict[str, float]) -> float:
        """
        Calculate probability of achieving a target value based on scenarios.

        Args:
            value: Target value
            scenarios: Dictionary of scenarios

        Returns:
            Probability (0-1) of achieving the target
        """
        if not scenarios:
            return 0.5  # Default probability

        scenario_values = list(scenarios.values())
        scenario_values.sort()

        # Simple probability estimation based on scenario distribution
        if value <= scenario_values[0]:
            return 0.1  # Below conservative
        elif value >= scenario_values[-1]:
            return 0.9  # Above optimistic
        else:
            # Linear interpolation between scenarios
            n = len(scenario_values)
            for i in range(n - 1):
                if scenario_values[i] <= value <= scenario_values[i + 1]:
                    # Linear interpolation
                    position = (value - scenario_values[i]) / (scenario_values[i + 1] - scenario_values[i])
                    probability = (i + position) / (n - 1)
                    return round(probability, 2)

            return 0.5  # Fallback


class ForecastFormatter:
    """
    Utility class for formatting forecast data for display.
    """

    @staticmethod
    def format_forecast_report(forecast_data: Dict) -> str:
        """
        Format forecast data as a readable report.

        Args:
            forecast_data: Dictionary containing forecast metrics

        Returns:
            Formatted report string
        """
        lines = []

        # Header
        lines.append("=" * 70)
        lines.append("PRODUCTION FORECAST REPORT")
        lines.append("=" * 70)
        lines.append("")

        # Forecast summary
        if 'forecast' in forecast_data:
            forecast = forecast_data['forecast']
            lines.append("FORECAST SUMMARY:")
            lines.append(f"  Period: {forecast.get('period', 'N/A')}")
            lines.append(f"  Forecast Type: {forecast.get('type', 'N/A').upper()}")
            lines.append(f"  Granularity: {forecast.get('granularity', 'N/A')}")
            lines.append("")

        # Forecast values
        if 'values' in forecast_data:
            lines.append("FORECAST VALUES:")
            for key, value in forecast_data['values'].items():
                lines.append(f"  {key.replace('_', ' ').title()}: {value:,.2f} kg")
            lines.append("")

        # Confidence intervals
        if 'confidence_intervals' in forecast_data:
            lines.append("CONFIDENCE INTERVALS:")
            for level, bounds in forecast_data['confidence_intervals'].items():
                lines.append(f"  {level}% Confidence:")
                lines.append(f"    Lower: {bounds['lower']:,.2f} kg")
                lines.append(f"    Upper: {bounds['upper']:,.2f} kg")
            lines.append("")

        # Scenarios
        if 'scenarios' in forecast_data:
            lines.append("SCENARIOS:")
            for scenario, value in forecast_data['scenarios'].items():
                lines.append(f"  {scenario.replace('_', ' ').title()}: {value:,.2f} kg")
            lines.append("")

        # Model information
        if 'model' in forecast_data:
            lines.append("MODEL INFORMATION:")
            lines.append(f"  Model: {forecast_data['model'].get('name', 'N/A')}")
            lines.append(f"  Version: {forecast_data['model'].get('version', 'N/A')}")
            lines.append(f"  Training Period: {forecast_data['model'].get('training_period', 'N/A')}")
            lines.append("")

        lines.append("=" * 70)

        return "\n".join(lines)

    @staticmethod
    def format_accuracy_report(accuracy_data: Dict) -> str:
        """
        Format accuracy metrics as a readable report.

        Args:
            accuracy_data: Dictionary containing accuracy metrics

        Returns:
            Formatted report string
        """
        lines = []

        lines.append("=" * 70)
        lines.append("FORECAST ACCURACY REPORT")
        lines.append("=" * 70)
        lines.append("")

        # Overall accuracy
        if 'overall' in accuracy_data:
            lines.append("OVERALL ACCURACY:")
            for metric, value in accuracy_data['overall'].items():
                unit = '%' if metric in ['mape', 'accuracy'] else ''
                lines.append(f"  {metric.upper()}: {value}{unit}")
            lines.append("")

        # Accuracy by horizon
        if 'by_horizon' in accuracy_data:
            lines.append("ACCURACY BY FORECAST HORIZON:")
            for horizon, metrics in accuracy_data['by_horizon'].items():
                lines.append(f"  {horizon}-day forecast:")
                for metric, value in metrics.items():
                    unit = '%' if metric in ['mape', 'accuracy'] else ''
                    lines.append(f"    {metric.upper()}: {value}{unit}")
            lines.append("")

        lines.append("=" * 70)

        return "\n".join(lines)
