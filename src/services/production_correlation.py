"""
Production Correlation - Task 6
Palm Plantation Intelligence System

This module analyzes correlations between weather patterns, irrigation practices,
and production yields to optimize agricultural outcomes.
"""

from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
import statistics
import math
from sqlalchemy.orm import Session
from sqlalchemy import and_, func, desc, asc

from models.yield_efficiency import YieldEfficiency
from tools.weather_tools import CorrelationAnalyzer, ClassificationAnalyzer


class ProductionCorrelation:
    """
    Service class for production correlation analysis.

    Provides capabilities for:
    - Weather-yield correlation analysis
    - Irrigation-yield relationship assessment
    - Production optimization recommendations
    - Impact prediction modeling
    """

    def __init__(self, db: Session):
        """Initialize with database session."""
        self.db = db

    def analyze_weather_yield_correlation(self,
                                         forecast_type: str = 'tbs',
                                         estate_id: Optional[int] = None,
                                         months_back: int = 12,
                                         lag_analysis: bool = True) -> Dict:
        """
        Analyze correlation between weather patterns and yield.

        Args:
            forecast_type: Type of forecast ('tbs', 'cpo', 'pk')
            estate_id: Optional estate ID filter
            months_back: Number of months to analyze
            lag_analysis: Whether to perform lag analysis

        Returns:
            Dictionary with correlation analysis results
        """
        try:
            # Get yield data
            yield_data = self._get_production_data(forecast_type, estate_id, months_back)

            if len(yield_data) < 6:
                return {
                    'status': 'insufficient_data',
                    'message': 'Need at least 6 months of data for correlation analysis',
                    'correlation': None
                }

            # Get weather data for same period
            weather_data = self._get_weather_data_for_period(months_back)

            # Calculate correlations
            correlations = self._calculate_weather_correlations(weather_data, yield_data)

            # Perform lag analysis if requested
            lag_results = {}
            if lag_analysis:
                lag_results = self._analyze_weather_lags(weather_data, yield_data)

            # Calculate correlation strength
            correlation_strength = self._assess_correlation_strength(correlations)

            # Generate insights
            insights = self._generate_correlation_insights(
                correlations, lag_results, forecast_type
            )

            return {
                'status': 'success',
                'correlation': {
                    'forecast_type': forecast_type,
                    'period_analyzed': months_back,
                    'data_points': len(yield_data),
                    'correlations': correlations,
                    'lag_analysis': lag_results,
                    'correlation_strength': correlation_strength,
                    'insights': insights,
                    'metadata': {
                        'estate_id': estate_id,
                        'analyzed_at': datetime.now().isoformat()
                    }
                }
            }

        except Exception as e:
            return {
                'status': 'error',
                'message': str(e),
                'correlation': None
            }

    def _get_production_data(self,
                            forecast_type: str,
                            estate_id: Optional[int],
                            months_back: int) -> List[Dict]:
        """Retrieve production data from database."""
        try:
            end_date = datetime.now()
            start_date = end_date - timedelta(days=months_back * 30)

            query = self.db.query(YieldEfficiency).filter(
                YieldEfficiency.production_date >= start_date,
                YieldEfficiency.production_date <= end_date
            )

            if estate_id:
                query = query.filter(YieldEfficiency.estate_id == estate_id)

            results = query.order_by(asc(YieldEfficiency.production_date)).all()

            # Aggregate to monthly data
            monthly_data = self._aggregate_to_monthly(results, forecast_type)

            return monthly_data

        except Exception as e:
            print(f"Error retrieving production data: {e}")
            return []

    def _aggregate_to_monthly(self, data: List[YieldEfficiency], forecast_type: str) -> List[Dict]:
        """Aggregate production data to monthly values."""
        monthly_buckets = {}

        for record in data:
            month_key = record.production_date.strftime('%Y-%m')

            if month_key not in monthly_buckets:
                monthly_buckets[month_key] = {
                    'date': record.production_date,
                    'tbs': 0,
                    'cpo': 0,
                    'pk': 0,
                    'count': 0
                }

            monthly_buckets[month_key]['tbs'] += record.ffb_process or 0
            monthly_buckets[month_key]['cpo'] += record.cpo_produce or 0
            monthly_buckets[month_key]['pk'] += record.pk_produce or 0
            monthly_buckets[month_key]['count'] += 1

        # Convert to list and select appropriate metric
        result = []
        for month_key in sorted(monthly_buckets.keys()):
            bucket = monthly_buckets[month_key]
            value = bucket.get(forecast_type.lower(), 0)
            result.append({
                'date': bucket['date'],
                'value': value
            })

        return result

    def _get_weather_data_for_period(self, months_back: int) -> List[Dict]:
        """
        Get weather data for specified period (simulated).

        In production, this would integrate with weather database or API.
        """
        try:
            weather_data = []
            end_date = datetime.now()

            for i in range(months_back * 30):
                date = end_date - timedelta(days=i)

                # Generate simulated weather data
                base_temp = 28 + 5 * statistics.sin(i * 0.05)
                temperature = base_temp + statistics.randint(-3, 3)

                # Simulate rainfall (seasonal pattern)
                month = date.month
                if month in [11, 12, 1, 2, 3]:  # Rainy season
                    rainfall = max(0, statistics.normalvariate(15, 12))
                else:  # Dry season
                    rainfall = max(0, statistics.normalvariate(5, 8))

                humidity = max(30, min(95, 70 - (rainfall * 0.5) + statistics.randint(-10, 10)))
                wind_speed = max(0, statistics.normalvariate(3, 2))

                weather_data.append({
                    'date': date,
                    'temperature': temperature,
                    'rainfall': rainfall,
                    'humidity': humidity,
                    'wind_speed': wind_speed
                })

            return list(reversed(weather_data))  # Return chronological

        except Exception as e:
            print(f"Error generating weather data: {e}")
            return []

    def _calculate_weather_correlations(self,
                                       weather_data: List[Dict],
                                       yield_data: List[Dict]) -> Dict:
        """Calculate correlations between weather metrics and yield."""
        try:
            # Aggregate weather data to monthly to match yield data
            monthly_weather = self._aggregate_weather_monthly(weather_data)

            if len(monthly_weather) != len(yield_data):
                return {}

            # Extract metric arrays
            temperatures = [w['temperature'] for w in monthly_weather]
            rainfalls = [w['rainfall'] for w in monthly_weather]
            humidities = [w['humidity'] for w in monthly_weather]
            wind_speeds = [w['wind_speed'] for w in monthly_weather]
            yields = [y['value'] for y in yield_data]

            analyzer = CorrelationAnalyzer()

            # Calculate correlations
            correlations = {
                'temperature': analyzer.calculate_weather_yield_correlation(
                    temperatures, yields
                ),
                'rainfall': analyzer.calculate_weather_yield_correlation(
                    rainfalls, yields
                ),
                'humidity': analyzer.calculate_weather_yield_correlation(
                    humidities, yields
                ),
                'wind_speed': analyzer.calculate_weather_yield_correlation(
                    wind_speeds, yields
                )
            }

            # Calculate combined weather score
            weather_scores = []
            for i in range(len(temperatures)):
                # Simple composite score (could be more sophisticated)
                temp_score = (temperatures[i] - 28) * -0.5  # Penalize extreme temps
                rain_score = min(rainfalls[i] / 20, 1) * 2  # Bonus for adequate rain
                humidity_score = (humidities[i] - 50) * 0.02  # Optimal around 70%
                wind_score = max(0, 5 - wind_speeds[i]) * 0.2  # Penalize high wind

                weather_scores.append(temp_score + rain_score + humidity_score + wind_score)

            combined_correlation = analyzer.calculate_weather_yield_correlation(
                weather_scores, yields
            )
            correlations['combined_weather'] = combined_correlation

            return correlations

        except Exception as e:
            print(f"Error calculating correlations: {e}")
            return {}

    def _aggregate_weather_monthly(self, weather_data: List[Dict]) -> List[Dict]:
        """Aggregate daily weather data to monthly averages."""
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

    def _analyze_weather_lags(self,
                             weather_data: List[Dict],
                             yield_data: List[Dict]) -> Dict:
        """Analyze optimal lags between weather and yield."""
        try:
            # Aggregate to monthly
            monthly_weather = self._aggregate_weather_monthly(weather_data)

            if len(monthly_weather) != len(yield_data):
                return {}

            temperatures = [w['temperature'] for w in monthly_weather]
            rainfalls = [w['rainfall'] for w in monthly_weather]
            humidities = [w['humidity'] for w in monthly_weather]
            yields = [y['value'] for y in yield_data]

            analyzer = CorrelationAnalyzer()

            # Find optimal lags (up to 3 months)
            temp_lag, temp_corr = analyzer.calculate_optimal_lag(
                temperatures, yields, max_lag_days=90
            )
            rain_lag, rain_corr = analyzer.calculate_optimal_lag(
                rainfalls, yields, max_lag_days=90
            )
            humidity_lag, humidity_corr = analyzer.calculate_optimal_lag(
                humidities, yields, max_lag_days=90
            )

            # Identify strongest correlation
            correlations = {
                'temperature': temp_corr,
                'rainfall': rain_corr,
                'humidity': humidity_corr
            }

            strongest_metric = max(correlations.keys(), key=lambda k: abs(correlations[k]))
            strongest_correlation = correlations[strongest_metric]

            return {
                'temperature': {
                    'lag_days': temp_lag,
                    'correlation': temp_corr,
                    'lag_months': round(temp_lag / 30, 1)
                },
                'rainfall': {
                    'lag_days': rain_lag,
                    'correlation': rain_corr,
                    'lag_months': round(rain_lag / 30, 1)
                },
                'humidity': {
                    'lag_days': humidity_lag,
                    'correlation': humidity_corr,
                    'lag_months': round(humidity_lag / 30, 1)
                },
                'strongest_correlation': {
                    'metric': strongest_metric,
                    'correlation': strongest_correlation,
                    'lag_days': locals()[f"{strongest_metric}_lag"]
                }
            }

        except Exception as e:
            print(f"Error analyzing lags: {e}")
            return {}

    def _assess_correlation_strength(self, correlations: Dict) -> Dict:
        """Assess overall correlation strength."""
        try:
            if not correlations:
                return {'overall': 'very_weak'}

            # Get absolute correlations
            abs_correlations = {k: abs(v) for k, v in correlations.items()}

            # Calculate average correlation
            avg_correlation = statistics.mean(abs_correlations.values())

            # Determine strength level
            if avg_correlation >= 0.8:
                strength = 'very_strong'
            elif avg_correlation >= 0.6:
                strength = 'strong'
            elif avg_correlation >= 0.4:
                strength = 'moderate'
            elif avg_correlation >= 0.2:
                strength = 'weak'
            else:
                strength = 'very_weak'

            # Find strongest individual correlation
            strongest_metric = max(abs_correlations.keys(), key=lambda k: abs_correlations[k])

            return {
                'overall': strength,
                'average_correlation': round(avg_correlation, 3),
                'strongest_metric': strongest_metric,
                'strongest_correlation': round(abs_correlations[strongest_metric], 3),
                'correlation_breakdown': {
                    k: 'strong' if abs(v) > 0.6 else 'moderate' if abs(v) > 0.3 else 'weak'
                    for k, v in abs_correlations.items()
                }
            }

        except Exception as e:
            print(f"Error assessing correlation strength: {e}")
            return {'overall': 'unknown'}

    def _generate_correlation_insights(self,
                                      correlations: Dict,
                                      lag_results: Dict,
                                      forecast_type: str) -> List[str]:
        """Generate insights from correlation analysis."""
        try:
            insights = []

            # Temperature insights
            temp_corr = correlations.get('temperature', 0)
            if abs(temp_corr) > 0.6:
                direction = 'positive' if temp_corr > 0 else 'negative'
                insights.append(
                    f"Temperature has {direction} impact on {forecast_type.upper()} yield "
                    f"(correlation: {temp_corr:.2f})"
                )

                if temp_corr > 0:
                    insights.append("  → Warmer temperatures generally improve yield")
                else:
                    insights.append("  → Cooler temperatures generally improve yield")

            # Rainfall insights
            rain_corr = correlations.get('rainfall', 0)
            if abs(rain_corr) > 0.6:
                direction = 'positive' if rain_corr > 0 else 'negative'
                insights.append(
                    f"Rainfall has {direction} impact on {forecast_type.upper()} yield "
                    f"(correlation: {rain_corr:.2f})"
                )

                if rain_corr > 0:
                    insights.append("  → Adequate rainfall is crucial for yield")
                else:
                    insights.append("  → Excessive rainfall may reduce yield")

            # Lag insights
            if lag_results:
                strongest = lag_results.get('strongest_correlation', {})
                metric = strongest.get('metric')
                lag_days = strongest.get('lag_days', 0)

                if metric and abs(strongest.get('correlation', 0)) > 0.5:
                    lag_months = round(lag_days / 30, 1)
                    insights.append(
                        f"{metric.title()} shows strongest correlation with {lag_months} month lag"
                    )

            # Combined weather insights
            combined_corr = correlations.get('combined_weather', 0)
            if abs(combined_corr) > 0.7:
                insights.append(
                    f"Weather conditions collectively have strong predictive power "
                    f"(correlation: {combined_corr:.2f})"
                )

            if not insights:
                insights.append("Weather correlations are moderate - other factors significantly influence yield")

            return insights

        except Exception as e:
            print(f"Error generating insights: {e}")
            return ["Error generating insights"]

    def predict_production_impact(self,
                                 weather_forecast: List[Dict],
                                 forecast_type: str = 'tbs',
                                 baseline_yield: Optional[float] = None) -> Dict:
        """
        Predict production impact based on weather forecast.

        Args:
            weather_forecast: Weather forecast data
            forecast_type: Type of forecast ('tbs', 'cpo', 'pk')
            baseline_yield: Optional baseline yield value

        Returns:
            Dictionary with impact predictions
        """
        try:
            if not weather_forecast:
                return {
                    'status': 'error',
                    'message': 'No weather forecast provided',
                    'impact': None
                }

            # Get baseline if not provided
            if baseline_yield is None:
                baseline_yield = self._get_baseline_yield(forecast_type)

            # Calculate impact for each forecast day
            daily_impacts = []
            cumulative_impact = 0

            for forecast in weather_forecast:
                # Use correlation-based impact calculation
                impact = self._calculate_daily_weather_impact(forecast, forecast_type)
                daily_impacts.append({
                    'date': forecast.get('date', ''),
                    'weather': forecast,
                    'impact_score': impact,
                    'adjusted_yield': baseline_yield * (1 + impact / 100)
                })
                cumulative_impact += impact

            # Calculate average impact
            avg_impact = cumulative_impact / len(daily_impacts) if daily_impacts else 0

            # Calculate total predicted impact
            predicted_yield = baseline_yield * (1 + avg_impact / 100)
            impact_amount = predicted_yield - baseline_yield

            # Classify impact
            impact_classification = self._classify_production_impact(avg_impact)

            # Generate recommendations
            recommendations = self._generate_impact_recommendations(daily_impacts, avg_impact)

            return {
                'status': 'success',
                'impact': {
                    'forecast_type': forecast_type,
                    'baseline_yield': baseline_yield,
                    'predicted_yield': round(predicted_yield, 2),
                    'impact_amount': round(impact_amount, 2),
                    'impact_percentage': round(avg_impact, 2),
                    'classification': impact_classification,
                    'daily_impacts': daily_impacts,
                    'recommendations': recommendations,
                    'confidence_level': self._calculate_prediction_confidence(len(weather_forecast))
                }
            }

        except Exception as e:
            return {
                'status': 'error',
                'message': str(e),
                'impact': None
            }

    def _get_baseline_yield(self, forecast_type: str) -> float:
        """Get baseline yield for forecast type."""
        # In production, would calculate from historical data
        # For now, return reasonable defaults
        baselines = {
            'tbs': 50000,  # kg per month
            'cpo': 9000,   # kg per month
            'pk': 1800     # kg per month
        }
        return baselines.get(forecast_type.lower(), 50000)

    def _calculate_daily_weather_impact(self,
                                       weather: Dict,
                                       forecast_type: str) -> float:
        """Calculate weather impact score for a single day."""
        try:
            impact = 0.0

            # Temperature impact
            temp = weather.get('temperature', 28)
            if temp > 35:
                impact -= 8  # Heat stress
            elif temp > 32:
                impact -= 4
            elif temp < 20:
                impact -= 6  # Cold stress
            elif 25 <= temp <= 30:
                impact += 2  # Optimal range

            # Rainfall impact
            rainfall = weather.get('rainfall', 0)
            if rainfall < 2:
                impact -= 3  # Dry conditions
            elif 5 <= rainfall <= 15:
                impact += 3  # Adequate rain
            elif rainfall > 40:
                impact -= 5  # Waterlogging
            elif rainfall > 25:
                impact -= 2

            # Humidity impact
            humidity = weather.get('humidity', 70)
            if humidity < 40:
                impact -= 2  # Heat stress
            elif 70 <= humidity <= 85:
                impact += 1  # Optimal range
            elif humidity > 90:
                impact -= 3  # Disease risk

            return impact

        except Exception:
            return 0.0

    def _classify_production_impact(self, impact_percentage: float) -> str:
        """Classify production impact level."""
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

    def _generate_impact_recommendations(self,
                                        daily_impacts: List[Dict],
                                        avg_impact: float) -> List[str]:
        """Generate recommendations based on production impact."""
        recommendations = []

        # Overall impact recommendations
        if avg_impact > 10:
            recommendations.append("Excellent weather conditions - expect above-average yield")
            recommendations.append("Consider optimizing harvest timing to maximize yield")
        elif avg_impact > 5:
            recommendations.append("Favorable weather conditions - monitor for peak performance")
        elif avg_impact < -10:
            recommendations.append("Poor weather conditions - implement stress mitigation measures")
            recommendations.append("Increase irrigation and monitoring frequency")
        elif avg_impact < -5:
            recommendations.append("Challenging weather - prepare for below-average yield")

        # Daily-specific recommendations
        high_impact_days = [d for d in daily_impacts if d['impact_score'] > 5]
        if high_impact_days:
            recommendations.append(f"Monitor closely on {len(high_impact_days)} high-impact days")

        low_impact_days = [d for d in daily_impacts if d['impact_score'] < -5]
        if low_impact_days:
            recommendations.append(f"Implement protective measures on {len(low_impact_days)} low-impact days")

        if not recommendations:
            recommendations.append("Weather conditions are within normal variation")

        return recommendations

    def _calculate_prediction_confidence(self, forecast_days: int) -> str:
        """Calculate prediction confidence based on forecast length."""
        if forecast_days >= 14:
            return 'high'
        elif forecast_days >= 7:
            return 'medium'
        else:
            return 'low'

    def optimize_production_with_weather(self,
                                        target_yield: float,
                                        weather_forecast: List[Dict],
                                        forecast_type: str = 'tbs') -> Dict:
        """
        Optimize production strategy based on weather forecast.

        Args:
            target_yield: Target production yield
            weather_forecast: Weather forecast data
            forecast_type: Type of forecast ('tbs', 'cpo', 'pk')

        Returns:
            Dictionary with optimization recommendations
        """
        try:
            # Predict production with current weather
            impact_result = self.predict_production_impact(
                weather_forecast, forecast_type
            )

            if impact_result['status'] != 'success':
                return impact_result

            predicted_yield = impact_result['impact']['predicted_yield']
            yield_gap = target_yield - predicted_yield

            # Generate optimization strategies
            strategies = []

            if yield_gap > 0:
                strategies.append({
                    'strategy': 'irrigation_enhancement',
                    'description': 'Increase irrigation during dry periods',
                    'estimated_impact': '5-10% yield improvement',
                    'priority': 'high' if yield_gap > target_yield * 0.2 else 'medium'
                })

                strategies.append({
                    'strategy': 'nutrient_supplementation',
                    'description': 'Apply additional nutrients during stress periods',
                    'estimated_impact': '3-7% yield improvement',
                    'priority': 'medium'
                })

                strategies.append({
                    'strategy': 'pest_disease_monitoring',
                    'description': 'Intensify monitoring during high-risk weather',
                    'estimated_impact': 'Prevent 5-15% loss',
                    'priority': 'high'
                })

                strategies.append({
                    'strategy': 'harvest_optimization',
                    'description': 'Adjust harvest timing to weather patterns',
                    'estimated_impact': '2-5% yield improvement',
                    'priority': 'medium'
                })
            else:
                strategies.append({
                    'strategy': 'cost_optimization',
                    'description': 'Reduce input costs as yield target will be exceeded',
                    'estimated_impact': '10-20% cost reduction',
                    'priority': 'high'
                })

            # Calculate overall feasibility
            max_potential_improvement = sum(
                float(s['estimated_impact'].split('%')[0].split('-')[-1])
                for s in strategies if '%' in s['estimated_impact']
            )

            feasible = yield_gap <= (target_yield * max_potential_improvement / 100)

            return {
                'status': 'success',
                'optimization': {
                    'target_yield': target_yield,
                    'predicted_yield': round(predicted_yield, 2),
                    'yield_gap': round(yield_gap, 2),
                    'feasible': feasible,
                    'strategies': strategies,
                    'weather_analysis': impact_result['impact'],
                    'priority_recommendations': [
                        s for s in strategies if s['priority'] == 'high'
                    ]
                }
            }

        except Exception as e:
            return {
                'status': 'error',
                'message': str(e)
            }
