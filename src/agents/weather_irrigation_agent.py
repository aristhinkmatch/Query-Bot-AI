"""
Weather & Irrigation Agent - Task 6
Palm Plantation Intelligence System

This module provides a conversational interface for weather data analysis
and irrigation optimization integrated with production forecasting.
"""

from datetime import datetime, timedelta
from typing import Dict, List, Optional
from sqlalchemy.orm import Session

from services.weather_analyzer import WeatherAnalyzer
from services.irrigation_optimizer import IrrigationOptimizer
from services.production_correlation import ProductionCorrelation
from tools.weather_tools import WeatherFormatter


class WeatherIrrigationAgent:
    """
    Conversational agent for weather and irrigation management.

    Provides natural language interface for:
    - Weather impact analysis on production
    - Irrigation scheduling and optimization
    - Weather-production correlation analysis
    - Water management recommendations
    """

    def __init__(self, db: Session):
        """Initialize with database session."""
        self.db = db
        self.weather_analyzer = WeatherAnalyzer(db)
        self.irrigation_optimizer = IrrigationOptimizer(db)
        self.production_correlation = ProductionCorrelation(db)

    def get_weather_impact_summary(self,
                                  forecast_type: str = 'tbs',
                                  days_ahead: int = 7,
                                  estate_id: Optional[int] = None) -> Dict:
        """
        Get comprehensive weather impact summary.

        Args:
            forecast_type: Type of forecast ('tbs', 'cpo', 'pk')
            days_ahead: Number of days to analyze
            estate_id: Optional estate ID filter

        Returns:
            Dictionary with weather impact analysis
        """
        try:
            # Get weather summary
            weather_result = self.weather_analyzer.get_weather_summary(estate_id, days_ahead)

            if weather_result['status'] != 'success':
                return weather_result

            # Get correlation analysis
            correlation_result = self.production_correlation.analyze_weather_yield_correlation(
                forecast_type, estate_id, months_back=12
            )

            # Get weather forecast impact
            forecast_data = weather_result['summary']['weather_data']
            baseline_yield = self._get_baseline_yield(forecast_type)

            impact_result = self.weather_analyzer.get_weather_forecast_impact(
                forecast_data, baseline_yield
            )

            # Compile comprehensive summary
            summary = {
                'weather_analysis': weather_result['summary'],
                'correlation_analysis': correlation_result.get('correlation'),
                'impact_prediction': impact_result.get('impact'),
                'metadata': {
                    'forecast_type': forecast_type,
                    'period': days_ahead,
                    'estate_id': estate_id,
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

    def _get_baseline_yield(self, forecast_type: str) -> float:
        """Get baseline yield for forecast type."""
        baselines = {
            'tbs': 50000,
            'cpo': 9000,
            'pk': 1800
        }
        return baselines.get(forecast_type.lower(), 50000)

    def get_irrigation_recommendations(self,
                                      estate_id: Optional[int] = None,
                                      days_ahead: int = 14,
                                      current_soil_moisture: float = 65.0) -> Dict:
        """
        Get irrigation optimization recommendations.

        Args:
            estate_id: Optional estate ID filter
            days_ahead: Number of days to optimize
            current_soil_moisture: Current soil moisture percentage

        Returns:
            Dictionary with irrigation recommendations
        """
        try:
            # Get optimized schedule
            schedule_result = self.irrigation_optimizer.optimize_irrigation_schedule(
                estate_id, days_ahead, current_soil_moisture
            )

            if schedule_result['status'] != 'success':
                return schedule_result

            # Get irrigation urgency assessment
            # Get forecast rainfall for urgency calculation
            weather_data = schedule_result['schedule']['weather_forecast']
            forecast_rainfall = sum(f.get('rainfall', 0) for f in weather_data[:7])

            urgency_result = self.irrigation_optimizer.assess_irrigation_urgency(
                current_soil_moisture, forecast_rainfall
            )

            # Get irrigation alerts
            alerts = self.irrigation_optimizer.get_irrigation_alerts(
                current_soil_moisture, forecast_rainfall
            )

            # Get performance analysis
            performance_result = self.irrigation_optimizer.analyze_irrigation_performance(
                estate_id
            )

            # Compile comprehensive recommendations
            recommendations = {
                'irrigation_schedule': schedule_result['schedule'],
                'urgency_assessment': urgency_result.get('urgency'),
                'alerts': alerts,
                'performance_analysis': performance_result.get('performance'),
                'metadata': {
                    'estate_id': estate_id,
                    'current_soil_moisture': current_soil_moisture,
                    'optimization_period': days_ahead
                }
            }

            return {
                'status': 'success',
                'recommendations': recommendations
            }

        except Exception as e:
            return {
                'status': 'error',
                'message': str(e),
                'recommendations': None
            }

    def analyze_weather_yield_correlation(self,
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
            result = self.production_correlation.analyze_weather_yield_correlation(
                forecast_type, estate_id, months_back
            )

            return result

        except Exception as e:
            return {
                'status': 'error',
                'message': str(e),
                'correlation': None
            }

    def predict_weather_impact_on_production(self,
                                             target_yield: float,
                                             forecast_type: str = 'tbs',
                                             estate_id: Optional[int] = None) -> Dict:
        """
        Predict production impact from weather forecast.

        Args:
            target_yield: Target production yield
            forecast_type: Type of forecast ('tbs', 'cpo', 'pk')
            estate_id: Optional estate ID filter

        Returns:
            Dictionary with impact predictions and optimization strategies
        """
        try:
            # Get weather forecast
            weather_result = self.weather_analyzer.get_weather_summary(estate_id, 14)

            if weather_result['status'] != 'success':
                return weather_result

            forecast_data = weather_result['summary']['weather_data']

            # Predict production impact
            impact_result = self.production_correlation.predict_production_impact(
                forecast_data, forecast_type, target_yield
            )

            if impact_result['status'] != 'success':
                return impact_result

            # Get optimization strategies
            optimization_result = self.production_correlation.optimize_production_with_weather(
                target_yield, forecast_data, forecast_type
            )

            # Compile comprehensive analysis
            analysis = {
                'impact_prediction': impact_result['impact'],
                'optimization_strategies': optimization_result.get('optimization'),
                'weather_forecast': forecast_data,
                'metadata': {
                    'forecast_type': forecast_type,
                    'estate_id': estate_id,
                    'target_yield': target_yield
                }
            }

            return {
                'status': 'success',
                'analysis': analysis
            }

        except Exception as e:
            return {
                'status': 'error',
                'message': str(e),
                'analysis': None
            }

    def get_weather_alerts(self,
                          estate_id: Optional[int] = None,
                          alert_types: Optional[List[str]] = None) -> Dict:
        """
        Get weather-based alerts.

        Args:
            estate_id: Optional estate ID filter
            alert_types: Types of alerts to include

        Returns:
            Dictionary with weather alerts
        """
        try:
            result = self.weather_analyzer.get_weather_alerts(estate_id, alert_types)

            return result

        except Exception as e:
            return {
                'status': 'error',
                'message': str(e),
                'alerts': []
            }

    def get_drought_risk_assessment(self,
                                   estate_id: Optional[int] = None) -> Dict:
        """
        Get drought risk assessment.

        Args:
            estate_id: Optional estate ID filter

        Returns:
            Dictionary with drought risk analysis
        """
        try:
            # Get 30-day weather data
            weather_data = self.weather_analyzer._get_historical_weather_data(estate_id, 30)

            if not weather_data:
                return {
                    'status': 'error',
                    'message': 'No weather data available',
                    'risk': None
                }

            # Calculate 30-day rainfall
            total_rainfall = sum(d.get('rainfall', 0) for d in weather_data)

            # Get current soil moisture (simulated)
            current_soil_moisture = 68.0  # Would be from sensors in production

            # Calculate evapotranspiration
            eto_values = []
            for data in weather_data:
                from tools.weather_tools import WeatherDataProcessor
                processor = WeatherDataProcessor()
                eto = processor.calculate_evapotranspiration(
                    data['temperature'],
                    data['humidity'],
                    data['wind_speed'],
                    data['solar_radiation']
                )
                eto_values.append(eto)

            avg_eto = sum(eto_values) / len(eto_values) if eto_values else 5.0

            # Assess drought risk
            from tools.weather_tools import ClassificationAnalyzer
            classifier = ClassificationAnalyzer()
            risk_level, risk_score = classifier.classify_drought_risk(
                total_rainfall, current_soil_moisture, avg_eto
            )

            # Generate recommendations based on risk level
            recommendations = self._generate_drought_recommendations(risk_level)

            # Calculate water stress indicators
            stress_indicators = {
                'rainfall_deficit': max(0, 100 - total_rainfall),  # % below normal
                'soil_moisture_level': current_soil_moisture,
                'evapotranspiration_rate': avg_eto,
                'consecutive_dry_days': len([d for d in weather_data[-14:] if d.get('rainfall', 0) < 1])
            }

            return {
                'status': 'success',
                'risk': {
                    'risk_level': risk_level,
                    'risk_score': risk_score,
                    'total_rainfall_30day': round(total_rainfall, 2),
                    'current_soil_moisture': current_soil_moisture,
                    'average_eto': round(avg_eto, 2),
                    'stress_indicators': stress_indicators,
                    'recommendations': recommendations,
                    'metadata': {
                        'estate_id': estate_id,
                        'assessment_date': datetime.now().isoformat()
                    }
                }
            }

        except Exception as e:
            return {
                'status': 'error',
                'message': str(e),
                'risk': None
            }

    def _generate_drought_recommendations(self, risk_level: str) -> List[str]:
        """Generate recommendations based on drought risk level."""
        recommendations = []

        if risk_level == 'critical':
            recommendations = [
                "Implement emergency irrigation protocols immediately",
                "Reduce non-essential water usage by 30%",
                "Increase irrigation frequency to daily if necessary",
                "Monitor soil moisture levels twice daily",
                "Consider importing water if available",
                "Prepare contingency plans for severe water shortage"
            ]
        elif risk_level == 'high':
            recommendations = [
                "Increase irrigation frequency and duration",
                "Monitor soil moisture levels daily",
                "Reduce water waste in irrigation systems",
                "Check for and repair any leaks or inefficiencies",
                "Implement mulching to reduce evaporation",
                "Prepare for potential water restrictions"
            ]
        elif risk_level == 'medium':
            recommendations = [
                "Maintain regular irrigation schedule",
                "Monitor weather forecasts closely",
                "Check soil moisture every 2-3 days",
                "Optimize irrigation timing to early morning/evening",
                "Consider water-saving irrigation techniques"
            ]
        else:  # low
            recommendations = [
                "Current conditions are adequate",
                "Continue normal irrigation practices",
                "Monitor forecasts for any changes",
                "Maintain irrigation system efficiency"
            ]

        return recommendations

    def handle_natural_language_query(self, query: str) -> Dict:
        """
        Handle natural language query about weather and irrigation.

        Args:
            query: Natural language query string

        Returns:
            Dictionary with response
        """
        try:
            query_lower = query.lower()

            # Parse query intent
            if 'weather' in query_lower or 'rain' in query_lower or 'temperature' in query_lower:
                # Weather-related query
                return self._handle_weather_query(query_lower)

            elif 'irrigation' in query_lower or 'water' in query_lower or 'soil moisture' in query_lower:
                # Irrigation-related query
                return self._handle_irrigation_query(query_lower)

            elif 'yield' in query_lower or 'production' in query_lower or 'impact' in query_lower:
                # Production impact query
                return self._handle_production_query(query_lower)

            elif 'drought' in query_lower or 'dry' in query_lower:
                # Drought risk query
                return self._handle_drought_query(query_lower)

            else:
                return {
                    'status': 'error',
                    'message': 'Unable to parse query. Try asking about weather, irrigation, production impact, or drought risk.',
                    'response': None
                }

        except Exception as e:
            return {
                'status': 'error',
                'message': str(e),
                'response': None
            }

    def _handle_weather_query(self, query: str) -> Dict:
        """Handle weather-related queries."""
        import re

        # Extract days ahead
        days_match = re.search(r'(\d+)\s*day', query)
        days_ahead = int(days_match.group(1)) if days_match else 7

        # Extract forecast type
        forecast_type = 'tbs'
        if 'cpo' in query:
            forecast_type = 'cpo'
        elif 'pk' in query:
            forecast_type = 'pk'

        # Get weather impact summary
        return self.get_weather_impact_summary(forecast_type, days_ahead)

    def _handle_irrigation_query(self, query: str) -> Dict:
        """Handle irrigation-related queries."""
        import re

        # Extract soil moisture
        moisture_match = re.search(r'soil.*?(\d+)%', query)
        current_soil_moisture = float(moisture_match.group(1)) if moisture_match else 65.0

        # Extract days ahead
        days_match = re.search(r'(\d+)\s*day', query)
        days_ahead = int(days_match.group(1)) if days_match else 14

        # Get irrigation recommendations
        return self.get_irrigation_recommendations(
            None, days_ahead, current_soil_moisture
        )

    def _handle_production_query(self, query: str) -> Dict:
        """Handle production impact queries."""
        import re

        # Extract target yield
        yield_match = re.search(r'(\d+(?:\.\d+)?)\s*(kg|ton)', query)
        if yield_match:
            target_yield = float(yield_match.group(1))
            if yield_match.group(2) == 'ton':
                target_yield *= 1000
        else:
            target_yield = 50000  # Default

        # Extract forecast type
        forecast_type = 'tbs'
        if 'cpo' in query:
            forecast_type = 'cpo'
        elif 'pk' in query:
            forecast_type = 'pk'

        # Predict production impact
        return self.predict_weather_impact_on_production(target_yield, forecast_type)

    def _handle_drought_query(self, query: str) -> Dict:
        """Handle drought risk queries."""
        return self.get_drought_risk_assessment()

    def format_weather_alert(self, alert_data: Dict) -> str:
        """
        Format weather alert as readable message.

        Args:
            alert_data: Alert data dictionary

        Returns:
            Formatted alert string
        """
        try:
            return WeatherFormatter.format_weather_alert(alert_data)

        except Exception as e:
            return f"Error formatting alert: {str(e)}"

    def format_irrigation_report(self, schedule_data: Dict) -> str:
        """
        Format irrigation schedule as readable report.

        Args:
            schedule_data: Schedule data dictionary

        Returns:
            Formatted report string
        """
        try:
            from tools.weather_tools import WeatherFormatter
            return WeatherFormatter.format_irrigation_schedule(schedule_data)

        except Exception as e:
            return f"Error formatting report: {str(e)}"

    def format_correlation_report(self, correlation_data: Dict) -> str:
        """
        Format correlation analysis as readable report.

        Args:
            correlation_data: Correlation analysis data

        Returns:
            Formatted report string
        """
        try:
            from tools.weather_tools import WeatherFormatter
            return WeatherFormatter.format_correlation_report(correlation_data)

        except Exception as e:
            return f"Error formatting report: {str(e)}"

    def generate_comprehensive_report(self,
                                     forecast_type: str = 'tbs',
                                     estate_id: Optional[int] = None) -> Dict:
        """
        Generate comprehensive weather and irrigation report.

        Args:
            forecast_type: Type of forecast ('tbs', 'cpo', 'pk')
            estate_id: Optional estate ID filter

        Returns:
            Dictionary with comprehensive report data
        """
        try:
            # Get all analyses
            weather_summary = self.get_weather_impact_summary(forecast_type, 14, estate_id)
            irrigation_recs = self.get_irrigation_recommendations(estate_id, 14)
            correlation_analysis = self.analyze_weather_yield_correlation(forecast_type, estate_id)
            drought_risk = self.get_drought_risk_assessment(estate_id)
            weather_alerts = self.get_weather_alerts(estate_id)

            # Compile comprehensive report
            report = {
                'executive_summary': {
                    'forecast_type': forecast_type,
                    'estate_id': estate_id,
                    'report_date': datetime.now().isoformat(),
                    'key_findings': self._extract_key_findings(
                        weather_summary, irrigation_recs, correlation_analysis, drought_risk
                    )
                },
                'weather_analysis': weather_summary.get('summary'),
                'irrigation_management': irrigation_recs.get('recommendations'),
                'production_correlation': correlation_analysis.get('correlation'),
                'drought_assessment': drought_risk.get('risk'),
                'alerts_and_warnings': weather_alerts.get('alerts'),
                'recommendations': self._compile_comprehensive_recommendations(
                    irrigation_recs, drought_risk, weather_alerts
                )
            }

            return {
                'status': 'success',
                'report': report
            }

        except Exception as e:
            return {
                'status': 'error',
                'message': str(e),
                'report': None
            }

    def _extract_key_findings(self,
                             weather_summary: Dict,
                             irrigation_recs: Dict,
                             correlation_analysis: Dict,
                             drought_risk: Dict) -> List[str]:
        """Extract key findings from all analyses."""
        findings = []

        # Weather findings
        if weather_summary['status'] == 'success':
            summary = weather_summary['summary']
            severity = summary.get('severity_assessment', {}).get('severity', 'normal')
            if severity != 'normal':
                findings.append(f"Weather severity: {severity.replace('_', ' ').upper()}")

        # Irrigation findings
        if irrigation_recs['status'] == 'success':
            schedule = irrigation_recs['recommendations']['irrigation_schedule']
            total_water = schedule.get('total_irrigation', 0)
            findings.append(f"Optimized irrigation requirement: {total_water:.1f}mm over 14 days")

        # Correlation findings
        if correlation_analysis['status'] == 'success':
            correlation = correlation_analysis['correlation']
            strength = correlation.get('correlation_strength', {}).get('overall', 'moderate')
            findings.append(f"Weather-yield correlation strength: {strength.upper()}")

        # Drought findings
        if drought_risk['status'] == 'success':
            risk = drought_risk['risk']
            findings.append(f"Drought risk level: {risk['risk_level'].upper()}")

        return findings

    def _compile_comprehensive_recommendations(self,
                                             irrigation_recs: Dict,
                                             drought_risk: Dict,
                                             weather_alerts: Dict) -> List[str]:
        """Compile comprehensive recommendations from all sources."""
        recommendations = []

        # Irrigation recommendations
        if irrigation_recs['status'] == 'success':
            recs = irrigation_recs['recommendations']['irrigation_schedule'].get('recommendations', [])
            recommendations.extend(recs)

        # Drought recommendations
        if drought_risk['status'] == 'success':
            risk = drought_risk['risk']
            if risk['risk_level'] in ['critical', 'high']:
                recommendations.extend([
                    "Implement drought management protocols",
                    "Increase monitoring frequency"
                ])

        # Alert recommendations
        if weather_alerts['status'] == 'success':
            for alert in weather_alerts['alerts']:
                if 'recommendations' in alert:
                    recommendations.extend(alert['recommendations'])

        # Remove duplicates and limit to top 10
        unique_recs = list(dict.fromkeys(recommendations))
        return unique_recs[:10]
