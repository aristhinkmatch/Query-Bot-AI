"""
Scenario Planner - Task 9 (Enhanced with Thinking Mode)
Palm Plantation Intelligence System

This module provides scenario planning capabilities for production forecasting,
including what-if analysis, strategic planning, and recommendation generation.
Enhanced with Qwen3-235B thinking mode for complex multi-variable analysis.
"""

from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
import statistics
from sqlalchemy.orm import Session

from models.yield_efficiency import YieldEfficiency
from tools.forecasting_tools import (
    ScenarioGenerator,
    ForecastEvaluator,
    ForecastFormatter
)
from llm.qwen3_235b_client import ForecastScenario, AnalysisResult
from services.thinking_mode_processor import (
    ThinkingModeProcessor,
    ForecastRequest,
    ScenarioConfiguration
)


class ScenarioPlanner:
    """
    Service class for scenario planning and strategic forecasting.

    Provides capabilities for:
    - Multiple scenario generation (conservative, likely, optimistic)
    - What-if analysis
    - Strategic planning recommendations
    - Long-term outlook generation
    - Resource allocation planning
    """

    def __init__(self, db: Session):
        """Initialize with database session."""
        self.db = db
        self.thinking_processor = ThinkingModeProcessor()
        self.thinking_mode_enabled = True

    def generate_scenarios(self,
                          base_forecast: Dict,
                          estate_id: Optional[int] = None) -> Dict:
        """
        Generate multiple forecast scenarios from base forecast.

        Args:
            base_forecast: Base forecast dictionary with values
            estate_id: Optional estate ID filter

        Returns:
            Dictionary with scenario forecasts
        """
        try:
            # Extract base forecast values
            base_values = base_forecast.get('base_forecast', [])
            if not base_values:
                return {
                    'status': 'error',
                    'message': 'No base forecast values provided',
                    'scenarios': None
                }

            # Calculate historical variability for scenario generation
            historical_std = self._calculate_historical_variability(
                base_forecast.get('type', 'tbs'),
                estate_id
            )

            # Generate scenarios for each period
            scenario_forecasts = {
                'conservative': [],
                'most_likely': [],
                'optimistic': [],
                'pessimistic': [],
                'best_case': []
            }

            for value in base_values:
                # Generate scenarios for this period
                period_scenarios = ScenarioGenerator.generate_scenarios(
                    value, historical_std
                )

                for scenario_name in scenario_forecasts.keys():
                    scenario_forecasts[scenario_name].append(
                        period_scenarios.get(scenario_name, value)
                    )

            # Calculate scenario probabilities
            scenarios_metadata = self._calculate_scenario_metadata(
                scenario_forecasts, base_values
            )

            return {
                'status': 'success',
                'scenarios': {
                    'forecast_type': base_forecast.get('type'),
                    'periods': len(base_values),
                    'scenarios': scenario_forecasts,
                    'base_forecast': base_values,
                    'metadata': scenarios_metadata,
                    'historical_variability': historical_std
                }
            }

        except Exception as e:
            return {
                'status': 'error',
                'message': str(e),
                'scenarios': None
            }

    def _calculate_historical_variability(self,
                                         forecast_type: str,
                                         estate_id: Optional[int]) -> float:
        """Calculate historical standard deviation for scenario generation."""
        try:
            # Get 24 months of historical data
            end_date = datetime.now()
            start_date = end_date - timedelta(days=730)

            query = self.db.query(YieldEfficiency).filter(
                YieldEfficiency.production_date >= start_date,
                YieldEfficiency.production_date <= end_date
            )

            if estate_id:
                query = query.filter(YieldEfficiency.estate_id == estate_id)

            results = query.all()

            if len(results) < 2:
                return 0.0

            # Extract values based on forecast type
            if forecast_type.lower() == 'tbs':
                values = [r.ffb_process or 0 for r in results]
            elif forecast_type.lower() == 'cpo':
                values = [r.cpo_produce or 0 for r in results]
            elif forecast_type.lower() == 'pk':
                values = [r.pk_produce or 0 for r in results]
            else:
                values = [r.ffb_process or 0 for r in results]

            # Calculate coefficient of variation
            mean_val = statistics.mean(values)
            std_val = statistics.stdev(values) if len(values) > 1 else 0

            if mean_val > 0:
                return std_val  # Return absolute standard deviation

            return std_val

        except Exception as e:
            print(f"Error calculating historical variability: {e}")
            return 0.0

    def _calculate_scenario_metadata(self,
                                    scenarios: Dict[str, List[float]],
                                    base_values: List[float]) -> Dict:
        """Calculate metadata for scenarios."""
        try:
            metadata = {
                'scenario_ranges': {},
                'scenario_averages': {},
                'scenario_percentiles': {}
            }

            for scenario_name, values in scenarios.items():
                if values:
                    metadata['scenario_ranges'][scenario_name] = {
                        'min': min(values),
                        'max': max(values),
                        'range': max(values) - min(values)
                    }
                    metadata['scenario_averages'][scenario_name] = statistics.mean(values)

                    # Calculate percentiles
                    sorted_vals = sorted(values)
                    n = len(sorted_vals)
                    metadata['scenario_percentiles'][scenario_name] = {
                        'p10': sorted_vals[int(n * 0.1)] if n > 0 else 0,
                        'p50': sorted_vals[int(n * 0.5)] if n > 0 else 0,
                        'p90': sorted_vals[int(n * 0.9)] if n > 0 else 0
                    }

            # Calculate base forecast stats
            if base_values:
                metadata['base_forecast_stats'] = {
                    'average': statistics.mean(base_values),
                    'total': sum(base_values),
                    'growth_rate': self._calculate_growth_rate(base_values)
                }

            return metadata

        except Exception as e:
            print(f"Error calculating scenario metadata: {e}")
            return {}

    def _calculate_growth_rate(self, values: List[float]) -> float:
        """Calculate average growth rate from values."""
        if len(values) < 2:
            return 0.0

        growth_rates = []
        for i in range(1, len(values)):
            if values[i-1] != 0:
                growth_rate = (values[i] - values[i-1]) / values[i-1] * 100
                growth_rates.append(growth_rate)

        return statistics.mean(growth_rates) if growth_rates else 0.0

    def perform_what_if_analysis(self,
                                 scenario: Dict,
                                 changes: Dict) -> Dict:
        """
        Perform what-if analysis with specified changes.

        Args:
            scenario: Base scenario dictionary
            changes: Dictionary of changes to apply (e.g., {'cpo_yield': +5, 'tbs_volume': -10})

        Returns:
            Dictionary with what-if analysis results
        """
        try:
            base_scenarios = scenario.get('scenarios', {})
            base_metadata = scenario.get('metadata', {})

            # Apply changes to scenarios
            modified_scenarios = {}
            impacts = {}

            for scenario_name, values in base_scenarios.items():
                modified_values = values.copy()

                # Apply volume changes
                if 'tbs_volume' in changes:
                    volume_change_pct = changes['tbs_volume']
                    modified_values = [
                        v * (1 + volume_change_pct / 100) for v in modified_values
                    ]

                # Apply yield changes
                if 'cpo_yield' in changes and scenario_name in ['optimistic', 'best_case']:
                    yield_change_pct = changes['cpo_yield']
                    # Assume yield improvements affect CPO more than TBS
                    modified_values = [
                        v * (1 + yield_change_pct / 100) for v in modified_values
                    ]

                if 'pk_yield' in changes and scenario_name in ['optimistic', 'best_case']:
                    yield_change_pct = changes['pk_yield']
                    modified_values = [
                        v * (1 + yield_change_pct / 100) for v in modified_values
                    ]

                # Apply cost changes
                if 'cost_impact' in changes:
                    cost_impact = changes['cost_impact']
                    # Cost impacts typically reduce margins
                    modified_values = [
                        v * (1 - cost_impact / 100) for v in modified_values
                    ]

                modified_scenarios[scenario_name] = modified_values

                # Calculate impact
                original_avg = statistics.mean(values)
                modified_avg = statistics.mean(modified_values)
                impact_pct = ((modified_avg - original_avg) / original_avg * 100) if original_avg > 0 else 0

                impacts[scenario_name] = {
                    'original_average': original_avg,
                    'modified_average': modified_avg,
                    'impact': modified_avg - original_avg,
                    'impact_percentage': impact_pct
                }

            return {
                'status': 'success',
                'what_if': {
                    'changes_applied': changes,
                    'original_scenarios': base_scenarios,
                    'modified_scenarios': modified_scenarios,
                    'impacts': impacts,
                    'summary': {
                        'total_impact': impacts,
                        'most_affected_scenario': max(impacts.keys(), key=lambda k: abs(impacts[k]['impact_percentage'])) if impacts else None
                    }
                }
            }

        except Exception as e:
            return {
                'status': 'error',
                'message': str(e),
                'what_if': None
            }

    def get_strategic_recommendations(self,
                                     forecast_type: str,
                                     scenarios: Dict,
                                     estate_id: Optional[int] = None) -> Dict:
        """
        Generate strategic recommendations based on forecast scenarios.

        Args:
            forecast_type: Type of forecast ('tbs', 'cpo', 'pk')
            scenarios: Scenario forecasts dictionary
            estate_id: Optional estate ID filter

        Returns:
            Dictionary with strategic recommendations
        """
        try:
            scenario_data = scenarios.get('scenarios', {})
            metadata = scenarios.get('metadata', {})

            recommendations = {
                'production_recommendations': [],
                'capacity_recommendations': [],
                'investment_recommendations': [],
                'risk_mitigation': []
            }

            # Analyze scenario ranges
            scenario_ranges = metadata.get('scenario_ranges', {})
            scenario_averages = metadata.get('scenario_averages', {})

            # Production recommendations
            conservative_avg = scenario_averages.get('conservative', 0)
            optimistic_avg = scenario_averages.get('optimistic', 0)
            most_likely_avg = scenario_averages.get('most_likely', 0)

            if optimistic_avg > conservative_avg * 1.2:
                recommendations['production_recommendations'].append({
                    'category': 'production_planning',
                    'priority': 'high',
                    'recommendation': 'Optimize for peak production capacity',
                    'rationale': f'Optimistic scenario ({optimistic_avg:,.0f}) is {((optimistic_avg/conservative_avg - 1) * 100):.1f}% higher than conservative',
                    'action': 'Plan additional harvesting capacity and processing resources'
                })

            if most_likely_avg > 0:
                growth_rate = metadata.get('base_forecast_stats', {}).get('growth_rate', 0)
                if growth_rate > 5:
                    recommendations['production_recommendations'].append({
                        'category': 'production_planning',
                        'priority': 'medium',
                        'recommendation': 'Monitor and support growth trajectory',
                        'rationale': f'Average growth rate of {growth_rate:.1f}% per period detected',
                        'action': 'Ensure adequate resources to maintain growth momentum'
                    })
                elif growth_rate < -5:
                    recommendations['production_recommendations'].append({
                        'category': 'production_planning',
                        'priority': 'high',
                        'recommendation': 'Investigate production decline',
                        'rationale': f'Declining trend of {abs(growth_rate):.1f}% per period',
                        'action': 'Conduct root cause analysis and implement corrective measures'
                    })

            # Capacity recommendations
            max_scenario = max(scenario_ranges.keys(), key=lambda k: scenario_ranges[k]['max']) if scenario_ranges else None
            if max_scenario:
                max_value = scenario_ranges[max_scenario]['max']
                recommendations['capacity_recommendations'].append({
                    'category': 'capacity_planning',
                    'priority': 'high',
                    'recommendation': 'Size capacity for optimistic scenario',
                    'rationale': f'Maximum forecast in {max_scenario} scenario: {max_value:,.0f}',
                    'action': f'Design capacity to handle up to {max_value:,.0f} units',
                    'target_scenario': max_scenario
                })

            # Investment recommendations
            range_conservative = scenario_ranges.get('conservative', {}).get('range', 0)
            range_optimistic = scenario_ranges.get('optimistic', {}).get('range', 0)

            if range_optimistic > range_conservative * 1.5:
                recommendations['investment_recommendations'].append({
                    'category': 'investment_strategy',
                    'priority': 'medium',
                    'recommendation': 'Consider flexible investment options',
                    'rationale': 'High variability in optimistic scenario suggests uncertainty',
                    'action': 'Prioritize scalable investments that can adapt to actual demand'
                })

            # Risk mitigation
            scenario_volatility = {}
            for scenario_name, range_data in scenario_ranges.items():
                avg_val = scenario_averages.get(scenario_name, 0)
                if avg_val > 0:
                    volatility = (range_data.get('range', 0) / avg_val) * 100
                    scenario_volatility[scenario_name] = volatility

            high_volatility_scenarios = [k for k, v in scenario_volatility.items() if v > 30]
            if high_volatility_scenarios:
                recommendations['risk_mitigation'].append({
                    'category': 'risk_management',
                    'priority': 'high',
                    'recommendation': 'Implement scenario hedging strategy',
                    'rationale': f'High volatility detected in: {", ".join(high_volatility_scenarios)}',
                    'action': 'Develop contingency plans for both conservative and optimistic scenarios',
                    'volatility_levels': scenario_volatility
                })

            # Generate priority score
            all_recommendations = (
                recommendations['production_recommendations'] +
                recommendations['capacity_recommendations'] +
                recommendations['investment_recommendations'] +
                recommendations['risk_mitigation']
            )

            priority_score = self._calculate_priority_score(all_recommendations)

            return {
                'status': 'success',
                'recommendations': {
                    'forecast_type': forecast_type,
                    'estate_id': estate_id,
                    'total_recommendations': len(all_recommendations),
                    'priority_score': priority_score,
                    'recommendations': recommendations,
                    'scenario_analysis': {
                        'scenario_ranges': scenario_ranges,
                        'scenario_averages': scenario_averages,
                        'volatility': scenario_volatility
                    }
                }
            }

        except Exception as e:
            return {
                'status': 'error',
                'message': str(e),
                'recommendations': None
            }

    def _calculate_priority_score(self, recommendations: List[Dict]) -> float:
        """Calculate overall priority score for recommendations."""
        try:
            if not recommendations:
                return 0.0

            total_score = 0.0
            weight_sum = 0.0

            for rec in recommendations:
                priority = rec.get('priority', 'medium').lower()
                weight = {'high': 3, 'medium': 2, 'low': 1}.get(priority, 2)
                total_score += weight
                weight_sum += 1

            return round((total_score / weight_sum) * 10, 2) if weight_sum > 0 else 0.0

        except Exception as e:
            print(f"Error calculating priority score: {e}")
            return 0.0

    def generate_long_term_outlook(self,
                                  forecast_type: str,
                                  years: int = 3,
                                  estate_id: Optional[int] = None) -> Dict:
        """
        Generate long-term strategic outlook.

        Args:
            forecast_type: Type of forecast ('tbs', 'cpo', 'pk')
            years: Number of years for outlook
            estate_id: Optional estate ID filter

        Returns:
            Dictionary with long-term outlook
        """
        try:
            # Generate annual forecasts
            annual_forecasts = {}
            yearly_summaries = []

            for year in range(1, years + 1):
                # Generate 12-month forecast for each year
                periods = 12
                forecast_result = self._generate_annual_forecast(
                    forecast_type, periods, estate_id, year
                )

                annual_forecasts[f'year_{year}'] = forecast_result

                # Calculate yearly summary
                values = forecast_result.get('base_forecast', [])
                if values:
                    yearly_summaries.append({
                        'year': year,
                        'total': sum(values),
                        'average': statistics.mean(values),
                        'peak': max(values),
                        'trough': min(values),
                        'growth_from_previous': 0  # Will be calculated
                    })

            # Calculate year-over-year growth
            for i in range(1, len(yearly_summaries)):
                prev_total = yearly_summaries[i-1]['total']
                curr_total = yearly_summaries[i]['total']
                if prev_total > 0:
                    growth = ((curr_total - prev_total) / prev_total) * 100
                    yearly_summaries[i]['growth_from_previous'] = growth

            # Generate strategic insights
            insights = self._generate_strategic_insights(yearly_summaries, forecast_type)

            return {
                'status': 'success',
                'outlook': {
                    'forecast_type': forecast_type,
                    'outlook_period_years': years,
                    'estate_id': estate_id,
                    'annual_forecasts': annual_forecasts,
                    'yearly_summaries': yearly_summaries,
                    'strategic_insights': insights,
                    'total_projected': sum(y['total'] for y in yearly_summaries),
                    'average_annual_growth': self._calculate_average_growth(yearly_summaries)
                }
            }

        except Exception as e:
            return {
                'status': 'error',
                'message': str(e),
                'outlook': None
            }

    def _generate_annual_forecast(self,
                                 forecast_type: str,
                                 periods: int,
                                 estate_id: Optional[int],
                                 year_offset: int) -> Dict:
        """Generate forecast for a specific year."""
        # This is a simplified version - in practice, would use more sophisticated modeling
        from services.time_series_analyzer import TimeSeriesAnalyzer

        analyzer = TimeSeriesAnalyzer(self.db)

        # Generate base forecast
        result = analyzer.generate_forecast(
            forecast_type, periods, estate_id, include_seasonal=True, include_trend=True
        )

        return result.get('forecast', {})

    def _generate_strategic_insights(self,
                                    yearly_summaries: List[Dict],
                                    forecast_type: str) -> List[Dict]:
        """Generate strategic insights from yearly summaries."""
        insights = []

        if len(yearly_summaries) < 2:
            return insights

        # Analyze growth trajectory
        growth_rates = [y['growth_from_previous'] for y in yearly_summaries[1:]]
        avg_growth = statistics.mean(growth_rates)

        if avg_growth > 10:
            insights.append({
                'category': 'growth_trajectory',
                'insight': 'Strong growth trajectory identified',
                'detail': f'Average annual growth of {avg_growth:.1f}% suggests expansion opportunity',
                'recommendation': 'Consider scaling operations to capitalize on growth'
            })
        elif avg_growth < -5:
            insights.append({
                'category': 'growth_trajectory',
                'insight': 'Declining production trend detected',
                'detail': f'Average annual decline of {abs(avg_growth):.1f}% requires attention',
                'recommendation': 'Investigate root causes and implement recovery plan'
            })

        # Analyze volatility
        totals = [y['total'] for y in yearly_summaries]
        if len(totals) > 1:
            volatility = statistics.stdev(totals) / statistics.mean(totals) * 100
            if volatility > 20:
                insights.append({
                    'category': 'volatility',
                    'insight': 'High production volatility detected',
                    'detail': f'Coefficient of variation: {volatility:.1f}%',
                    'recommendation': 'Develop risk mitigation strategies to stabilize production'
                })

        return insights

    def _calculate_average_growth(self, yearly_summaries: List[Dict]) -> float:
        """Calculate average year-over-year growth rate."""
        if len(yearly_summaries) < 2:
            return 0.0

        growth_rates = [y['growth_from_previous'] for y in yearly_summaries[1:]]
        return statistics.mean(growth_rates) if growth_rates else 0.0

    async def generate_thinking_mode_scenarios(
        self,
        query: str,
        forecast_period: int = 90,
        scenario_types: Optional[List[str]] = None,
        factors: Optional[List[str]] = None
    ) -> Dict:
        """
        Generate scenarios using Qwen3-235B thinking mode.

        Args:
            query: Natural language forecasting query
            forecast_period: Forecast period in days
            scenario_types: Types of scenarios to generate
            factors: Factors to consider in forecasting

        Returns:
            Dictionary with thinking mode scenarios and analysis
        """
        try:
            if scenario_types is None:
                scenario_types = ['conservative', 'likely', 'optimistic']

            if factors is None:
                factors = ['weather', 'seasonality', 'supply_chain', 'budget']

            # Create forecast request
            request = ForecastRequest(
                query=query,
                forecast_period=forecast_period,
                scenario_types=scenario_types,
                factors=factors,
                confidence_level=0.85,
                include_thinking_trace=True
            )

            # Get historical data context
            historical_data = await self._get_historical_context()

            # Process with thinking mode
            result = await self.thinking_processor.process_forecast_request(
                request, historical_data
            )

            return result

        except Exception as e:
            return {
                'status': 'error',
                'error': str(e),
                'query': query,
                'message': 'Failed to generate thinking mode scenarios'
            }

    async def _get_historical_context(self) -> Dict:
        """Get historical context for thinking mode."""
        try:
            end_date = datetime.now()
            start_date = end_date - timedelta(days=365)

            results = self.db.query(YieldEfficiency).filter(
                YieldEfficiency.production_date >= start_date,
                YieldEfficiency.production_date <= end_date
            ).all()

            if not results:
                return {}

            return {
                'record_count': len(results),
                'start_date': start_date.isoformat(),
                'end_date': end_date.isoformat(),
                'metrics': ['TBS', 'CPO', 'PK'],
                'values': [r.ffb_process or 0 for r in results]
            }

        except Exception as e:
            return {}

    async def perform_thinking_what_if_analysis(
        self,
        base_query: str,
        what_if_scenarios: List[Dict[str, Any]]
    ) -> Dict:
        """
        Perform what-if analysis using thinking mode.

        Args:
            base_query: Base forecasting query
            what_if_scenarios: List of what-if scenarios to analyze

        Returns:
            Dictionary with what-if analysis results
        """
        try:
            analyses = []

            for scenario in what_if_scenarios:
                factor = scenario.get('factor', '')
                change_pct = scenario.get('change_percentage', 0)
                description = scenario.get('description', '')

                # Modify query with what-if condition
                modified_query = f"{base_query}\n\nWhat if: {description}"

                # Generate forecast with thinking mode
                result = await self.generate_thinking_mode_scenarios(
                    modified_query,
                    forecast_period=90,
                    factors=[factor] if factor else ['weather', 'seasonality']
                )

                analyses.append({
                    'what_if_scenario': scenario,
                    'forecast_result': result,
                    'analysis': self._extract_key_insights(result)
                })

            return {
                'status': 'success',
                'base_query': base_query,
                'what_if_analyses': analyses,
                'summary': self._summarize_what_if_results(analyses)
            }

        except Exception as e:
            return {
                'status': 'error',
                'error': str(e),
                'message': 'Failed to perform thinking mode what-if analysis'
            }

    def _extract_key_insights(self, forecast_result: Dict) -> Dict:
        """Extract key insights from forecast result."""
        try:
            insights = forecast_result.get('insights_and_recommendations', {})
            scenarios = forecast_result.get('forecast_results', {}).get('scenarios', [])

            return {
                'forecast_range': {
                    'min': min([s.get('forecast_value', 0) for s in scenarios]) if scenarios else 0,
                    'max': max([s.get('forecast_value', 0) for s in scenarios]) if scenarios else 0,
                    'avg': statistics.mean([s.get('forecast_value', 0) for s in scenarios]) if scenarios else 0
                },
                'key_insights': insights.get('insights', [])[:3],
                'top_recommendations': insights.get('strategic_recommendations', [])[:3],
                'confidence': forecast_result.get('thinking_process', {}).get('metrics', {}).get('confidence_score', 0)
            }

        except Exception as e:
            return {}

    def _summarize_what_if_results(self, analyses: List[Dict]) -> Dict:
        """Summarize what-if analysis results."""
        try:
            if not analyses:
                return {}

            # Calculate impact ranges
            impact_ranges = []
            for analysis in analyses:
                forecast = analysis.get('forecast_result', {})
                range_data = analysis.get('analysis', {}).get('forecast_range', {})
                if range_data:
                    impact_ranges.append(range_data)

            # Find most significant impact
            most_significant = None
            if impact_ranges:
                max_range = max(impact_ranges, key=lambda x: abs(x.get('max', 0) - x.get('min', 0)))
                most_significant = {
                    'scenario': analyses[impact_ranges.index(max_range)].get('what_if_scenario', {}),
                    'forecast_range': max_range
                }

            return {
                'total_scenarios_analyzed': len(analyses),
                'most_significant_impact': most_significant,
                'common_insights': self._find_common_insights(analyses),
                'recommended_focus': most_significant.get('scenario', {}).get('factor', 'weather') if most_significant else 'weather'
            }

        except Exception as e:
            return {}

    def _find_common_insights(self, analyses: List[Dict]) -> List[str]:
        """Find insights common across what-if scenarios."""
        try:
            all_insights = []
            for analysis in analyses:
                insights = analysis.get('analysis', {}).get('key_insights', [])
                all_insights.extend(insights)

            # Count occurrences
            insight_counts = {}
            for insight in all_insights:
                insight_counts[insight] = insight_counts.get(insight, 0) + 1

            # Return insights appearing in multiple scenarios
            common = [k for k, v in insight_counts.items() if v >= 2]
            return common[:5]  # Top 5 common insights

        except Exception as e:
            return []

    async def get_strategic_recommendations_thinking(
        self,
        query: str,
        forecast_period: int = 90
    ) -> Dict:
        """
        Get strategic recommendations using thinking mode.

        Args:
            query: Forecasting query
            forecast_period: Forecast period in days

        Returns:
            Dictionary with strategic recommendations and thinking trace
        """
        try:
            # Generate scenarios with thinking mode
            result = await self.generate_thinking_mode_scenarios(
                query, forecast_period
            )

            if result['status'] != 'success':
                return result

            # Extract strategic insights
            insights = result.get('insights_and_recommendations', {})
            strategic_answers = insights.get('strategic_answers', {})
            business_value = insights.get('business_value', {})

            # Format strategic recommendations
            recommendations = []
            for question, answer_data in strategic_answers.items():
                recommendations.append({
                    'question': question,
                    'recommendation': answer_data.get('answer', ''),
                    'actions': answer_data.get('actions', [])
                })

            return {
                'status': 'success',
                'strategic_recommendations': {
                    'query': query,
                    'forecast_period': forecast_period,
                    'recommendations': recommendations,
                    'business_value': business_value,
                    'thinking_trace': result.get('thinking_process', {}),
                    'executive_summary': result.get('executive_summary', '')
                }
            }

        except Exception as e:
            return {
                'status': 'error',
                'error': str(e),
                'message': 'Failed to generate strategic recommendations'
            }

    def get_thinking_mode_statistics(self) -> Dict:
        """Get thinking mode scenario planning statistics."""
        try:
            stats = self.thinking_processor.get_thinking_statistics()

            return {
                'status': 'success',
                'thinking_mode_enabled': self.thinking_mode_enabled,
                'thinking_statistics': stats,
                'capabilities': {
                    'multi_scenario_forecasting': True,
                    'what_if_analysis': True,
                    'strategic_recommendations': True,
                    'thinking_trace': True,
                    'confidence_intervals': True
                },
                'supported_factors': [
                    'weather', 'seasonality', 'supply_chain',
                    'budget', 'market_conditions', 'irrigation', 'hr'
                ]
            }

        except Exception as e:
            return {
                'status': 'error',
                'error': str(e),
                'message': 'Failed to get thinking mode statistics'
            }

    def format_scenario_report(self, scenario_data: Dict) -> str:
        """
        Format scenario analysis as a readable report.

        Args:
            scenario_data: Scenario data dictionary

        Returns:
            Formatted report string
        """
        try:
            report_lines = []
            report_lines.append("=" * 80)
            report_lines.append("SCENARIO PLANNING REPORT")
            report_lines.append("=" * 80)
            report_lines.append("")

            # Header information
            status = scenario_data.get('status', 'unknown')
            report_lines.append(f"Status: {status.upper()}")
            report_lines.append("")

            if status != 'success':
                message = scenario_data.get('message', 'Unknown error')
                report_lines.append(f"Error: {message}")
                report_lines.append("")
                return "\n".join(report_lines)

            # Scenario data
            scenarios = scenario_data.get('scenarios', {})
            if scenarios:
                report_lines.append("SCENARIO FORECASTS:")
                report_lines.append("-" * 80)

                forecast_type = scenarios.get('forecast_type', 'N/A')
                periods = scenarios.get('periods', 0)
                report_lines.append(f"Forecast Type: {forecast_type.upper()}")
                report_lines.append(f"Periods: {periods}")
                report_lines.append("")

                scenario_averages = scenarios.get('metadata', {}).get('scenario_averages', {})
                if scenario_averages:
                    report_lines.append("Average Values by Scenario:")
                    for scenario_name, avg_value in scenario_averages.items():
                        report_lines.append(f"  {scenario_name.replace('_', ' ').title()}: {avg_value:,.2f}")
                    report_lines.append("")

                # Scenario ranges
                scenario_ranges = scenarios.get('metadata', {}).get('scenario_ranges', {})
                if scenario_ranges:
                    report_lines.append("Value Ranges by Scenario:")
                    for scenario_name, range_data in scenario_ranges.items():
                        report_lines.append(
                            f"  {scenario_name.replace('_', ' ').title()}: "
                            f"{range_data['min']:,.2f} - {range_data['max']:,.2f} "
                            f"(Range: {range_data['range']:,.2f})"
                        )
                    report_lines.append("")

            # Recommendations
            recommendations = scenario_data.get('recommendations', {})
            if recommendations:
                report_lines.append("STRATEGIC RECOMMENDATIONS:")
                report_lines.append("-" * 80)

                all_recs = (
                    recommendations.get('production_recommendations', []) +
                    recommendations.get('capacity_recommendations', []) +
                    recommendations.get('investment_recommendations', []) +
                    recommendations.get('risk_mitigation', [])
                )

                for i, rec in enumerate(all_recs, 1):
                    report_lines.append(f"{i}. [{rec.get('priority', 'medium').upper()}] {rec.get('recommendation', 'N/A')}")
                    report_lines.append(f"   Rationale: {rec.get('rationale', 'N/A')}")
                    report_lines.append(f"   Action: {rec.get('action', 'N/A')}")
                    report_lines.append("")

            report_lines.append("=" * 80)

            return "\n".join(report_lines)

        except Exception as e:
            return f"Error formatting scenario report: {str(e)}"
