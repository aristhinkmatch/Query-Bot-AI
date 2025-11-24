"""
Weather Analyzer - Task 6
Palm Plantation Intelligence System

This module provides weather data analysis capabilities for integration
with production forecasting and irrigation management.
"""

from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
import statistics
from sqlalchemy.orm import Session
from sqlalchemy import and_, func, desc, asc

from models.yield_efficiency import YieldEfficiency
from tools.weather_tools import (
    WeatherDataProcessor,
    EvapotranspirationCalculator,
    ClassificationAnalyzer,
    WeatherFormatter
)


class WeatherAnalyzer:
    """
    Service class for weather data analysis and integration.

    Provides capabilities for:
    - Weather data processing and validation
    - Evapotranspiration calculations
    - Weather impact assessment
    - Weather pattern analysis
    - Integration with production data
    """

    def __init__(self, db: Session):
        """Initialize with database session."""
        self.db = db

    def get_weather_summary(self,
                           estate_id: Optional[int] = None,
                           days_back: int = 7) -> Dict:
        """
        Get comprehensive weather summary.

        Args:
            estate_id: Optional estate ID filter
            days_back: Number of days of historical weather to analyze

        Returns:
            Dictionary with weather summary and analysis
        """
        try:
            # Get historical weather data (simulated for this implementation)
            weather_data = self._get_historical_weather_data(estate_id, days_back)

            if not weather_data:
                return {
                    'status': 'error',
                    'message': 'No weather data available',
                    'summary': None
                }

            # Calculate summary statistics
            summary_stats = self._calculate_weather_summary_stats(weather_data)

            # Analyze weather patterns
            patterns = self._analyze_weather_patterns(weather_data)

            # Assess weather severity
            severity_assessment = self._assess_weather_severity(weather_data)

            # Calculate evapotranspiration
            eto_data = self._calculate_evapotranspiration_data(weather_data)

            # Compile comprehensive summary
            summary = {
                'weather_data': weather_data,
                'summary_statistics': summary_stats,
                'patterns': patterns,
                'severity_assessment': severity_assessment,
                'evapotranspiration': eto_data,
                'metadata': {
                    'estate_id': estate_id,
                    'period_analyzed': days_back,
                    'generated_at': datetime.now().isoformat()
                }
            }

            return {
                'status': 'success',
                'summary': summary
            }

        except Exception as e:
            return {
                'status': 'error',
                'message': str(e),
                'summary': None
            }

    def _get_historical_weather_data(self,
                                    estate_id: Optional[int],
                                    days_back: int) -> List[Dict]:
        """
        Retrieve historical weather data (simulated).

        In production, this would integrate with weather APIs.
        """
        try:
            # Simulated weather data generation
            # In production, this would query weather API or database

            weather_data = []
            end_date = datetime.now()

            for i in range(days_back):
                date = end_date - timedelta(days=i)

                # Generate simulated weather data with realistic variations
                base_temp = 28 + 5 * statistics.sin(i * 0.1)  # Temperature variation
                temp_variation = statistics.randint(-3, 3)
                temperature = base_temp + temp_variation

                # Simulate rainfall patterns (more rain in certain months)
                rainfall = max(0, statistics.normalvariate(8, 15))

                # Simulate humidity (negatively correlated with rainfall)
                base_humidity = 70 - (rainfall * 0.8)
                humidity = max(30, min(95, base_humidity + statistics.randint(-10, 10)))

                # Simulate wind speed
                wind_speed = max(0, statistics.normalvariate(3, 2))

                # Simulate solar radiation
                solar_radiation = max(15, 25 - (rainfall * 0.3) + statistics.randint(-5, 5))

                weather_data.append({
                    'date': date,
                    'temperature': round(temperature, 1),
                    'rainfall': round(rainfall, 2),
                    'humidity': round(humidity, 1),
                    'wind_speed': round(wind_speed, 1),
                    'solar_radiation': round(solar_radiation, 1),
                    'et0': 0  # Will be calculated separately
                })

            return list(reversed(weather_data))  # Return in chronological order

        except Exception as e:
            print(f"Error generating weather data: {e}")
            return []

    def _calculate_weather_summary_stats(self, weather_data: List[Dict]) -> Dict:
        """Calculate summary statistics for weather data."""
        try:
            if not weather_data:
                return {}

            temperatures = [d['temperature'] for d in weather_data]
            rainfalls = [d['rainfall'] for d in weather_data]
            humidities = [d['humidity'] for d in weather_data]
            wind_speeds = [d['wind_speed'] for d in weather_data]

            return {
                'temperature': {
                    'average': round(statistics.mean(temperatures), 2),
                    'min': round(min(temperatures), 2),
                    'max': round(max(temperatures), 2),
                    'range': round(max(temperatures) - min(temperatures), 2)
                },
                'rainfall': {
                    'total': round(sum(rainfalls), 2),
                    'average': round(statistics.mean(rainfalls), 2),
                    'max_daily': round(max(rainfalls), 2),
                    'days_with_rain': len([r for r in rainfalls if r > 0]),
                    'days_without_rain': len([r for r in rainfalls if r == 0])
                },
                'humidity': {
                    'average': round(statistics.mean(humidities), 2),
                    'min': round(min(humidities), 2),
                    'max': round(max(humidities), 2)
                },
                'wind_speed': {
                    'average': round(statistics.mean(wind_speeds), 2),
                    'max': round(max(wind_speeds), 2)
                }
            }

        except Exception as e:
            print(f"Error calculating weather summary stats: {e}")
            return {}

    def _analyze_weather_patterns(self, weather_data: List[Dict]) -> Dict:
        """Analyze weather patterns and trends."""
        try:
            if len(weather_data) < 7:
                return {
                    'status': 'insufficient_data',
                    'message': 'Need at least 7 days for pattern analysis'
                }

            temperatures = [d['temperature'] for d in weather_data]
            rainfalls = [d['rainfall'] for d in weather_data]

            # Calculate temperature trend
            temp_trend = self._calculate_trend(temperatures)

            # Calculate rainfall pattern
            rainy_days = len([r for r in rainfalls if r > 5])
            total_rainfall = sum(rainfalls)
            rainfall_intensity = total_rainfall / len(weather_data) if weather_data else 0

            # Identify extreme weather events
            extremes = self._identify_weather_extremes(weather_data)

            return {
                'status': 'success',
                'temperature_trend': temp_trend,
                'rainfall_pattern': {
                    'rainy_days': rainy_days,
                    'total_rainfall': round(total_rainfall, 2),
                    'average_intensity': round(rainfall_intensity, 2),
                    'dry_period_days': len([r for r in rainfalls if r < 1])
                },
                'extremes': extremes
            }

        except Exception as e:
            return {
                'status': 'error',
                'message': str(e)
            }

    def _calculate_trend(self, values: List[float]) -> str:
        """Calculate trend direction."""
        if len(values) < 2:
            return 'stable'

        # Simple linear trend calculation
        n = len(values)
        x = list(range(n))

        x_mean = statistics.mean(x)
        y_mean = statistics.mean(values)

        numerator = sum((x[i] - x_mean) * (values[i] - y_mean) for i in range(n))
        denominator = sum((x[i] - x_mean) ** 2 for i in range(n))

        if denominator == 0:
            return 'stable'

        slope = numerator / denominator

        if slope > 0.5:
            return 'increasing'
        elif slope < -0.5:
            return 'decreasing'
        else:
            return 'stable'

    def _identify_weather_extremes(self, weather_data: List[Dict]) -> List[Dict]:
        """Identify extreme weather events."""
        extremes = []

        for data in weather_data:
            # Check for extreme heat
            if data['temperature'] > 38:
                extremes.append({
                    'date': data['date'].isoformat(),
                    'type': 'extreme_heat',
                    'value': data['temperature'],
                    'threshold': 38,
                    'severity': 'critical'
                })

            # Check for heavy rainfall
            if data['rainfall'] > 30:
                extremes.append({
                    'date': data['date'].isoformat(),
                    'type': 'heavy_rainfall',
                    'value': data['rainfall'],
                    'threshold': 30,
                    'severity': 'high'
                })

            # Check for drought conditions
            if data['rainfall'] == 0 and data['humidity'] < 40:
                extremes.append({
                    'date': data['date'].isoformat(),
                    'type': 'drought_conditions',
                    'humidity': data['humidity'],
                    'threshold': 40,
                    'severity': 'medium'
                })

            # Check for high wind
            if data['wind_speed'] > 15:
                extremes.append({
                    'date': data['date'].isoformat(),
                    'type': 'high_wind',
                    'value': data['wind_speed'],
                    'threshold': 15,
                    'severity': 'medium'
                })

        return extremes

    def _assess_weather_severity(self, weather_data: List[Dict]) -> Dict:
        """Assess overall weather severity."""
        try:
            if not weather_data:
                return {'status': 'no_data'}

            latest = weather_data[-1]  # Most recent data
            processor = WeatherDataProcessor()

            severity, description = processor.assess_weather_severity(
                latest['temperature'],
                latest['rainfall'],
                latest['humidity']
            )

            return {
                'status': 'success',
                'severity': severity,
                'description': description,
                'latest_conditions': {
                    'date': latest['date'].isoformat(),
                    'temperature': latest['temperature'],
                    'rainfall': latest['rainfall'],
                    'humidity': latest['humidity']
                }
            }

        except Exception as e:
            return {
                'status': 'error',
                'message': str(e)
            }

    def _calculate_evapotranspiration_data(self, weather_data: List[Dict]) -> Dict:
        """Calculate evapotranspiration metrics."""
        try:
            if not weather_data:
                return {'status': 'no_data'}

            eto_values = []
            processor = WeatherDataProcessor()

            for data in weather_data:
                eto = processor.calculate_evapotranspiration(
                    data['temperature'],
                    data['humidity'],
                    data['wind_speed'],
                    data['solar_radiation']
                )
                eto_values.append(eto)

            total_eto = sum(eto_values)
            avg_eto = statistics.mean(eto_values)

            # Estimate crop water needs (palm oil typically has Kc of 1.0-1.2)
            crop_water_need = avg_eto * 1.1  # Using Kc of 1.1

            return {
                'status': 'success',
                'daily_eto': eto_values,
                'total_eto_period': round(total_eto, 2),
                'average_daily_eto': round(avg_eto, 2),
                'estimated_crop_water_need': round(crop_water_need, 2),
                'total_crop_water_need_period': round(total_eto * 1.1, 2)
            }

        except Exception as e:
            return {
                'status': 'error',
                'message': str(e)
            }

    def get_weather_forecast_impact(self,
                                   forecast_data: List[Dict],
                                   baseline_yield: float) -> Dict:
        """
        Analyze impact of weather forecast on production.

        Args:
            forecast_data: Weather forecast data
            baseline_yield: Baseline production yield

        Returns:
            Dictionary with impact analysis
        """
        try:
            if not forecast_data:
                return {
                    'status': 'error',
                    'message': 'No forecast data provided',
                    'impact': None
                }

            impacts = []
            total_impact = 0.0

            processor = WeatherDataProcessor()

            for forecast in forecast_data:
                severity, description = processor.assess_weather_severity(
                    forecast.get('temperature', 28),
                    forecast.get('rainfall', 10),
                    forecast.get('humidity', 70)
                )

                # Calculate impact score based on severity
                impact_score = self._calculate_weather_impact_score(severity)

                impacts.append({
                    'date': forecast.get('date', ''),
                    'temperature': forecast.get('temperature', 0),
                    'rainfall': forecast.get('rainfall', 0),
                    'humidity': forecast.get('humidity', 0),
                    'severity': severity,
                    'description': description,
                    'impact_score': impact_score
                })

                total_impact += impact_score

            # Calculate average impact
            avg_impact = total_impact / len(impacts) if impacts else 0

            # Calculate impact on yield
            impact_on_yield = baseline_yield * (avg_impact / 100)
            adjusted_yield = baseline_yield + impact_on_yield

            return {
                'status': 'success',
                'impact': {
                    'baseline_yield': baseline_yield,
                    'adjusted_yield': round(adjusted_yield, 2),
                    'impact_on_yield': round(impact_on_yield, 2),
                    'impact_percentage': round(avg_impact, 2),
                    'daily_impacts': impacts,
                    'recommendations': self._generate_weather_recommendations(impacts)
                }
            }

        except Exception as e:
            return {
                'status': 'error',
                'message': str(e),
                'impact': None
            }

    def _calculate_weather_impact_score(self, severity: str) -> float:
        """Calculate weather impact score based on severity."""
        impact_scores = {
            'normal': 0.0,
            'minimal': 1.0,
            'low': 2.0,
            'medium': -2.0,
            'high': -5.0,
            'disease_risk': -3.0,
            'drought': -8.0,
            'extreme_heat': -10.0,
            'extreme_rain': -6.0
        }

        return impact_scores.get(severity.lower(), 0.0)

    def _generate_weather_recommendations(self, impacts: List[Dict]) -> List[str]:
        """Generate recommendations based on weather impacts."""
        recommendations = []

        # Check for extreme heat
        heat_days = [i for i in impacts if 'heat' in i['severity'].lower()]
        if heat_days:
            recommendations.append("Increase irrigation frequency during hot periods")
            recommendations.append("Monitor for heat stress symptoms in palms")

        # Check for heavy rainfall
        rain_days = [i for i in impacts if i['rainfall'] > 25]
        if rain_days:
            recommendations.append("Check drainage systems before heavy rain")
            recommendations.append("Reduce irrigation on rainy days")

        # Check for drought conditions
        drought_days = [i for i in impacts if 'drought' in i['severity'].lower()]
        if drought_days:
            recommendations.append("Implement drought management protocols")
            recommendations.append("Increase irrigation frequency and duration")

        # Check for disease risk
        disease_days = [i for i in impacts if 'disease' in i['severity'].lower()]
        if disease_days:
            recommendations.append("Increase monitoring for fungal diseases")
            recommendations.append("Consider preventive fungicide application")

        if not recommendations:
            recommendations.append("Weather conditions appear favorable - maintain normal operations")

        return recommendations

    def get_weather_alerts(self,
                          estate_id: Optional[int] = None,
                          alert_types: Optional[List[str]] = None) -> Dict:
        """
        Generate weather-based alerts.

        Args:
            estate_id: Optional estate ID filter
            alert_types: Types of alerts to generate

        Returns:
            Dictionary with weather alerts
        """
        try:
            # Get recent weather data
            weather_data = self._get_historical_weather_data(estate_id, 7)

            if not weather_data:
                return {
                    'status': 'error',
                    'message': 'No weather data available',
                    'alerts': []
                }

            alerts = []

            # Check for extreme heat
            if not alert_types or 'heat' in alert_types:
                heat_alerts = self._check_heat_alerts(weather_data)
                alerts.extend(heat_alerts)

            # Check for drought conditions
            if not alert_types or 'drought' in alert_types:
                drought_alerts = self._check_drought_alerts(weather_data)
                alerts.extend(drought_alerts)

            # Check for heavy rainfall/flooding
            if not alert_types or 'rain' in alert_types:
                rain_alerts = self._check_rain_alerts(weather_data)
                alerts.extend(rain_alerts)

            # Check for disease risk
            if not alert_types or 'disease' in alert_types:
                disease_alerts = self._check_disease_alerts(weather_data)
                alerts.extend(disease_alerts)

            return {
                'status': 'success',
                'alerts': alerts,
                'alert_count': len(alerts)
            }

        except Exception as e:
            return {
                'status': 'error',
                'message': str(e),
                'alerts': []
            }

    def _check_heat_alerts(self, weather_data: List[Dict]) -> List[Dict]:
        """Check for heat-related alerts."""
        alerts = []

        high_temp_days = [d for d in weather_data if d['temperature'] > 35]
        extreme_temp_days = [d for d in weather_data if d['temperature'] > 38]

        if extreme_temp_days:
            alerts.append({
                'type': 'extreme_heat',
                'severity': 'critical',
                'title': 'Extreme Heat Alert',
                'message': f'Extreme temperatures detected ({max(d["temperature"] for d in extreme_temp_days):.1f}°C). Implement immediate cooling measures.',
                'recommendations': [
                    'Increase irrigation frequency',
                    'Monitor palms for heat stress',
                    'Provide shade for workers',
                    'Adjust work schedules to avoid midday heat'
                ]
            })

        elif high_temp_days:
            alerts.append({
                'type': 'high_temperature',
                'severity': 'high',
                'title': 'High Temperature Alert',
                'message': f'High temperatures detected ({max(d["temperature"] for d in high_temp_days):.1f}°C). Monitor for heat stress.',
                'recommendations': [
                    'Increase monitoring frequency',
                    'Ensure adequate irrigation',
                    'Watch for heat stress symptoms'
                ]
            })

        return alerts

    def _check_drought_alerts(self, weather_data: List[Dict]) -> List[Dict]:
        """Check for drought conditions."""
        alerts = []

        total_rainfall = sum(d['rainfall'] for d in weather_data)
        dry_days = len([d for d in weather_data if d['rainfall'] < 1])
        avg_humidity = statistics.mean(d['humidity'] for d in weather_data)

        if total_rainfall < 5 and dry_days >= 5:
            alerts.append({
                'type': 'drought',
                'severity': 'high',
                'title': 'Drought Alert',
                'message': f'Drought conditions detected. Total rainfall: {total_rainfall:.1f}mm, Dry days: {dry_days}',
                'recommendations': [
                    'Implement drought management protocols',
                    'Increase irrigation frequency and duration',
                    'Monitor soil moisture levels',
                    'Consider water conservation measures'
                ]
            })

        return alerts

    def _check_rain_alerts(self, weather_data: List[Dict]) -> List[Dict]:
        """Check for heavy rainfall alerts."""
        alerts = []

        heavy_rain_days = [d for d in weather_data if d['rainfall'] > 30]
        extreme_rain_days = [d for d in weather_data if d['rainfall'] > 50]

        if extreme_rain_days:
            alerts.append({
                'type': 'extreme_rainfall',
                'severity': 'critical',
                'title': 'Extreme Rainfall Alert',
                'message': f'Extreme rainfall detected ({max(d["rainfall"] for d in extreme_rain_days):.1f}mm). Risk of flooding.',
                'recommendations': [
                    'Check and clear drainage systems immediately',
                    'Avoid field operations',
                    'Monitor for waterlogging',
                    'Prepare for potential flooding'
                ]
            })

        elif heavy_rain_days:
            alerts.append({
                'type': 'heavy_rainfall',
                'severity': 'medium',
                'title': 'Heavy Rainfall Alert',
                'message': f'Heavy rainfall detected ({max(d["rainfall"] for d in heavy_rain_days):.1f}mm). Monitor drainage.',
                'recommendations': [
                    'Check drainage systems',
                    'Reduce irrigation',
                    'Monitor for waterlogging'
                ]
            })

        return alerts

    def _check_disease_alerts(self, weather_data: List[Dict]) -> List[Dict]:
        """Check for disease risk alerts."""
        alerts = []

        disease_risk_days = [d for d in weather_data
                           if d['humidity'] > 85 and d['temperature'] > 28]

        if len(disease_risk_days) >= 2:
            alerts.append({
                'type': 'disease_risk',
                'severity': 'medium',
                'title': 'Disease Risk Alert',
                'message': f'High disease risk conditions detected for {len(disease_risk_days)} consecutive days.',
                'recommendations': [
                    'Increase monitoring for fungal diseases',
                    'Consider preventive fungicide application',
                    'Improve air circulation if possible',
                    'Remove infected material promptly'
                ]
            })

        return alerts

    def correlate_weather_with_yield(self,
                                    forecast_type: str = 'tbs',
                                    estate_id: Optional[int] = None,
                                    months_back: int = 12) -> Dict:
        """
        Analyze correlation between weather and yield.

        Args:
            forecast_type: Type of forecast ('tbs', 'cpo', 'pk')
            estate_id: Optional estate ID filter
            months_back: Number of months to analyze

        Returns:
            Dictionary with correlation analysis
        """
        try:
            # Get yield data
            end_date = datetime.now()
            start_date = end_date - timedelta(days=months_back * 30)

            query = self.db.query(YieldEfficiency).filter(
                YieldEfficiency.production_date >= start_date,
                YieldEfficiency.production_date <= end_date
            )

            if estate_id:
                query = query.filter(YieldEfficiency.estate_id == estate_id)

            yield_results = query.order_by(asc(YieldEfficiency.production_date)).all()

            if len(yield_results) < 3:
                return {
                    'status': 'insufficient_data',
                    'message': 'Need at least 3 months of data for correlation analysis',
                    'correlation': None
                }

            # Get weather data for same period
            weather_data = self._get_historical_weather_data(estate_id, months_back * 30)

            # Extract yield values based on forecast type
            if forecast_type.lower() == 'tbs':
                yield_values = [r.ffb_process or 0 for r in yield_results]
            elif forecast_type.lower() == 'cpo':
                yield_values = [r.cpo_produce or 0 for r in yield_results]
            elif forecast_type.lower() == 'pk':
                yield_values = [r.pk_produce or 0 for r in yield_results]
            else:
                yield_values = [r.ffb_process or 0 for r in yield_results]

            # Calculate correlations with weather metrics
            correlations = self._calculate_weather_yield_correlations(
                weather_data, yield_values
            )

            # Find optimal lags
            lags = self._find_optimal_lags(weather_data, yield_values)

            return {
                'status': 'success',
                'correlation': {
                    'forecast_type': forecast_type,
                    'period_analyzed': months_back,
                    'data_points': len(yield_values),
                    'correlations': correlations,
                    'optimal_lags': lags,
                    'insights': self._generate_correlation_insights(correlations, lags)
                }
            }

        except Exception as e:
            return {
                'status': 'error',
                'message': str(e),
                'correlation': None
            }

    def _calculate_weather_yield_correlations(self,
                                             weather_data: List[Dict],
                                             yield_values: List[float]) -> Dict:
        """Calculate correlations between weather metrics and yield."""
        try:
            from tools.weather_tools import CorrelationAnalyzer

            if len(weather_data) != len(yield_values):
                # Aggregate weather data to match yield periods
                weather_data = self._aggregate_weather_to_monthly(weather_data)

            # Extract weather metrics
            temperatures = [d['temperature'] for d in weather_data]
            rainfalls = [d['rainfall'] for d in weather_data]
            humidities = [d['humidity'] for d in weather_data]
            wind_speeds = [d['wind_speed'] for d in weather_data]

            # Calculate correlations
            analyzer = CorrelationAnalyzer()

            correlations = {
                'temperature': analyzer.calculate_weather_yield_correlation(
                    temperatures, yield_values
                ),
                'rainfall': analyzer.calculate_weather_yield_correlation(
                    rainfalls, yield_values
                ),
                'humidity': analyzer.calculate_weather_yield_correlation(
                    humidities, yield_values
                ),
                'wind_speed': analyzer.calculate_weather_yield_correlation(
                    wind_speeds, yield_values
                )
            }

            return correlations

        except Exception as e:
            print(f"Error calculating correlations: {e}")
            return {}

    def _aggregate_weather_to_monthly(self, weather_data: List[Dict]) -> List[Dict]:
        """Aggregate daily weather data to monthly."""
        # This is a simplified implementation
        # In production, would properly aggregate by calendar month
        monthly_buckets = {}

        for data in weather_data:
            month_key = data['date'].strftime('%Y-%m')

            if month_key not in monthly_buckets:
                monthly_buckets[month_key] = {
                    'date': data['date'],
                    'temperatures': [],
                    'rainfalls': [],
                    'humidities': [],
                    'wind_speeds': []
                }

            monthly_buckets[month_key]['temperatures'].append(data['temperature'])
            monthly_buckets[month_key]['rainfalls'].append(data['rainfall'])
            monthly_buckets[month_key]['humidities'].append(data['humidity'])
            monthly_buckets[month_key]['wind_speeds'].append(data['wind_speed'])

        # Calculate monthly averages
        aggregated = []
        for month_key in sorted(monthly_buckets.keys()):
            bucket = monthly_buckets[month_key]
            aggregated.append({
                'date': bucket['date'],
                'temperature': statistics.mean(bucket['temperatures']),
                'rainfall': sum(bucket['rainfalls']),
                'humidity': statistics.mean(bucket['humidities']),
                'wind_speed': statistics.mean(bucket['wind_speeds'])
            })

        return aggregated

    def _find_optimal_lags(self,
                          weather_data: List[Dict],
                          yield_values: List[float]) -> Dict:
        """Find optimal lags for weather-yield correlations."""
        try:
            from tools.weather_tools import CorrelationAnalyzer

            # Aggregate weather data
            aggregated_weather = self._aggregate_weather_to_monthly(weather_data)

            if len(aggregated_weather) != len(yield_values):
                return {}

            temperatures = [d['temperature'] for d in aggregated_weather]
            rainfalls = [d['rainfall'] for d in aggregated_weather]
            humidities = [d['humidity'] for d in aggregated_weather]

            analyzer = CorrelationAnalyzer()

            # Find optimal lag for each metric (up to 3 months)
            temp_lag, temp_corr = analyzer.calculate_optimal_lag(
                temperatures, yield_values, max_lag_days=90
            )
            rain_lag, rain_corr = analyzer.calculate_optimal_lag(
                rainfalls, yield_values, max_lag_days=90
            )
            humidity_lag, humidity_corr = analyzer.calculate_optimal_lag(
                humidities, yield_values, max_lag_days=90
            )

            return {
                'temperature': {
                    'lag_days': temp_lag,
                    'correlation': temp_corr
                },
                'rainfall': {
                    'lag_days': rain_lag,
                    'correlation': rain_corr
                },
                'humidity': {
                    'lag_days': humidity_lag,
                    'correlation': humidity_corr
                }
            }

        except Exception as e:
            print(f"Error finding optimal lags: {e}")
            return {}

    def _generate_correlation_insights(self,
                                      correlations: Dict,
                                      lags: Dict) -> List[str]:
        """Generate insights from correlation analysis."""
        insights = []

        # Analyze temperature correlation
        temp_corr = correlations.get('temperature', 0)
        if abs(temp_corr) > 0.6:
            direction = 'positive' if temp_corr > 0 else 'negative'
            insights.append(f"Temperature shows {direction} correlation ({temp_corr:.2f}) with yield")

        # Analyze rainfall correlation
        rain_corr = correlations.get('rainfall', 0)
        if abs(rain_corr) > 0.6:
            direction = 'positive' if rain_corr > 0 else 'negative'
            insights.append(f"Rainfall shows {direction} correlation ({rain_corr:.2f}) with yield")

        # Analyze humidity correlation
        humidity_corr = correlations.get('humidity', 0)
        if abs(humidity_corr) > 0.6:
            direction = 'positive' if humidity_corr > 0 else 'negative'
            insights.append(f"Humidity shows {direction} correlation ({humidity_corr:.2f}) with yield")

        if not insights:
            insights.append("Weather correlations are moderate - other factors may be more influential")

        return insights
