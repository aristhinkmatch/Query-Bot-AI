"""
Forecasting Agent - Task 9 (Enhanced with Thinking Mode)
Palm Plantation Intelligence System

This module provides a conversational interface for production forecasting,
integrating time series analysis, scenario planning, and strategic recommendations.
Enhanced with Qwen3-235B thinking mode for complex forecasting queries.
"""

from datetime import datetime, timedelta
from typing import Dict, List, Optional
from sqlalchemy.orm import Session

from services.time_series_analyzer import TimeSeriesAnalyzer
from services.scenario_planner import ScenarioPlanner
from services.thinking_mode_processor import ThinkingModeProcessor, ForecastRequest
from services.forecast_validator import ForecastValidator
from models.yield_efficiency import YieldEfficiency
from models.forecast_models import ProductionForecast, SeasonalPattern
from tools.forecasting_tools import ForecastFormatter


class ForecastingAgent:
    """
    Conversational agent for production forecasting.

    Provides natural language interface for:
    - Short-term and long-term production forecasting
    - Scenario analysis and planning
    - Strategic recommendations
    - What-if analysis
    - Historical trend analysis
    """

    def __init__(self, db: Session):
        """Initialize with database session."""
        self.db = db
        self.time_series_analyzer = TimeSeriesAnalyzer(db)
        self.scenario_planner = ScenarioPlanner(db)
        self.thinking_processor = ThinkingModeProcessor()
        self.forecast_validator = ForecastValidator()
        self.thinking_mode_enabled = True

    def get_forecast_summary(self,
                            forecast_type: str = 'tbs',
                            periods: int = 12,
                            estate_id: Optional[int] = None,
                            include_scenarios: bool = True) -> Dict:
        """
        Get comprehensive forecast summary.

        Args:
            forecast_type: Type of forecast ('tbs', 'cpo', 'pk')
            periods: Number of periods to forecast (months)
            estate_id: Optional estate ID filter
            include_scenarios: Whether to include scenario analysis

        Returns:
            Dictionary with forecast summary and metadata
        """
        try:
            # Validate forecast type
            valid_types = ['tbs', 'cpo', 'pk']
            if forecast_type.lower() not in valid_types:
                return {
                    'status': 'error',
                    'message': f'Invalid forecast type. Must be one of: {valid_types}',
                    'summary': None
                }

            # Get comprehensive forecast
            forecast_result = self.time_series_analyzer.generate_forecast(
                forecast_type, periods, estate_id, include_seasonal=True, include_trend=True
            )

            if forecast_result['status'] != 'success':
                return forecast_result

            forecast_data = forecast_result['forecast']

            # Generate scenarios if requested
            scenarios_data = None
            if include_scenarios:
                scenarios_result = self.scenario_planner.generate_scenarios(
                    forecast_data, estate_id
                )
                if scenarios_result['status'] == 'success':
                    scenarios_data = scenarios_result['scenarios']

            # Get strategic recommendations
            recommendations = None
            if scenarios_data:
                rec_result = self.scenario_planner.get_strategic_recommendations(
                    forecast_type, scenarios_data, estate_id
                )
                if rec_result['status'] == 'success':
                    recommendations = rec_result['recommendations']

            # Compile comprehensive summary
            summary = {
                'forecast': forecast_data,
                'scenarios': scenarios_data,
                'recommendations': recommendations,
                'metadata': {
                    'forecast_type': forecast_type,
                    'periods': periods,
                    'estate_id': estate_id,
                    'generated_at': datetime.now().isoformat(),
                    'confidence_level': '95%'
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

    def get_historical_trends(self,
                             forecast_type: str = 'tbs',
                             months_back: int = 24,
                             estate_id: Optional[int] = None) -> Dict:
        """
        Analyze historical production trends.

        Args:
            forecast_type: Type of forecast ('tbs', 'cpo', 'pk')
            months_back: Number of months to analyze
            estate_id: Optional estate ID filter

        Returns:
            Dictionary with trend analysis
        """
        try:
            # Get historical data
            historical_data = self.time_series_analyzer.get_historical_data(
                forecast_type, estate_id, months_back
            )

            if not historical_data:
                return {
                    'status': 'error',
                    'message': 'No historical data found for analysis',
                    'trends': None
                }

            # Analyze trends
            trend_result = self.time_series_analyzer.analyze_trend(
                forecast_type, estate_id, months_back
            )

            # Detect seasonal patterns
            seasonal_result = self.time_series_analyzer.detect_seasonal_patterns(
                forecast_type, estate_id
            )

            # Compile trends summary
            trends_summary = {
                'historical_data': historical_data,
                'trend_analysis': trend_result.get('trend'),
                'seasonal_pattern': seasonal_result.get('pattern'),
                'metadata': {
                    'forecast_type': forecast_type,
                    'periods_analyzed': len(historical_data),
                    'date_range': {
                        'start': historical_data[0]['date'].isoformat() if historical_data else None,
                        'end': historical_data[-1]['date'].isoformat() if historical_data else None
                    }
                }
            }

            return {
                'status': 'success',
                'trends': trends_summary
            }

        except Exception as e:
            return {
                'status': 'error',
                'message': str(e),
                'trends': None
            }

    def forecast_with_confidence_intervals(self,
                                          forecast_type: str,
                                          periods: int = 12,
                                          estate_id: Optional[int] = None,
                                          confidence_level: float = 0.95) -> Dict:
        """
        Generate forecast with confidence intervals.

        Args:
            forecast_type: Type of forecast ('tbs', 'cpo', 'pk')
            periods: Number of periods to forecast
            estate_id: Optional estate ID filter
            confidence_level: Confidence level (0.80, 0.95, 0.99)

        Returns:
            Dictionary with forecast and confidence intervals
        """
        try:
            # Generate base forecast
            forecast_result = self.time_series_analyzer.generate_forecast(
                forecast_type, periods, estate_id, include_seasonal=True, include_trend=True
            )

            if forecast_result['status'] != 'success':
                return forecast_result

            forecast_data = forecast_result['forecast']
            base_values = forecast_data['base_forecast']

            # Get historical data for residual calculation
            historical_data = self.time_series_analyzer.get_historical_data(
                forecast_type, estate_id, 36
            )
            historical_values = [item['value'] for item in historical_data]

            # Calculate residuals
            residuals = []
            if len(historical_values) >= len(base_values):
                for i in range(len(base_values)):
                    actual = historical_values[-(len(base_values) - i)]
                    predicted = base_values[i]
                    residuals.append(actual - predicted)
            else:
                # Use full historical data
                for i in range(min(len(historical_values), len(base_values))):
                    actual = historical_values[i]
                    predicted = base_values[i]
                    residuals.append(actual - predicted)

            # Calculate confidence intervals
            from tools.forecasting_tools import ForecastEvaluator
            lower_bounds, upper_bounds = ForecastEvaluator.calculate_confidence_intervals(
                base_values, residuals, confidence_level
            )

            # Compile result
            result = {
                'forecast': {
                    'type': forecast_type,
                    'periods': periods,
                    'estate_id': estate_id,
                    'confidence_level': f'{int(confidence_level * 100)}%',
                    'base_forecast': base_values,
                    'confidence_intervals': {
                        'lower_bound': lower_bounds,
                        'upper_bound': upper_bounds
                    }
                },
                'metadata': {
                    'generated_at': datetime.now().isoformat(),
                    'historical_periods_used': len(historical_values),
                    'residual_std': forecast_data['metadata']['residual_std'],
                    'forecast_quality': self._assess_forecast_quality(len(residuals))
                }
            }

            return {
                'status': 'success',
                'result': result
            }

        except Exception as e:
            return {
                'status': 'error',
                'message': str(e),
                'result': None
            }

    def _assess_forecast_quality(self, residual_count: int) -> str:
        """Assess forecast quality based on residual count."""
        if residual_count >= 24:
            return 'high'
        elif residual_count >= 12:
            return 'medium'
        elif residual_count >= 6:
            return 'low'
        else:
            return 'very_low'

    def compare_scenarios(self,
                         forecast_type: str,
                         periods: int = 12,
                         estate_id: Optional[int] = None) -> Dict:
        """
        Compare different forecast scenarios.

        Args:
            forecast_type: Type of forecast ('tbs', 'cpo', 'pk')
            periods: Number of periods to forecast
            estate_id: Optional estate ID filter

        Returns:
            Dictionary with scenario comparison
        """
        try:
            # Get base forecast
            forecast_result = self.time_series_analyzer.generate_forecast(
                forecast_type, periods, estate_id, include_seasonal=True, include_trend=True
            )

            if forecast_result['status'] != 'success':
                return forecast_result

            forecast_data = forecast_result['forecast']

            # Generate scenarios
            scenarios_result = self.scenario_planner.generate_scenarios(
                forecast_data, estate_id
            )

            if scenarios_result['status'] != 'success':
                return scenarios_result

            scenarios_data = scenarios_result['scenarios']

            # Calculate scenario comparison metrics
            scenario_comparison = self._calculate_scenario_comparison(scenarios_data)

            return {
                'status': 'success',
                'comparison': {
                    'forecast_type': forecast_type,
                    'scenarios': scenarios_data,
                    'comparison_metrics': scenario_comparison,
                    'metadata': {
                        'generated_at': datetime.now().isoformat(),
                        'periods': periods
                    }
                }
            }

        except Exception as e:
            return {
                'status': 'error',
                'message': str(e),
                'comparison': None
            }

    def _calculate_scenario_comparison(self, scenarios_data: Dict) -> Dict:
        """Calculate comparison metrics between scenarios."""
        try:
            scenarios = scenarios_data.get('scenarios', {})
            metadata = scenarios_data.get('metadata', {})

            comparison = {
                'scenario_spreads': {},
                'scenario_rankings': {},
                'probability_analysis': {}
            }

            # Calculate spreads (difference between max and min)
            for scenario_name, values in scenarios.items():
                if values:
                    comparison['scenario_spreads'][scenario_name] = {
                        'min': min(values),
                        'max': max(values),
                        'average': statistics.mean(values),
                        'range': max(values) - min(values)
                    }

            # Rank scenarios by average value
            avg_values = [(name, statistics.mean(vals)) for name, vals in scenarios.items() if vals]
            avg_values.sort(key=lambda x: x[1], reverse=True)

            for i, (scenario_name, avg_val) in enumerate(avg_values):
                comparison['scenario_rankings'][scenario_name] = {
                    'rank': i + 1,
                    'average_value': avg_val
                }

            # Probability analysis
            base_values = scenarios_data.get('base_forecast', [])
            if base_values:
                for i in range(len(base_values)):
                    period_values = [scenarios[scen][i] for scen in scenarios if i < len(scenarios[scen])]
                    if period_values:
                        period_min = min(period_values)
                        period_max = max(period_values)
                        comparison['probability_analysis'][f'period_{i+1}'] = {
                            'min': period_min,
                            'max': period_max,
                            'spread': period_max - period_min
                        }

            return comparison

        except Exception as e:
            print(f"Error calculating scenario comparison: {e}")
            return {}

    def perform_what_if_analysis(self,
                                forecast_type: str,
                                changes: Dict,
                                periods: int = 12,
                                estate_id: Optional[int] = None) -> Dict:
        """
        Perform what-if analysis with specified changes.

        Args:
            forecast_type: Type of forecast ('tbs', 'cpo', 'pk')
            changes: Dictionary of changes to apply
            periods: Number of periods to forecast
            estate_id: Optional estate ID filter

        Returns:
            Dictionary with what-if analysis results
        """
        try:
            # Get base forecast
            forecast_result = self.time_series_analyzer.generate_forecast(
                forecast_type, periods, estate_id, include_seasonal=True, include_trend=True
            )

            if forecast_result['status'] != 'success':
                return forecast_result

            forecast_data = forecast_result['forecast']

            # Generate scenarios from base forecast
            scenarios_result = self.scenario_planner.generate_scenarios(
                forecast_data, estate_id
            )

            if scenarios_result['status'] != 'success':
                return scenarios_result

            scenarios_data = scenarios_result['scenarios']

            # Perform what-if analysis
            what_if_result = self.scenario_planner.perform_what_if_analysis(
                scenarios_data, changes
            )

            return what_if_result

        except Exception as e:
            return {
                'status': 'error',
                'message': str(e),
                'what_if': None
            }

    def get_long_term_outlook(self,
                             forecast_type: str,
                             years: int = 3,
                             estate_id: Optional[int] = None) -> Dict:
        """
        Get long-term strategic outlook.

        Args:
            forecast_type: Type of forecast ('tbs', 'cpo', 'pk')
            years: Number of years for outlook
            estate_id: Optional estate ID filter

        Returns:
            Dictionary with long-term outlook
        """
        try:
            # Generate long-term outlook
            outlook_result = self.scenario_planner.generate_long_term_outlook(
                forecast_type, years, estate_id
            )

            return outlook_result

        except Exception as e:
            return {
                'status': 'error',
                'message': str(e),
                'outlook': None
            }

    def format_forecast_report(self, forecast_data: Dict) -> str:
        """
        Format forecast data as a readable report.

        Args:
            forecast_data: Forecast data dictionary

        Returns:
            Formatted report string
        """
        try:
            return ForecastFormatter.format_forecast_report(forecast_data)

        except Exception as e:
            return f"Error formatting forecast report: {str(e)}"

    def format_accuracy_report(self, accuracy_data: Dict) -> str:
        """
        Format accuracy metrics as a readable report.

        Args:
            accuracy_data: Accuracy data dictionary

        Returns:
            Formatted report string
        """
        try:
            return ForecastFormatter.format_accuracy_report(accuracy_data)

        except Exception as e:
            return f"Error formatting accuracy report: {str(e)}"

    def save_forecast(self,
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
            return self.time_series_analyzer.save_forecast_to_db(
                forecast_data, estate_id, forecast_type
            )

        except Exception as e:
            print(f"Error saving forecast: {e}")
            return None

    def get_forecast_insights(self,
                             forecast_type: str,
                             periods: int = 12,
                             estate_id: Optional[int] = None) -> Dict:
        """
        Get key insights from forecast analysis.

        Args:
            forecast_type: Type of forecast ('tbs', 'cpo', 'pk')
            periods: Number of periods to forecast
            estate_id: Optional estate ID filter

        Returns:
            Dictionary with key insights
        """
        try:
            # Get comprehensive forecast
            forecast_summary = self.get_forecast_summary(
                forecast_type, periods, estate_id, include_scenarios=True
            )

            if forecast_summary['status'] != 'success':
                return forecast_summary

            summary = forecast_summary['summary']
            forecast_data = summary['forecast']
            scenarios_data = summary['scenarios']

            insights = {
                'key_insights': [],
                'alerts': [],
                'recommendations': [],
                'summary': {}
            }

            # Extract key insights from forecast
            base_values = forecast_data['base_forecast']
            if base_values:
                avg_forecast = statistics.mean(base_values)
                latest_forecast = base_values[-1]

                insights['key_insights'].append({
                    'type': 'forecast_average',
                    'insight': f'Average {forecast_type.upper()} forecast over next {periods} months: {avg_forecast:,.0f}',
                    'value': avg_forecast
                })

                # Check for trends
                if len(base_values) >= 6:
                    recent_avg = statistics.mean(base_values[-6:])
                    earlier_avg = statistics.mean(base_values[:6])
                    trend_change = ((recent_avg - earlier_avg) / earlier_avg * 100) if earlier_avg > 0 else 0

                    if abs(trend_change) > 10:
                        direction = 'increasing' if trend_change > 0 else 'decreasing'
                        insights['key_insights'].append({
                            'type': 'trend',
                            'insight': f'{forecast_type.upper()} forecast is {direction} by {abs(trend_change):.1f}% in recent periods',
                            'trend_change': trend_change
                        })

            # Extract alerts from scenarios
            if scenarios_data:
                scenarios = scenarios_data['scenarios']
                scenario_averages = scenarios_data.get('metadata', {}).get('scenario_averages', {})

                conservative = scenario_averages.get('conservative', 0)
                optimistic = scenario_averages.get('optimistic', 0)

                if optimistic > conservative * 1.3:
                    insights['alerts'].append({
                        'level': 'info',
                        'message': f'High variability detected - Optimistic scenario is {((optimistic/conservative - 1) * 100):.1f}% higher than conservative'
                    })

            # Extract recommendations
            recommendations = summary.get('recommendations', {})
            if recommendations:
                all_recs = (
                    recommendations.get('production_recommendations', []) +
                    recommendations.get('capacity_recommendations', []) +
                    recommendations.get('investment_recommendations', []) +
                    recommendations.get('risk_mitigation', [])
                )

                high_priority = [r for r in all_recs if r.get('priority') == 'high']
                insights['recommendations'] = high_priority[:5]  # Top 5 high priority

            # Summary statistics
            insights['summary'] = {
                'forecast_type': forecast_type,
                'periods': periods,
                'estate_id': estate_id,
                'key_insights_count': len(insights['key_insights']),
                'alerts_count': len(insights['alerts']),
                'recommendations_count': len(insights['recommendations'])
            }

            return {
                'status': 'success',
                'insights': insights
            }

        except Exception as e:
            return {
                'status': 'error',
                'message': str(e),
                'insights': None
            }

    async def process_with_thinking_mode(self, query: str) -> Dict:
        """
        Process complex forecasting query using Qwen3-235B thinking mode.

        Args:
            query: Natural language forecasting query

        Returns:
            Dictionary with thinking mode analysis and forecasts
        """
        try:
            # Extract forecast period from query
            import re
            forecast_period = 90  # default
            period_match = re.search(r'(\d+)\s*(day|month|week)', query.lower())
            if period_match:
                value = int(period_match.group(1))
                unit = period_match.group(2)
                if 'day' in unit:
                    forecast_period = value
                elif 'month' in unit:
                    forecast_period = value * 30
                elif 'week' in unit:
                    forecast_period = value * 7

            # Process with thinking mode
            result = await self.thinking_processor.process_complex_query(
                query=query,
                forecast_period=forecast_period,
                include_strategic_analysis=True
            )

            if result['status'] != 'success':
                return result

            # Validate forecasts
            scenarios = result.get('forecast_results', {}).get('scenarios', [])
            if scenarios:
                validation_result = await self.forecast_validator.validate_forecast(
                    scenarios, forecast_period
                )
                result['validation'] = validation_result.to_dict()

            # Format thinking trace for display
            thinking_trace = self.thinking_processor.get_thinking_trace(
                query, result
            )
            result['formatted_thinking_trace'] = thinking_trace

            return {
                'status': 'success',
                'query': query,
                'thinking_mode_result': result,
                'response': {
                    'message': 'Complex forecasting analysis completed with thinking mode',
                    'forecast_period': forecast_period,
                    'scenarios': result.get('forecast_results', {}).get('scenarios', []),
                    'insights': result.get('insights_and_recommendations', {}).get('insights', []),
                    'recommendations': result.get('insights_and_recommendations', {}).get('strategic_recommendations', []),
                    'executive_summary': result.get('executive_summary', ''),
                    'confidence': result.get('thinking_process', {}).get('metrics', {}).get('confidence_score', 0)
                }
            }

        except Exception as e:
            return {
                'status': 'error',
                'message': str(e),
                'query': query,
                'response': None
            }

    async def forecast_with_confidence_intervals(
        self,
        query: str,
        confidence_levels: List[float] = None
    ) -> Dict:
        """
        Generate forecast with confidence intervals using thinking mode.

        Args:
            query: Forecasting query
            confidence_levels: Confidence levels to calculate

        Returns:
            Dictionary with forecasts and confidence intervals
        """
        try:
            if confidence_levels is None:
                confidence_levels = [0.8, 0.9, 0.95]

            # Process with thinking mode
            result = await self.thinking_processor.process_complex_query(
                query=query,
                forecast_period=90,
                include_strategic_analysis=True
            )

            if result['status'] != 'success':
                return result

            # Extract forecast scenarios
            scenarios = result.get('forecast_results', {}).get('scenarios', [])
            period_forecasts = result.get('forecast_results', {}).get('period_forecasts', {})

            # Calculate confidence intervals
            confidence_intervals = {}
            for period, forecasts in period_forecasts.items():
                confidence_intervals[period] = {}
                for scenario_type, forecast_data in forecasts.items():
                    forecast_value = forecast_data['forecast']
                    confidence = forecast_data['confidence']

                    # Calculate interval bounds
                    # Assuming normal distribution, 95% CI = forecast ± 1.96 * std_error
                    std_error = forecast_value * (1 - confidence) / 1.96 if confidence > 0 else forecast_value * 0.1
                    margin = 1.96 * std_error

                    confidence_intervals[period][scenario_type] = {
                        'forecast': forecast_value,
                        'confidence': confidence,
                        'lower_bound': round(forecast_value - margin, 2),
                        'upper_bound': round(forecast_value + margin, 2)
                    }

            return {
                'status': 'success',
                'query': query,
                'confidence_levels': confidence_levels,
                'scenarios': [s.to_dict() for s in scenarios],
                'confidence_intervals': confidence_intervals,
                'executive_summary': result.get('executive_summary', ''),
                'thinking_process': result.get('thinking_process', {})
            }

        except Exception as e:
            return {
                'status': 'error',
                'message': str(e),
                'query': query,
                'response': None
            }

    async def validate_forecast_accuracy(self, forecast_result: Dict) -> Dict:
        """
        Validate forecast accuracy using statistical methods.

        Args:
            forecast_result: Forecast result from thinking mode

        Returns:
            Dictionary with validation results
        """
        try:
            scenarios = forecast_result.get('thinking_mode_result', {}).get(
                'forecast_results', {}
            ).get('scenarios', [])

            if not scenarios:
                return {
                    'status': 'error',
                    'message': 'No scenarios to validate'
                }

            # Perform validation
            validation_result = await self.forecast_validator.validate_forecast(
                scenarios, 90
            )

            return {
                'status': 'success',
                'validation_report': validation_result.to_dict(),
                'is_reliable': validation_result.is_forecast_reliable,
                'overall_score': validation_result.overall_score,
                'recommendations': validation_result.recommendations
            }

        except Exception as e:
            return {
                'status': 'error',
                'message': str(e),
                'validation_report': None
            }

    def get_thinking_mode_status(self) -> Dict:
        """Get thinking mode status and capabilities."""
        try:
            thinking_stats = self.thinking_processor.get_thinking_statistics()
            scenario_stats = self.scenario_planner.get_thinking_mode_statistics()

            return {
                'status': 'success',
                'thinking_mode_enabled': self.thinking_mode_enabled,
                'capabilities': {
                    'complex_forecasting': True,
                    'multi_scenario_analysis': True,
                    'confidence_intervals': True,
                    'strategic_recommendations': True,
                    'thinking_trace': True,
                    'what_if_analysis': True,
                    'validation': True
                },
                'statistics': {
                    'thinking_processing': thinking_stats,
                    'scenario_planning': scenario_stats
                },
                'supported_periods': ['30 days', '60 days', '90 days', '6 months', '1 year'],
                'supported_scenarios': ['conservative', 'likely', 'optimistic']
            }

        except Exception as e:
            return {
                'status': 'error',
                'message': str(e),
                'thinking_mode_enabled': self.thinking_mode_enabled
            }

    def handle_natural_language_query(self, query: str) -> Dict:
        """
        Handle natural language query for forecasting.

        Args:
            query: Natural language query string

        Returns:
            Dictionary with response
        """
        try:
            query_lower = query.lower()

            # Parse query to determine intent
            if 'forecast' in query_lower or 'predict' in query_lower:
                # Extract forecast type
                forecast_type = 'tbs'
                if 'cpo' in query_lower:
                    forecast_type = 'cpo'
                elif 'pk' in query_lower:
                    forecast_type = 'pk'

                # Extract periods
                periods = 12  # default
                import re
                period_match = re.search(r'(\d+)\s*(month|period|year)', query_lower)
                if period_match:
                    periods = int(period_match.group(1))
                    if 'year' in period_match.group(2):
                        periods *= 12

                # Get forecast
                return self.get_forecast_summary(forecast_type, periods, None, True)

            elif 'trend' in query_lower or 'historical' in query_lower:
                # Extract forecast type
                forecast_type = 'tbs'
                if 'cpo' in query_lower:
                    forecast_type = 'cpo'
                elif 'pk' in query_lower:
                    forecast_type = 'pk'

                # Extract months back
                months_back = 24  # default
                import re
                months_match = re.search(r'(\d+)\s*month', query_lower)
                if months_match:
                    months_back = int(months_match.group(1))

                return self.get_historical_trends(forecast_type, months_back, None)

            elif 'scenario' in query_lower or 'what if' in query_lower:
                # Extract forecast type
                forecast_type = 'tbs'
                if 'cpo' in query_lower:
                    forecast_type = 'cpo'
                elif 'pk' in query_lower:
                    forecast_type = 'pk'

                return self.compare_scenarios(forecast_type, 12, None)

            elif 'long term' in query_lower or 'outlook' in query_lower:
                # Extract forecast type
                forecast_type = 'tbs'
                if 'cpo' in query_lower:
                    forecast_type = 'cpo'
                elif 'pk' in query_lower:
                    forecast_type = 'pk'

                # Extract years
                years = 3  # default
                import re
                years_match = re.search(r'(\d+)\s*year', query_lower)
                if years_match:
                    years = int(years_match.group(1))

                return self.get_long_term_outlook(forecast_type, years, None)

            elif 'thinking' in query_lower or 'complex' in query_lower or 'analyze' in query_lower:
                return self.process_with_thinking_mode(query)

            else:
                return {
                    'status': 'error',
                    'message': 'Unable to parse query. Try asking about "forecast", "trend", "scenario", or "outlook"',
                    'response': None
                }

        except Exception as e:
            return {
                'status': 'error',
                'message': str(e),
                'response': None
            }
