"""
Weather Tools - Task 6
Palm Plantation Intelligence System

This module provides utility functions for weather data processing,
irrigation calculations, and weather-production correlation analysis.
"""

from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
import statistics
import math


class WeatherDataProcessor:
    """
    Utility class for processing weather data from various sources.
    """

    @staticmethod
    def calculate_rainfall_intensity(rainfall_data: List[float], period_hours: int = 24) -> float:
        """
        Calculate rainfall intensity (mm/hour).

        Args:
            rainfall_data: List of rainfall measurements (mm)
            period_hours: Period over which to calculate intensity

        Returns:
            Rainfall intensity in mm/hour
        """
        if not rainfall_data or period_hours <= 0:
            return 0.0

        total_rainfall = sum(rainfall_data)
        return round(total_rainfall / period_hours, 2)

    @staticmethod
    def calculate_evapotranspiration(temperature: float,
                                   humidity: float,
                                   wind_speed: float,
                                   solar_radiation: float) -> float:
        """
        Calculate reference evapotranspiration (ETo) using simplified Penman-Monteith.

        Args:
            temperature: Average temperature (°C)
            humidity: Relative humidity (%)
            wind_speed: Wind speed (m/s)
            solar_radiation: Solar radiation (MJ/m²/day)

        Returns:
            Evapotranspiration in mm/day
        """
        try:
            # Simplified ETo calculation
            # Constants
            gamma = 0.665  # Psychrometric constant (kPa/°C)
            delta = 4098 * (0.6108 * math.exp(17.27 * temperature / (temperature + 237.3))) / ((temperature + 237.3) ** 2)

            # Saturation vapor pressure (kPa)
            es = 0.6108 * math.exp(17.27 * temperature / (temperature + 237.3))

            # Actual vapor pressure (kPa)
            ea = es * humidity / 100

            # Vapor pressure deficit (kPa)
            vpd = es - ea

            # ETo calculation (simplified)
            eto = (
                0.408 * delta * solar_radiation +
                gamma * 900 / (temperature + 273) * wind_speed * vpd
            ) / (delta + gamma * (1 + 0.34 * wind_speed))

            return round(max(0, eto), 2)

        except Exception:
            return 0.0

    @staticmethod
    def assess_weather_severity(temperature: float,
                               rainfall: float,
                               humidity: float) -> Tuple[str, str]:
        """
        Assess weather severity and provide alert level.

        Args:
            temperature: Temperature in °C
            rainfall: Rainfall in mm
            humidity: Humidity percentage

        Returns:
            Tuple of (severity_level, description)
        """
        severity = 'normal'
        description = 'Weather conditions are normal'

        # Check for extreme heat
        if temperature > 38:
            severity = 'extreme_heat'
            description = 'Extreme heat conditions - risk of heat stress'
        elif temperature > 35:
            severity = 'high'
            description = 'High temperature - monitor for heat stress'

        # Check for heavy rainfall
        elif rainfall > 50:
            severity = 'extreme_rain'
            description = 'Heavy rainfall - risk of flooding'
        elif rainfall > 25:
            severity = 'high'
            description = 'Heavy rainfall - monitor drainage'

        # Check for drought conditions
        elif rainfall < 5 and humidity < 40:
            severity = 'drought'
            description = 'Drought conditions - increase irrigation'

        # Check for high humidity (disease risk)
        elif humidity > 85 and temperature > 28:
            severity = 'disease_risk'
            description = 'High humidity and temperature - disease risk'

        return severity, description

    @staticmethod
    def calculate_growing_degree_days(temperature: float,
                                     base_temp: float = 10.0) -> float:
        """
        Calculate Growing Degree Days (GDD).

        Args:
            temperature: Average daily temperature (°C)
            base_temp: Base temperature for crop (°C)

        Returns:
            GDD value
        """
        gdd = temperature - base_temp
        return round(max(0, gdd), 2)

    @staticmethod
    def classify_rainfall_type(total_rainfall: float,
                              intensity: float) -> str:
        """
        Classify rainfall type based on amount and intensity.

        Args:
            total_rainfall: Total rainfall in mm
            intensity: Rainfall intensity in mm/hour

        Returns:
            Classification string
        """
        if total_rainfall < 1:
            return 'trace'
        elif total_rainfall < 10:
            return 'light'
        elif total_rainfall < 25:
            return 'moderate'
        elif total_rainfall < 50:
            return 'heavy'
        else:
            return 'very_heavy'


class IrrigationCalculator:
    """
    Utility class for irrigation calculations and scheduling.
    """

    @staticmethod
    def calculate_crop_water_requirement(evapotranspiration: float,
                                       crop_coefficient: float = 1.0,
                                       irrigation_efficiency: float = 0.85) -> float:
        """
        Calculate crop water requirement.

        Args:
            evapotranspiration: Reference ETo (mm/day)
            crop_coefficient: Crop coefficient (Kc)
            irrigation_efficiency: Irrigation system efficiency (0-1)

        Returns:
            Daily water requirement in mm/day
        """
        crop_water_need = evapotranspiration * crop_coefficient
        gross_irrigation = crop_water_need / irrigation_efficiency

        return round(gross_irrigation, 2)

    @staticmethod
    def calculate_soil_moisture_deficit(current_moisture: float,
                                       field_capacity: float = 70.0,
                                       wilting_point: float = 30.0) -> float:
        """
        Calculate soil moisture deficit.

        Args:
            current_moisture: Current soil moisture (%)
            field_capacity: Field capacity moisture (%)
            wilting_point: Wilting point moisture (%)

        Returns:
            Moisture deficit in mm (assuming 1m soil depth)
        """
        available_water = current_moisture - wilting_point
        total_available = field_capacity - wilting_point

        if available_water <= 0:
            return total_available  # Maximum deficit

        deficit_pct = (total_available - available_water) / total_available
        deficit_mm = deficit_pct * 100  # Assuming 100mm available water per 1m depth

        return round(max(0, deficit_mm), 2)

    @staticmethod
    def calculate_irrigation_schedule(days_ahead: int,
                                    weather_forecast: List[Dict],
                                    current_soil_moisture: float,
                                    target_moisture: float = 65.0,
                                    crop_water_need: float = 12.0) -> Dict:
        """
        Calculate irrigation schedule for upcoming days.

        Args:
            days_ahead: Number of days to schedule
            weather_forecast: List of weather forecast dictionaries
            current_soil_moisture: Current soil moisture (%)
            target_moisture: Target soil moisture (%)
            crop_water_need: Daily crop water need (mm/day)

        Returns:
            Dictionary with irrigation schedule
        """
        schedule = []
        remaining_deficit = 0

        for i in range(days_ahead):
            day_forecast = weather_forecast[i] if i < len(weather_forecast) else {}
            rainfall = day_forecast.get('rainfall', 0)

            # Update soil moisture with rainfall
            day_moisture = current_soil_moisture + (rainfall * 0.8)  # 80% infiltration

            # Calculate water need
            water_need = crop_water_need

            # Adjust for moisture level
            if day_moisture < target_moisture - 5:
                # Increase water need if below target
                water_need *= 1.3
            elif day_moisture > target_moisture + 5:
                # Reduce water need if above target
                water_need *= 0.7

            # Adjust for rainfall
            effective_rainfall = min(rainfall * 0.8, water_need)
            irrigation_needed = max(0, water_need - effective_rainfall)

            # Add remaining deficit
            total_irrigation = irrigation_needed + remaining_deficit

            # Store irrigation recommendation
            if total_irrigation > 2:  # Minimum irrigation threshold
                schedule.append({
                    'day': i + 1,
                    'date': (datetime.now() + timedelta(days=i+1)).strftime('%Y-%m-%d'),
                    'irrigation_mm': round(total_irrigation, 2),
                    'soil_moisture': round(day_moisture, 2),
                    'expected_rainfall': rainfall,
                    'irrigation_hours': round(total_irrigation / 10, 2)  # Assuming 10mm/hour system capacity
                })
                remaining_deficit = 0
            else:
                remaining_deficit += irrigation_needed

        return {
            'schedule': schedule,
            'total_irrigation': round(sum(s['irrigation_mm'] for s in schedule), 2),
            'average_daily_irrigation': round(sum(s['irrigation_mm'] for s in schedule) / days_ahead if days_ahead > 0 else 0, 2)
        }

    @staticmethod
    def calculate_water_savings(potential_irrigation: float,
                               optimized_irrigation: float) -> Dict:
        """
        Calculate water savings from optimization.

        Args:
            potential_irrigation: Unoptimized irrigation amount (mm)
            optimized_irrigation: Optimized irrigation amount (mm)

        Returns:
            Dictionary with water savings metrics
        """
        savings_mm = potential_irrigation - optimized_irrigation
        savings_pct = (savings_mm / potential_irrigation * 100) if potential_irrigation > 0 else 0

        return {
            'water_saved_mm': round(max(0, savings_mm), 2),
            'savings_percentage': round(max(0, savings_pct), 2),
            'potential_irrigation': potential_irrigation,
            'optimized_irrigation': optimized_irrigation
        }


class CorrelationAnalyzer:
    """
    Utility class for analyzing correlations between weather and production.
    """

    @staticmethod
    def calculate_weather_yield_correlation(weather_data: List[float],
                                           yield_data: List[float],
                                           lag_days: int = 0) -> float:
        """
        Calculate correlation between weather data and yield.

        Args:
            weather_data: Weather metric values
            yield_data: Yield values
            lag_days: Number of days to lag weather data

        Returns:
            Correlation coefficient (-1 to 1)
        """
        if len(weather_data) != len(yield_data) or len(weather_data) < 2:
            return 0.0

        try:
            # Apply lag if specified
            if lag_days > 0:
                weather_data = weather_data[:-lag_days]
                yield_data = yield_data[lag_days:]

            # Calculate correlation coefficient
            n = len(weather_data)
            weather_mean = statistics.mean(weather_data)
            yield_mean = statistics.mean(yield_data)

            numerator = sum((weather_data[i] - weather_mean) * (yield_data[i] - yield_mean) for i in range(n))
            weather_sq_sum = sum((weather_data[i] - weather_mean) ** 2 for i in range(n))
            yield_sq_sum = sum((yield_data[i] - yield_mean) ** 2 for i in range(n))

            denominator = math.sqrt(weather_sq_sum * yield_sq_sum)

            if denominator == 0:
                return 0.0

            correlation = numerator / denominator
            return round(correlation, 4)

        except Exception:
            return 0.0

    @staticmethod
    def calculate_optimal_lag(weather_data: List[float],
                            yield_data: List[float],
                            max_lag_days: int = 30) -> Tuple[int, float]:
        """
        Calculate optimal lag between weather and yield.

        Args:
            weather_data: Weather metric values
            yield_data: Yield values
            max_lag_days: Maximum lag days to test

        Returns:
            Tuple of (optimal_lag_days, max_correlation)
        """
        best_lag = 0
        best_correlation = 0.0

        for lag in range(max_lag_days + 1):
            correlation = CorrelationAnalyzer.calculate_weather_yield_correlation(
                weather_data, yield_data, lag
            )

            if abs(correlation) > abs(best_correlation):
                best_lag = lag
                best_correlation = correlation

        return best_lag, best_correlation

    @staticmethod
    def analyze_weather_impact(weather_metrics: Dict,
                              baseline_yield: float) -> Dict:
        """
        Analyze weather impact on yield.

        Args:
            weather_metrics: Dictionary of weather metrics
            baseline_yield: Baseline yield without weather consideration

        Returns:
            Dictionary with impact analysis
        """
        impacts = {}
        total_impact = 0.0

        # Temperature impact
        temp = weather_metrics.get('temperature', 28.0)
        if temp > 35:
            impact = -10 - ((temp - 35) * 2)  # Severe heat penalty
        elif temp < 18:
            impact = -5  # Cold stress
        else:
            impact = 0  # Optimal range

        impacts['temperature'] = round(impact, 2)
        total_impact += impact

        # Rainfall impact
        rainfall = weather_metrics.get('rainfall', 10.0)
        if rainfall < 5:
            impact = -8  # Drought stress
        elif rainfall < 10:
            impact = -2  # Slight water stress
        elif rainfall > 40:
            impact = -5  # Flooding/waterlogging
        else:
            impact = 2  # Adequate rainfall

        impacts['rainfall'] = round(impact, 2)
        total_impact += impact

        # Humidity impact
        humidity = weather_metrics.get('humidity', 70.0)
        if humidity > 85:
            impact = -3  # Disease risk
        elif humidity < 40:
            impact = -2  # Heat stress
        else:
            impact = 0  # Optimal range

        impacts['humidity'] = round(impact, 2)
        total_impact += impact

        # Wind impact
        wind_speed = weather_metrics.get('wind_speed', 2.0)
        if wind_speed > 15:
            impact = -4  # Strong wind damage
        elif wind_speed > 10:
            impact = -1  # Moderate wind stress
        else:
            impact = 0  # Normal conditions

        impacts['wind'] = round(impact, 2)
        total_impact += impact

        # Calculate final adjusted yield
        adjusted_yield = baseline_yield * (1 + total_impact / 100)

        return {
            'weather_impacts': impacts,
            'total_impact_percentage': round(total_impact, 2),
            'baseline_yield': baseline_yield,
            'weather_adjusted_yield': round(adjusted_yield, 2),
            'impact_classification': ClassificationAnalyzer.classify_weather_impact(total_impact)
        }


class ClassificationAnalyzer:
    """
    Utility class for classifying weather conditions and risks.
    """

    @staticmethod
    def classify_weather_impact(impact_percentage: float) -> str:
        """Classify weather impact severity."""
        if impact_percentage > 10:
            return 'highly_positive'
        elif impact_percentage > 5:
            return 'positive'
        elif impact_percentage > -5:
            return 'neutral'
        elif impact_percentage > -15:
            return 'negative'
        else:
            return 'highly_negative'

    @staticmethod
    def classify_drought_risk(rainfall_30day: float,
                            soil_moisture: float,
                            evapotranspiration: float) -> Tuple[str, int]:
        """
        Classify drought risk level.

        Args:
            rainfall_30day: 30-day rainfall (mm)
            soil_moisture: Current soil moisture (%)
            evapotranspiration: Daily ETo (mm/day)

        Returns:
            Tuple of (risk_level, risk_score)
        """
        risk_score = 0

        # Low rainfall contributes to drought risk
        if rainfall_30day < 20:
            risk_score += 30
        elif rainfall_30day < 50:
            risk_score += 20
        elif rainfall_30day < 100:
            risk_score += 10

        # Low soil moisture contributes to drought risk
        if soil_moisture < 30:
            risk_score += 40
        elif soil_moisture < 40:
            risk_score += 30
        elif soil_moisture < 50:
            risk_score += 15

        # High ET contributes to drought risk
        if evapotranspiration > 8:
            risk_score += 20
        elif evapotranspiration > 6:
            risk_score += 10

        # Classify risk level
        if risk_score >= 70:
            return 'critical', risk_score
        elif risk_score >= 50:
            return 'high', risk_score
        elif risk_score >= 30:
            return 'medium', risk_score
        else:
            return 'low', risk_score

    @staticmethod
    def classify_irrigation_urgency(soil_moisture: float,
                                  forecast_rainfall: float,
                                  crop_water_need: float) -> Tuple[str, str]:
        """
        Classify irrigation urgency level.

        Args:
            soil_moisture: Current soil moisture (%)
            forecast_rainfall: Expected rainfall (mm)
            crop_water_need: Daily crop water need (mm)

        Returns:
            Tuple of (urgency_level, recommendation)
        """
        # Adjust moisture threshold based on forecast
        adjusted_threshold = 60.0
        if forecast_rainfall > 20:
            adjusted_threshold = 55.0  # Can tolerate lower if rain expected
        elif forecast_rainfall > 10:
            adjusted_threshold = 57.0

        if soil_moisture < adjusted_threshold - 10:
            return 'critical', 'Immediate irrigation required - severe water stress'
        elif soil_moisture < adjusted_threshold - 5:
            return 'high', 'Irrigate today - water stress developing'
        elif soil_moisture < adjusted_threshold:
            return 'medium', 'Monitor closely - irrigation needed within 2-3 days'
        elif forecast_rainfall < 2:
            return 'low', 'Light irrigation recommended if soil dries'
        else:
            return 'minimal', 'No irrigation needed - adequate moisture and rain forecast'


class WeatherFormatter:
    """
    Utility class for formatting weather and irrigation data for display.
    """

    @staticmethod
    def format_weather_alert(alert_data: Dict) -> str:
        """
        Format weather alert as readable message.

        Args:
            alert_data: Alert data dictionary

        Returns:
            Formatted alert string
        """
        lines = []
        lines.append("=" * 70)
        lines.append("WEATHER ALERT")
        lines.append("=" * 70)
        lines.append("")

        severity = alert_data.get('severity', 'normal')
        description = alert_data.get('description', 'No alert')
        lines.append(f"Severity: {severity.replace('_', ' ').upper()}")
        lines.append(f"Description: {description}")
        lines.append("")

        metrics = alert_data.get('metrics', {})
        if metrics:
            lines.append("Weather Metrics:")
            lines.append(f"  Temperature: {metrics.get('temperature', 0):.1f}°C")
            lines.append(f"  Rainfall: {metrics.get('rainfall', 0):.1f} mm")
            lines.append(f"  Humidity: {metrics.get('humidity', 0):.1f}%")
            lines.append(f"  Wind Speed: {metrics.get('wind_speed', 0):.1f} m/s")
            lines.append("")

        recommendations = alert_data.get('recommendations', [])
        if recommendations:
            lines.append("Recommendations:")
            for rec in recommendations:
                lines.append(f"  • {rec}")
            lines.append("")

        lines.append("=" * 70)

        return "\n".join(lines)

    @staticmethod
    def format_irrigation_schedule(schedule_data: Dict) -> str:
        """
        Format irrigation schedule as readable report.

        Args:
            schedule_data: Schedule data dictionary

        Returns:
            Formatted schedule string
        """
        lines = []
        lines.append("=" * 70)
        lines.append("IRRIGATION SCHEDULE")
        lines.append("=" * 70)
        lines.append("")

        total_irrigation = schedule_data.get('total_irrigation', 0)
        avg_daily = schedule_data.get('average_daily_irrigation', 0)

        lines.append(f"Total Irrigation Required: {total_irrigation:.2f} mm")
        lines.append(f"Average Daily Irrigation: {avg_daily:.2f} mm/day")
        lines.append("")

        schedule = schedule_data.get('schedule', [])
        if schedule:
            lines.append("Daily Schedule:")
            lines.append("-" * 70)

            for day_schedule in schedule:
                day = day_schedule.get('day', 0)
                date = day_schedule.get('date', '')
                irrigation = day_schedule.get('irrigation_mm', 0)
                rainfall = day_schedule.get('expected_rainfall', 0)
                hours = day_schedule.get('irrigation_hours', 0)

                lines.append(f"Day {day} ({date}):")
                lines.append(f"  Irrigation: {irrigation:.2f} mm ({hours:.2f} hours)")
                lines.append(f"  Expected Rainfall: {rainfall:.2f} mm")
                lines.append("")

        lines.append("=" * 70)

        return "\n".join(lines)

    @staticmethod
    def format_correlation_report(correlation_data: Dict) -> str:
        """
        Format correlation analysis as readable report.

        Args:
            correlation_data: Correlation analysis data

        Returns:
            Formatted report string
        """
        lines = []
        lines.append("=" * 70)
        lines.append("WEATHER-YIELD CORRELATION REPORT")
        lines.append("=" * 70)
        lines.append("")

        weather_impacts = correlation_data.get('weather_impacts', {})
        total_impact = correlation_data.get('total_impact_percentage', 0)
        baseline_yield = correlation_data.get('baseline_yield', 0)
        adjusted_yield = correlation_data.get('weather_adjusted_yield', 0)
        classification = correlation_data.get('impact_classification', 'neutral')

        lines.append("Weather Impact Analysis:")
        lines.append("-" * 70)
        lines.append(f"Baseline Yield: {baseline_yield:.2f} kg")
        lines.append(f"Weather-Adjusted Yield: {adjusted_yield:.2f} kg")
        lines.append(f"Total Impact: {total_impact:+.2f}%")
        lines.append(f"Impact Classification: {classification.replace('_', ' ').upper()}")
        lines.append("")

        if weather_impacts:
            lines.append("Individual Weather Impacts:")
            for weather_type, impact in weather_impacts.items():
                lines.append(f"  {weather_type.title()}: {impact:+.2f}%")
            lines.append("")

        lines.append("=" * 70)

        return "\n".join(lines)
