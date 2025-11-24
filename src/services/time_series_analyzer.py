"""
Time Series Analyzer - Task 5
Palm Plantation Intelligence System

This module provides time series analysis capabilities for production forecasting,
including ARIMA modeling, seasonal decomposition, and trend analysis.
"""

from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
import statistics
from sqlalchemy.orm import Session
from sqlalchemy import and_, func, desc, asc

from models.yield_efficiency import YieldEfficiency
from models.forecast_models import ProductionForecast, SeasonalPattern
from tools.forecasting_tools import (
    TimeSeriesDecomposer,
    SeasonalAdjuster,
    ForecastEvaluator,
    TrendAnalyzer,
    ScenarioGenerator
)


class TimeSeriesAnalyzer:
    """
    Service class for time series analysis and forecasting.

    Provides comprehensive time series analysis capabilities including:
    - ARIMA-style forecasting
    - Seasonal pattern detection
    - Trend analysis
    - Historical data integration
    """

    def __init__(self, db: Session):
        """Initialize with database session."""
        self.db = db

    def get_historical_data(self,
                           forecast_type: str,
                           estate_id: Optional[int] = None,
                           months_back: int = 24) -> List[Dict]:
        """
        Retrieve historical production data for forecasting.

        Args:
            forecast_type: Type of forecast ('tbs', 'cpo', 'pk')
            estate_id: Optional estate ID filter
            months_back: Number of months of historical data to retrieve

        Returns:
            List of dictionaries with historical data
        """
        try:
            # Calculate date threshold
            end_date = datetime.now()
            start_date = end_date - timedelta(days=months_back * 30)

            # Build query based on forecast type
            if forecast_type.lower() == 'tbs':
                query = self.db.query(YieldEfficiency).filter(
                    YieldEfficiency.production_date >= start_date,
                    YieldEfficiency.production_date <= end_date
                )
            else:
                # For CPO/PK, we need to sum production values
                query = self.db.query(YieldEfficiency).filter(
                    YieldEfficiency.production_date >= start_date,
                    YieldEfficiency.production_date <= end_date
                )

            if estate_id:
                query = query.filter(YieldEfficiency.estate_id == estate_id)

            # Execute query and process results
            results = query.order_by(asc(YieldEfficiency.production_date)).all()

            # Aggregate data by month
            monthly_data = self._aggregate_monthly_data(results, forecast_type)

            return monthly_data

        except Exception as e:
            print(f"Error retrieving historical data: {e}")
            return []

    def _aggregate_monthly_data(self, data: List[YieldEfficiency], forecast_type: str) -> List[Dict]:
        """Aggregate daily data into monthly buckets."""
        monthly_buckets = {}

        for record in data:
            month_key = record.production_date.strftime('%Y-%m')

            if month_key not in monthly_buckets:
                monthly_buckets[month_key] = {
                    'period': month_key,
                    'total_tbs': 0,
                    'total_cpo': 0,
                    'total_pk': 0,
                    'count': 0
                }

            monthly_buckets[month_key]['total_tbs'] += record.ffb_process or 0
            monthly_buckets[month_key]['total_cpo'] += record.cpo_produce or 0
            monthly_buckets[month_key]['total_pk'] += record.pk_produce or 0
            monthly_buckets[month_key]['count'] += 1

        # Convert to list and calculate yields
        result = []
        for month_key in sorted(monthly_buckets.keys()):
            bucket = monthly_buckets[month_key]
            tbs = bucket['total_tbs']

            if forecast_type.lower() == 'tbs':
                value = tbs
            elif forecast_type.lower() == 'cpo':
                value = bucket['total_cpo']
            elif forecast_type.lower() == 'pk':
                value = bucket['total_pk']
            else:
                value = tbs

            result.append({
                'period': month_key,
                'date': datetime.strptime(month_key, '%Y-%m'),
                'value': value,
                'tbs': tbs,
                'cpo': bucket['total_cpo'],
                'pk': bucket['total_pk']
            })

        return result

    def detect_seasonal_patterns(self,
                                forecast_type: str,
                                estate_id: Optional[int] = None) -> Dict:
        """
        Detect seasonal patterns in historical data.

        Args:
            forecast_type: Type of forecast ('tbs', 'cpo', 'pk')
            estate_id: Optional estate ID filter

        Returns:
            Dictionary with seasonal pattern information
        """
        try:
            # Get 24 months of historical data
            historical_data = self.get_historical_data(forecast_type, estate_id, 24)

            if len(historical_data) < 12:
                return {
                    'status': 'insufficient_data',
                    'message': 'Need at least 12 months of data for seasonal analysis',
                    'pattern': None
                }

            # Extract values for analysis
            values = [item['value'] for item in historical_data]

            # Decompose time series
            decomposition = TimeSeriesDecomposer.decompose(values, period=12)

            # Analyze seasonal component
            seasonal = decomposition['seasonal']
            monthly_factors = {}

            for i, factor in enumerate(seasonal):
                month = (i % 12) + 1
                monthly_factors[month] = factor

            # Find peak and trough months
            max_factor = max(monthly_factors.values())
            min_factor = min(monthly_factors.values())

            peak_months = [month for month, factor in monthly_factors.items() if factor == max_factor]
            trough_months = [month for month, factor in monthly_factors.items() if factor == min_factor]

            # Calculate pattern strength
            variance = statistics.variance(monthly_factors.values())
            pattern_strength = min(100, variance * 100)

            return {
                'status': 'success',
                'pattern': {
                    'forecast_type': forecast_type,
                    'monthly_factors': monthly_factors,
                    'peak_months': peak_months,
                    'trough_months': trough_months,
                    'peak_factor': max_factor,
                    'trough_factor': min_factor,
                    'amplitude': max_factor - min_factor,
                    'pattern_strength': pattern_strength,
                    'data_points': len(values)
                }
            }

        except Exception as e:
            return {
                'status': 'error',
                'message': str(e),
                'pattern': None
            }

    def analyze_trend(self,
                     forecast_type: str,
                     estate_id: Optional[int] = None,
                     months_back: int = 24) -> Dict:
        """
        Analyze trend in historical production data.

        Args:
            forecast_type: Type of forecast ('tbs', 'cpo', 'pk')
            estate_id: Optional estate ID filter
            months_back: Number of months to analyze

        Returns:
            Dictionary with trend analysis results
        """
        try:
            # Get historical data
            historical_data = self.get_historical_data(forecast_type, estate_id, months_back)

            if len(historical_data) < 6:
                return {
                    'status': 'insufficient_data',
                    'message': 'Need at least 6 months of data for trend analysis',
                    'trend': None
                }

            values = [item['value'] for item in historical_data]

            # Calculate linear trend
            slope, intercept = TrendAnalyzer.calculate_linear_trend(values)

            # Detect trend direction
            direction = TrendAnalyzer.detect_trend_direction(slope)

            # Calculate trend strength
            values_mean = statistics.mean(values)
            if values_mean != 0:
                trend_strength = abs(slope / values_mean) * 100
            else:
                trend_strength = 0

            # Calculate moving averages
            ma_3 = self._calculate_moving_average(values, 3)
            ma_6 = self._calculate_moving_average(values, 6)
            ma_12 = self._calculate_moving_average(values, 12) if len(values) >= 12 else []

            return {
                'status': 'success',
                'trend': {
                    'slope': slope,
                    'intercept': intercept,
                    'direction': direction,
                    'trend_strength': trend_strength,
                    'recent_value': values[-1] if values else 0,
                    'average_value': values_mean,
                    'moving_averages': {
                        '3_month': ma_3[-1] if ma_3 else None,
                        '6_month': ma_6[-1] if ma_6 else None,
                        '12_month': ma_12[-1] if ma_12 else None
                    },
                    'period_analyzed': len(values)
                }
            }

        except Exception as e:
            return {
                'status': 'error',
                'message': str(e),
                'trend': None
            }

    def _calculate_moving_average(self, values: List[float], window: int) -> List[float]:
        """Calculate moving average with given window."""
        if len(values) < window:
            return values

        result = []
        for i in range(window - 1, len(values)):
            avg = statistics.mean(values[i - window + 1:i + 1])
            result.append(avg)

        return result

    def generate_forecast(self,
                         forecast_type: str,
                         periods: int = 12,
                         estate_id: Optional[int] = None,
                         include_seasonal: bool = True,
                         include_trend: bool = True) -> Dict:
        """
        Generate production forecast for specified periods.

        Args:
            forecast_type: Type of forecast ('tbs', 'cpo', 'pk')
            periods: Number of periods to forecast (months)
            estate_id: Optional estate ID filter
            include_seasonal: Whether to include seasonal adjustment
            include_trend: Whether to include trend component

        Returns:
            Dictionary with forecast values and metadata
        """
        try:
            # Get historical data (36 months for better trend estimation)
            historical_data = self.get_historical_data(forecast_type, estate_id, 36)

            if len(historical_data) < 12:
                return {
                    'status': 'insufficient_data',
                    'message': 'Need at least 12 months of historical data for forecasting',
                    'forecast': None
                }

            values = [item['value'] for item in historical_data]

            # Get seasonal pattern
            seasonal_pattern = None
            if include_seasonal:
                pattern_result = self.detect_seasonal_patterns(forecast_type, estate_id)
                if pattern_result['status'] == 'success':
                    seasonal_pattern = pattern_result['pattern']

            # Get trend analysis
            trend_info = None
            slope = 0
            intercept = statistics.mean(values) if values else 0

            if include_trend:
                trend_result = self.analyze_trend(forecast_type, estate_id, 36)
                if trend_result['status'] == 'success':
                    trend_info = trend_result['trend']
                    slope = trend_info['slope']
                    intercept = trend_info['intercept']

            # Generate base forecast using linear projection
            base_forecast = self._generate_linear_forecast(
                values, slope, intercept, periods
            )

            # Apply seasonal adjustment
            if seasonal_pattern and include_seasonal:
                base_forecast = self._apply_seasonal_adjustment(
                    base_forecast, seasonal_pattern['monthly_factors']
                )

            # Calculate confidence intervals
            residuals = self._calculate_residuals(values, base_forecast[:len(values)])
            residual_std = statistics.stdev(residuals) if len(residuals) > 1 else 0

            lower_80, upper_80 = ForecastEvaluator.calculate_confidence_intervals(
                base_forecast, residuals, confidence_level=0.8
            )
            lower_95, upper_95 = ForecastEvaluator.calculate_confidence_intervals(
                base_forecast, residuals, confidence_level=0.95
            )

            # Generate scenarios
            scenarios = ScenarioGenerator.generate_scenarios(
                base_forecast[-1], residual_std
            ) if residual_std > 0 else {
                'conservative': base_forecast[-1],
                'most_likely': base_forecast[-1],
                'optimistic': base_forecast[-1]
            }

            return {
                'status': 'success',
                'forecast': {
                    'type': forecast_type,
                    'periods': periods,
                    'estate_id': estate_id,
                    'granularity': 'monthly',
                    'base_forecast': base_forecast,
                    'confidence_intervals': {
                        '80': {
                            'lower': lower_80,
                            'upper': upper_80
                        },
                        '95': {
                            'lower': lower_95,
                            'upper': upper_95
                        }
                    },
                    'scenarios': scenarios,
                    'metadata': {
                        'historical_periods': len(values),
                        'seasonal_adjustment': include_seasonal,
                        'trend_adjustment': include_trend,
                        'residual_std': residual_std
                    }
                },
                'seasonal_pattern': seasonal_pattern,
                'trend_analysis': trend_info
            }

        except Exception as e:
            return {
                'status': 'error',
                'message': str(e),
                'forecast': None
            }

    def _generate_linear_forecast(self,
                                 historical_values: List[float],
                                 slope: float,
                                 intercept: float,
                                 periods: int) -> List[float]:
        """Generate linear forecast."""
        forecast = []
        start_point = len(historical_values)

        for i in range(periods):
            projected = slope * (start_point + i) + intercept
            forecast.append(max(0, projected))  # Ensure non-negative

        return forecast

    def _apply_seasonal_adjustment(self,
                                  forecast: List[float],
                                  monthly_factors: Dict[int, float]) -> List[float]:
        """Apply seasonal adjustment to forecast."""
        adjusted = []
        for i, value in enumerate(forecast):
            month = (i % 12) + 1
            factor = monthly_factors.get(month, 1.0)
            adjusted.append(value * factor)

        return adjusted

    def _calculate_residuals(self,
                            actual: List[float],
                            predicted: List[float]) -> List[float]:
        """Calculate residuals between actual and predicted values."""
        if len(actual) != len(predicted):
            return []

        residuals = []
        for i in range(len(actual)):
            residuals.append(actual[i] - predicted[i])

        return residuals

    def evaluate_forecast_accuracy(self,
                                  forecast_id: int,
                                  actual_value: float) -> Dict:
        """
        Evaluate accuracy of a specific forecast.

        Args:
            forecast_id: ID of the forecast to evaluate
            actual_value: Actual value that occurred

        Returns:
            Dictionary with accuracy metrics
        """
        try:
            # Retrieve forecast from database
            forecast = self.db.query(ProductionForecast).filter(
                ProductionForecast.id == forecast_id
            ).first()

            if not forecast:
                return {
                    'status': 'error',
                    'message': f'Forecast with ID {forecast_id} not found',
                    'accuracy': None
                }

            # Calculate accuracy metrics
            predicted = forecast.forecasted_value

            metrics = ForecastEvaluator.calculate_accuracy([actual_value], [predicted])

            # Update forecast record
            forecast.update_accuracy(actual_value)

            # Calculate additional metrics
            error_percentage = abs((actual_value - predicted) / actual_value * 100) if actual_value > 0 else 0
            bias = (predicted - actual_value) / actual_value * 100 if actual_value > 0 else 0

            self.db.commit()

            return {
                'status': 'success',
                'accuracy': {
                    'forecast_id': forecast_id,
                    'predicted': predicted,
                    'actual': actual_value,
                    'error': abs(actual_value - predicted),
                    'error_percentage': round(error_percentage, 2),
                    'bias_percentage': round(bias, 2),
                    'metrics': metrics,
                    'evaluation_date': datetime.now().isoformat()
                }
            }

        except Exception as e:
            self.db.rollback()
            return {
                'status': 'error',
                'message': str(e),
                'accuracy': None
            }

    def get_forecast_summary(self,
                            forecast_type: str,
                            estate_id: Optional[int] = None) -> Dict:
        """
        Get comprehensive forecast summary for a forecast type.

        Args:
            forecast_type: Type of forecast ('tbs', 'cpo', 'pk')
            estate_id: Optional estate ID filter

        Returns:
            Dictionary with comprehensive forecast summary
        """
        try:
            # Get historical data summary
            historical_data = self.get_historical_data(forecast_type, estate_id, 24)

            # Get seasonal pattern
            seasonal_result = self.detect_seasonal_patterns(forecast_type, estate_id)

            # Get trend analysis
            trend_result = self.analyze_trend(forecast_type, estate_id, 24)

            # Generate 12-month forecast
            forecast_result = self.generate_forecast(forecast_type, 12, estate_id)

            # Calculate summary statistics
            if historical_data:
                values = [item['value'] for item in historical_data]
                summary_stats = {
                    'average': statistics.mean(values),
                    'median': statistics.median(values),
                    'min': min(values),
                    'max': max(values),
                    'std_dev': statistics.stdev(values) if len(values) > 1 else 0
                }
            else:
                summary_stats = {
                    'average': 0, 'median': 0, 'min': 0, 'max': 0, 'std_dev': 0
                }

            return {
                'status': 'success',
                'summary': {
                    'forecast_type': forecast_type,
                    'estate_id': estate_id,
                    'historical_periods': len(historical_data),
                    'summary_statistics': summary_stats,
                    'seasonal_pattern': seasonal_result.get('pattern'),
                    'trend_analysis': trend_result.get('trend'),
                    'forecast': forecast_result.get('forecast')
                }
            }

        except Exception as e:
            return {
                'status': 'error',
                'message': str(e),
                'summary': None
            }

    def save_forecast_to_db(self,
                           forecast_data: Dict,
                           estate_id: int,
                           forecast_type: str) -> Optional[int]:
        """
        Save forecast to database.

        Args:
            forecast_data: Forecast data dictionary
            estate_id: Estate ID
            forecast_type: Type of forecast ('tbs', 'cpo', 'pk')

        Returns:
            ID of saved forecast or None if error
        """
        try:
            forecast = ProductionForecast(
                forecast_date=datetime.now(),
                forecast_period_start=datetime.now(),
                forecast_period_end=datetime.now() + timedelta(days=365),
                estate_id=estate_id,
                forecast_type=forecast_type,
                forecast_granularity='monthly',
                forecasted_value=forecast_data.get('base_forecast', [0])[-1],
                lower_bound_80=forecast_data.get('confidence_intervals', {}).get('80', {}).get('lower', [0])[-1],
                upper_bound_80=forecast_data.get('confidence_intervals', {}).get('80', {}).get('upper', [0])[-1],
                lower_bound_95=forecast_data.get('confidence_intervals', {}).get('95', {}).get('lower', [0])[-1],
                upper_bound_95=forecast_data.get('confidence_intervals', {}).get('95', {}).get('upper', [0])[-1],
                conservative_value=forecast_data.get('scenarios', {}).get('conservative'),
                optimistic_value=forecast_data.get('scenarios', {}).get('optimistic'),
                most_likely_value=forecast_data.get('scenarios', {}).get('most_likely'),
                model_name='TimeSeriesAnalyzer',
                model_version='1.0',
                training_data_start=datetime.now() - timedelta(days=1095),
                training_data_end=datetime.now(),
                has_seasonal_adjustment=True
            )

            self.db.add(forecast)
            self.db.commit()
            self.db.refresh(forecast)

            return forecast.id

        except Exception as e:
            self.db.rollback()
            print(f"Error saving forecast to database: {e}")
            return None
