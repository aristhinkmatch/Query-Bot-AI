"""
Irrigation Optimizer - Task 6
Palm Plantation Intelligence System

This module provides irrigation optimization capabilities based on weather data,
soil conditions, and crop water requirements.
"""

from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
import statistics
from sqlalchemy.orm import Session

from models.yield_efficiency import YieldEfficiency
from tools.weather_tools import (
    IrrigationCalculator,
    ClassificationAnalyzer,
    WeatherFormatter
)


class IrrigationOptimizer:
    """
    Service class for irrigation optimization.

    Provides capabilities for:
    - Irrigation scheduling based on weather forecasts
    - Soil moisture monitoring and management
    - Water usage optimization
    - Irrigation system efficiency analysis
    """

    def __init__(self, db: Session):
        """Initialize with database session."""
        self.db = db

    def optimize_irrigation_schedule(self,
                                    estate_id: Optional[int] = None,
                                    days_ahead: int = 14,
                                    current_soil_moisture: float = 65.0) -> Dict:
        """
        Generate optimized irrigation schedule.

        Args:
            estate_id: Optional estate ID filter
            days_ahead: Number of days to optimize
            current_soil_moisture: Current soil moisture percentage

        Returns:
            Dictionary with optimized schedule and recommendations
        """
        try:
            # Get weather forecast
            weather_forecast = self._get_weather_forecast(days_ahead)

            if not weather_forecast:
                return {
                    'status': 'error',
                    'message': 'No weather forecast available',
                    'schedule': None
                }

            # Calculate crop water requirement
            crop_water_need = self._calculate_crop_water_requirement(
                weather_forecast, estate_id
            )

            # Calculate irrigation schedule
            calculator = IrrigationCalculator()
            schedule = calculator.calculate_irrigation_schedule(
                days_ahead,
                weather_forecast,
                current_soil_moisture,
                target_moisture=65.0,
                crop_water_need=crop_water_need
            )

            # Calculate potential water savings
            potential_schedule = self._calculate_baseline_irrigation(
                days_ahead, weather_forecast, current_soil_moisture
            )

            water_savings = calculator.calculate_water_savings(
                potential_schedule['total_irrigation'],
                schedule['total_irrigation']
            )

            # Generate recommendations
            recommendations = self._generate_irrigation_recommendations(
                weather_forecast, current_soil_moisture, schedule
            )

            # Calculate efficiency metrics
            efficiency_metrics = self._calculate_irrigation_efficiency(schedule)

            # Compile optimized schedule
            optimized_schedule = {
                'schedule': schedule,
                'weather_forecast': weather_forecast,
                'crop_water_need': crop_water_need,
                'water_savings': water_savings,
                'recommendations': recommendations,
                'efficiency_metrics': efficiency_metrics,
                'metadata': {
                    'estate_id': estate_id,
                    'current_soil_moisture': current_soil_moisture,
                    'optimization_period': days_ahead,
                    'generated_at': datetime.now().isoformat()
                }
            }

            return {
                'status': 'success',
                'schedule': optimized_schedule
            }

        except Exception as e:
            return {
                'status': 'error',
                'message': str(e),
                'schedule': None
            }

    def _get_weather_forecast(self, days_ahead: int) -> List[Dict]:
        """
        Get weather forecast (simulated).

        In production, this would integrate with weather API.
        """
        try:
            forecast = []
            start_date = datetime.now()

            for i in range(days_ahead):
                date = start_date + timedelta(days=i)

                # Generate simulated forecast
                base_temp = 28 + 5 * statistics.sin(i * 0.1)
                temp_variation = statistics.randint(-2, 2)
                temperature = base_temp + temp_variation

                # Simulate rainfall pattern (more rain in early days)
                if i < 5:
                    rainfall = max(0, statistics.normalvariate(12, 10))
                else:
                    rainfall = max(0, statistics.normalvariate(6, 8))

                # Humidity inversely related to rainfall
                base_humidity = 75 - (rainfall * 0.5)
                humidity = max(35, min(90, base_humidity + statistics.randint(-8, 8)))

                # Wind speed
                wind_speed = max(0, statistics.normalvariate(3, 1.5))

                # Solar radiation
                solar_radiation = max(15, 28 - (rainfall * 0.2) + statistics.randint(-3, 3))

                forecast.append({
                    'date': date,
                    'temperature': round(temperature, 1),
                    'rainfall': round(rainfall, 2),
                    'humidity': round(humidity, 1),
                    'wind_speed': round(wind_speed, 1),
                    'solar_radiation': round(solar_radiation, 1)
                })

            return forecast

        except Exception as e:
            print(f"Error generating weather forecast: {e}")
            return []

    def _calculate_crop_water_requirement(self,
                                         weather_forecast: List[Dict],
                                         estate_id: Optional[int]) -> float:
        """Calculate average daily crop water requirement."""
        try:
            if not weather_forecast:
                return 12.0  # Default 12mm/day

            from tools.weather_tools import WeatherDataProcessor

            processor = WeatherDataProcessor()
            daily_eto_values = []

            for forecast in weather_forecast:
                eto = processor.calculate_evapotranspiration(
                    forecast['temperature'],
                    forecast['humidity'],
                    forecast['wind_speed'],
                    forecast['solar_radiation']
                )
                daily_eto_values.append(eto)

            # Calculate average ETo
            avg_eto = statistics.mean(daily_eto_values)

            # Crop coefficient for oil palm (typically 1.0-1.2)
            kc = 1.1

            # Irrigation efficiency (typically 0.8-0.9)
            efficiency = 0.85

            # Calculate gross irrigation need
            crop_water_need = (avg_eto * kc) / efficiency

            return round(crop_water_need, 2)

        except Exception as e:
            print(f"Error calculating crop water requirement: {e}")
            return 12.0

    def _calculate_baseline_irrigation(self,
                                      days_ahead: int,
                                      weather_forecast: List[Dict],
                                      current_soil_moisture: float) -> Dict:
        """Calculate baseline (non-optimized) irrigation schedule."""
        try:
            baseline_schedule = []
            target_moisture = 65.0
            fixed_irrigation = 12.0  # Fixed 12mm/day without optimization

            for i in range(days_ahead):
                day_forecast = weather_forecast[i] if i < len(weather_forecast) else {}
                rainfall = day_forecast.get('rainfall', 0)

                # Apply simple rainfall reduction
                effective_rainfall = min(rainfall * 0.8, fixed_irrigation * 0.5)
                irrigation_needed = max(0, fixed_irrigation - effective_rainfall)

                # Don't reduce if soil moisture is low
                if current_soil_moisture < 55:
                    irrigation_needed = fixed_irrigation

                baseline_schedule.append({
                    'day': i + 1,
                    'irrigation_mm': round(irrigation_needed, 2)
                })

            return {
                'schedule': baseline_schedule,
                'total_irrigation': round(sum(s['irrigation_mm'] for s in baseline_schedule), 2)
            }

        except Exception as e:
            print(f"Error calculating baseline irrigation: {e}")
            return {'schedule': [], 'total_irrigation': 0}

    def _generate_irrigation_recommendations(self,
                                           weather_forecast: List[Dict],
                                           current_soil_moisture: float,
                                           schedule: Dict) -> List[str]:
        """Generate irrigation recommendations."""
        try:
            recommendations = []

            # Check soil moisture level
            if current_soil_moisture < 50:
                recommendations.append("Critical soil moisture - immediate irrigation required")
            elif current_soil_moisture < 60:
                recommendations.append("Low soil moisture - increase irrigation frequency")

            # Check upcoming rainfall
            total_forecast_rain = sum(f.get('rainfall', 0) for f in weather_forecast[:7])

            if total_forecast_rain > 40:
                recommendations.append("Heavy rainfall expected - reduce irrigation by 40-50%")
            elif total_forecast_rain > 20:
                recommendations.append("Moderate rainfall expected - reduce irrigation by 20-30%")

            # Check for dry spell
            dry_days = sum(1 for f in weather_forecast[:7] if f.get('rainfall', 0) < 2)
            if dry_days >= 5:
                recommendations.append("Extended dry spell - ensure adequate irrigation capacity")

            # Check temperature
            high_temp_days = sum(1 for f in weather_forecast[:3] if f.get('temperature', 0) > 35)
            if high_temp_days >= 2:
                recommendations.append("High temperatures expected - increase irrigation frequency")

            # Efficiency recommendations
            schedule_list = schedule.get('schedule', [])
            if schedule_list:
                avg_daily = schedule.get('average_daily_irrigation', 0)
                if avg_daily > 15:
                    recommendations.append("High water demand - consider drip irrigation for efficiency")
                elif avg_daily < 8:
                    recommendations.append("Low water demand - monitor for adequate coverage")

            if not recommendations:
                recommendations.append("Irrigation schedule optimized - monitor and adjust as needed")

            return recommendations

        except Exception as e:
            print(f"Error generating recommendations: {e}")
            return ["Error generating recommendations"]

    def _calculate_irrigation_efficiency(self, schedule: Dict) -> Dict:
        """Calculate irrigation efficiency metrics."""
        try:
            schedule_list = schedule.get('schedule', [])
            total_irrigation = schedule.get('total_irrigation', 0)
            days = len(schedule_list)

            if days == 0:
                return {
                    'efficiency_score': 0,
                    'water_distribution': 'uneven'
                }

            # Calculate efficiency score based on distribution
            if schedule_list:
                irrigations = [s['irrigation_mm'] for s in schedule_list]
                avg_irrigation = statistics.mean(irrigations)

                # Coefficient of variation (lower is better)
                cv = statistics.stdev(irrigations) / avg_irrigation if avg_irrigation > 0 else 1

                # Efficiency score (0-100, higher is better)
                efficiency_score = max(0, min(100, 100 - (cv * 50)))

                # Distribution classification
                if cv < 0.3:
                    distribution = 'uniform'
                elif cv < 0.6:
                    distribution = 'moderate'
                else:
                    distribution = 'uneven'
            else:
                efficiency_score = 0
                distribution = 'uniform'

            # Water usage intensity
            daily_avg = total_irrigation / days if days > 0 else 0
            if daily_avg > 15:
                intensity = 'high'
            elif daily_avg > 10:
                intensity = 'moderate'
            else:
                intensity = 'low'

            return {
                'efficiency_score': round(efficiency_score, 2),
                'water_distribution': distribution,
                'water_usage_intensity': intensity,
                'average_daily_irrigation': round(daily_avg, 2),
                'total_irrigation_period': total_irrigation
            }

        except Exception as e:
            print(f"Error calculating efficiency metrics: {e}")
            return {}

    def assess_irrigation_urgency(self,
                                 current_soil_moisture: float,
                                 forecast_rainfall: float,
                                 crop_water_need: float = 12.0) -> Dict:
        """
        Assess irrigation urgency level.

        Args:
            current_soil_moisture: Current soil moisture percentage
            forecast_rainfall: Expected rainfall in next 7 days (mm)
            crop_water_need: Daily crop water need (mm)

        Returns:
            Dictionary with urgency assessment and recommendations
        """
        try:
            classifier = ClassificationAnalyzer()
            urgency, recommendation = classifier.classify_irrigation_urgency(
                current_soil_moisture, forecast_rainfall, crop_water_need
            )

            # Calculate deficit
            calculator = IrrigationCalculator()
            deficit = calculator.calculate_soil_moisture_deficit(current_soil_moisture)

            # Estimate time to critical moisture
            days_to_critical = self._estimate_days_to_critical_moisture(
                current_soil_moisture, crop_water_need, forecast_rainfall
            )

            # Calculate required irrigation
            if current_soil_moisture < 60:
                required_irrigation = (60 - current_soil_moisture) * 1.5  # 1.5mm per 1% moisture
            else:
                required_irrigation = crop_water_need

            return {
                'status': 'success',
                'urgency': {
                    'level': urgency,
                    'recommendation': recommendation,
                    'current_soil_moisture': current_soil_moisture,
                    'forecast_rainfall': forecast_rainfall,
                    'soil_moisture_deficit': round(deficit, 2),
                    'estimated_irrigation_needed': round(required_irrigation, 2),
                    'days_to_critical': days_to_critical,
                    'action_required': urgency in ['critical', 'high']
                }
            }

        except Exception as e:
            return {
                'status': 'error',
                'message': str(e)
            }

    def _estimate_days_to_critical_moisture(self,
                                           current_moisture: float,
                                           crop_water_need: float,
                                           forecast_rainfall: float) -> int:
        """Estimate days until critical soil moisture is reached."""
        try:
            critical_moisture = 45.0  # Critical threshold
            daily_consumption = crop_water_need * 0.6  # Fraction that reduces soil moisture
            daily_infiltration = forecast_rainfall * 0.3  # Fraction that increases soil moisture

            net_daily_change = daily_infiltration - daily_consumption

            if current_moisture <= critical_moisture:
                return 0

            if net_daily_change >= 0:
                return 999  # Moisture will increase, never reach critical

            moisture_deficit = current_moisture - critical_moisture
            days = moisture_deficit / abs(net_daily_change)

            return max(0, int(days))

        except Exception:
            return 999

    def calculate_water_savings_potential(self,
                                         current_schedule: Dict,
                                         optimized_schedule: Dict) -> Dict:
        """
        Calculate potential water savings from optimization.

        Args:
            current_schedule: Current irrigation schedule
            optimized_schedule: Optimized irrigation schedule

        Returns:
            Dictionary with water savings analysis
        """
        try:
            calculator = IrrigationCalculator()

            current_total = current_schedule.get('total_irrigation', 0)
            optimized_total = optimized_schedule.get('total_irrigation', 0)

            savings = calculator.calculate_water_savings(
                current_total, optimized_total
            )

            # Calculate payback period if investment is needed
            # Assume cost per mm of water is $0.10 per mm per hectare
            cost_per_mm_ha = 0.10
            savings_amount = savings['water_saved_mm'] * cost_per_mm_ha

            # Estimate irrigation system cost (simplified)
            system_cost_per_ha = 5000  # Example: $5000 per hectare for drip system
            payback_years = system_cost_per_ha / savings_amount if savings_amount > 0 else float('inf')

            # Calculate efficiency improvements
            current_efficiency = current_schedule.get('efficiency_metrics', {})
            optimized_efficiency = optimized_schedule.get('efficiency_metrics', {})

            efficiency_improvement = {
                'current_efficiency_score': current_efficiency.get('efficiency_score', 0),
                'optimized_efficiency_score': optimized_efficiency.get('efficiency_score', 0),
                'improvement': round(
                    optimized_efficiency.get('efficiency_score', 0) -
                    current_efficiency.get('efficiency_score', 0),
                    2
                )
            }

            return {
                'status': 'success',
                'savings': savings,
                'financial_impact': {
                    'annual_water_cost_savings': round(savings_amount, 2),
                    'estimated_payback_years': round(payback_years, 2) if payback_years != float('inf') else 'N/A'
                },
                'efficiency_improvement': efficiency_improvement
            }

        except Exception as e:
            return {
                'status': 'error',
                'message': str(e)
            }

    def generate_irrigation_report(self, schedule_data: Dict) -> str:
        """
        Generate formatted irrigation report.

        Args:
            schedule_data: Schedule data dictionary

        Returns:
            Formatted report string
        """
        try:
            return WeatherFormatter.format_irrigation_schedule(schedule_data)

        except Exception as e:
            return f"Error generating irrigation report: {str(e)}"

    def analyze_irrigation_performance(self,
                                      estate_id: Optional[int] = None,
                                      months_back: int = 3) -> Dict:
        """
        Analyze historical irrigation performance.

        Args:
            estate_id: Optional estate ID filter
            months_back: Number of months to analyze

        Returns:
            Dictionary with performance analysis
        """
        try:
            # In production, this would analyze actual irrigation records
            # For now, we'll simulate performance metrics

            # Simulated historical irrigation data
            performance_metrics = {
                'water_usage': {
                    'total_mm': 2500,  # Example: 2500mm over 3 months
                    'average_daily': 27.5,  # Average daily usage
                    'target_range': (20, 30),
                    'efficiency_rating': 'good'
                },
                'irrigation_frequency': {
                    'irrigation_days': 85,  # Days with irrigation
                    'total_days': 90,
                    'frequency': 0.94  # Fraction of days with irrigation
                },
                'soil_moisture': {
                    'average_moisture': 67.5,
                    'optimal_range': (60, 70),
                    'time_in_optimal': 82,  # Percentage of time
                    'drought_days': 3,
                    'waterlogging_days': 2
                },
                'yield_correlation': {
                    'irrigation_yield_correlation': 0.72,
                    'moisture_yield_correlation': 0.65,
                    'optimal_moisture_level': 66
                },
                'recommendations': [
                    'Irrigation schedule is well-optimized',
                    'Consider minor reduction during rainy periods',
                    'Monitor soil moisture during dry spells',
                    'Maintain current frequency and duration'
                ]
            }

            return {
                'status': 'success',
                'performance': performance_metrics,
                'metadata': {
                    'estate_id': estate_id,
                    'analysis_period': months_back,
                    'generated_at': datetime.now().isoformat()
                }
            }

        except Exception as e:
            return {
                'status': 'error',
                'message': str(e)
            }

    def get_irrigation_alerts(self,
                             current_soil_moisture: float,
                             forecast_rainfall: float,
                             crop_water_need: float) -> List[Dict]:
        """
        Generate irrigation-specific alerts.

        Args:
            current_soil_moisture: Current soil moisture (%)
            forecast_rainfall: Expected rainfall (mm)
            crop_water_need: Daily crop water need (mm)

        Returns:
            List of irrigation alerts
        """
        try:
            alerts = []

            # Check for critical soil moisture
            if current_soil_moisture < 40:
                alerts.append({
                    'type': 'critical_moisture',
                    'severity': 'critical',
                    'title': 'Critical Soil Moisture Alert',
                    'message': f'Soil moisture at {current_soil_moisture:.1f}% - critical level',
                    'action': 'Immediate irrigation required',
                    'estimated_deficit': round((45 - current_soil_moisture) * 1.5, 2)
                })

            # Check for upcoming drought
            elif current_soil_moisture < 55 and forecast_rainfall < 10:
                alerts.append({
                    'type': 'drought_risk',
                    'severity': 'high',
                    'title': 'Drought Risk Alert',
                    'message': f'Low soil moisture ({current_soil_moisture:.1f}%) with minimal rain expected',
                    'action': 'Increase irrigation frequency',
                    'forecast_rainfall': forecast_rainfall
                })

            # Check for over-irrigation risk
            if forecast_rainfall > 30 and current_soil_moisture > 70:
                alerts.append({
                    'type': 'over_irrigation_risk',
                    'severity': 'medium',
                    'title': 'Over-Irrigation Risk',
                    'message': f'High soil moisture ({current_soil_moisture:.1f}%) with heavy rain expected',
                    'action': 'Reduce irrigation to prevent waterlogging',
                    'recommendation': 'Skip next 2 irrigation cycles'
                })

            # Check for water stress
            daily_consumption = crop_water_need * 0.8
            if current_soil_moisture < 60 and forecast_rainfall < 5:
                alerts.append({
                    'type': 'water_stress',
                    'severity': 'medium',
                    'title': 'Water Stress Risk',
                    'message': f'Soil moisture below optimal ({current_soil_moisture:.1f}%) with dry conditions',
                    'action': 'Monitor closely and irrigate if moisture drops below 55%',
                    'estimated_stress_day': '2-3 days'
                })

            return alerts

        except Exception as e:
            print(f"Error generating irrigation alerts: {e}")
            return []
