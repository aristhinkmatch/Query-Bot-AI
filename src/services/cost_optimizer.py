"""
Cost Optimizer - Task 14
Palm Plantation Intelligence System

This module provides cost optimization for LLM usage through intelligent routing,
budget management, and cost-performance analysis.
"""

import asyncio
import time
import statistics
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass, asdict
from enum import Enum
import json

from services.llm_router import LLMProvider, QueryFeatures


@dataclass
class QueryClassification:
    """Query classification for cost tracking."""
    complexity: str
    category: str
    priority: int
    estimated_tokens: int

    def __dict__(self) -> Dict:
        return asdict(self)


@dataclass
class CostMetrics:
    """Cost metrics for a query or period."""
    total_cost: float
    tokens_used: int
    cost_per_token: float
    llm_breakdown: Dict[str, float]
    daily_cost: float
    period_cost: float


@dataclass
class BudgetStatus:
    """Budget status and projections."""
    total_budget: float
    spent_today: float
    spent_period: float
    remaining_budget: float
    projected_cost: float
    budget_utilization: float  # Percentage
    days_until_exhaustion: Optional[int]


class CostOptimizer:
    """
    Service for optimizing and tracking LLM costs.

    Provides capabilities for:
    - Real-time cost tracking
    - Budget management
    - Cost analysis and forecasting
    - Optimization recommendations
    """

    def __init__(self, daily_budget: float = 100.0):
        """
        Initialize cost optimizer.

        Args:
            daily_budget: Daily budget limit in USD
        """
        self.daily_budget = daily_budget
        self.cost_history = []
        self.daily_costs = {}
        self.current_date = datetime.now().date()

    def track_query_cost(self,
                        llm_provider: LLMProvider,
                        tokens_used: int,
                        response_time: float,
                        query_classification: Optional[QueryClassification] = None) -> Dict:
        """
        Track cost for a processed query.

        Args:
            llm_provider: LLM provider used
            tokens_used: Number of tokens processed
            response_time: Response time in seconds
            query_classification: Query classification (optional)

        Returns:
            Dictionary with cost tracking information
        """
        # Get LLM configuration
        llm_config = get_llm_config(llm_provider)
        cost_per_token = llm_config.get("cost_per_token", 0.0)

        # Calculate cost
        query_cost = tokens_used * cost_per_token

        # Get current date
        current_date = datetime.now().date()

        # Reset daily tracking if new day
        if current_date > self.current_date:
            self.current_date = current_date
            self.daily_costs = {}

        # Track daily cost
        if current_date not in self.daily_costs:
            self.daily_costs[current_date] = {
                'total_cost': 0.0,
                'query_count': 0,
                'llm_breakdown': {llm.value: 0.0 for llm in LLMProvider},
                'tokens_used': 0,
                'avg_response_time': 0.0
            }

        # Update daily tracking
        daily = self.daily_costs[current_date]
        daily['total_cost'] += query_cost
        daily['query_count'] += 1
        daily['llm_breakdown'][llm_provider.value] += query_cost
        daily['tokens_used'] += tokens_used

        # Update average response time
        total_time = daily['avg_response_time'] * (daily['query_count'] - 1) + response_time
        daily['avg_response_time'] = total_time / daily['query_count']

        # Record in history
        cost_record = {
            'timestamp': datetime.now(),
            'date': current_date,
            'llm_provider': llm_provider.value,
            'tokens_used': tokens_used,
            'cost': query_cost,
            'response_time': response_time,
            'query_classification': query_classification.__dict__ if query_classification else None
        }
        self.cost_history.append(cost_record)

        # Calculate metrics
        metrics = self._calculate_cost_metrics(query_cost, tokens_used, llm_provider)

        return {
            'status': 'success',
            'query_cost': query_cost,
            'metrics': metrics,
            'budget_status': self.get_budget_status(),
            'optimization_suggestions': self._get_optimization_suggestions(llm_provider, query_cost)
        }

    def _calculate_cost_metrics(self,
                               query_cost: float,
                               tokens_used: int,
                               llm_provider: LLMProvider) -> CostMetrics:
        """Calculate cost metrics."""
        cost_per_token = query_cost / tokens_used if tokens_used > 0 else 0

        # Get daily cost breakdown
        current_date = datetime.now().date()
        daily = self.daily_costs.get(current_date, {})
        daily_cost = daily.get('total_cost', 0.0)

        # Calculate period cost (last 7 days)
        period_cost = 0.0
        for date, data in self.daily_costs.items():
            if (current_date - date).days <= 7:
                period_cost += data.get('total_cost', 0.0)

        return CostMetrics(
            total_cost=query_cost,
            tokens_used=tokens_used,
            cost_per_token=cost_per_token,
            llm_breakdown=daily.get('llm_breakdown', {}),
            daily_cost=daily_cost,
            period_cost=period_cost
        )

    def get_budget_status(self, period_days: int = 30) -> BudgetStatus:
        """
        Get current budget status.

        Args:
            period_days: Number of days in period

        Returns:
            BudgetStatus object
        """
        current_date = datetime.now().date()

        # Calculate spent today
        spent_today = self.daily_costs.get(current_date, {}).get('total_cost', 0.0)

        # Calculate spent in period
        spent_period = 0.0
        for i in range(period_days):
            date = current_date - timedelta(days=i)
            spent_period += self.daily_costs.get(date, {}).get('total_cost', 0.0)

        # Calculate remaining budget
        remaining_budget = max(0, self.daily_budget - spent_today)

        # Project daily cost based on last 7 days
        last_7_days = []
        for i in range(1, 8):
            date = current_date - timedelta(days=i)
            last_7_days.append(self.daily_costs.get(date, {}).get('total_cost', 0.0))

        avg_daily_cost = statistics.mean(last_7_days) if last_7_days else 0

        # Project total cost for period
        projected_cost = spent_period + (avg_daily_cost * (period_days - 7))

        # Calculate budget utilization
        budget_utilization = (spent_period / (self.daily_budget * period_days) * 100) if period_days > 0 else 0

        # Estimate days until budget exhaustion
        days_until_exhaustion = None
        if avg_daily_cost > 0:
            days_until_exhaustion = int(self.daily_budget / avg_daily_cost)

        return BudgetStatus(
            total_budget=self.daily_budget * period_days,
            spent_today=spent_today,
            spent_period=spent_period,
            remaining_budget=remaining_budget,
            projected_cost=projected_cost,
            budget_utilization=budget_utilization,
            days_until_exhaustion=days_until_exhaustion
        )


def get_llm_config(llm_provider: LLMProvider) -> Dict[str, float]:
    """
    Get LLM configuration including cost per token.

    Args:
        llm_provider: LLM provider

    Returns:
        Dictionary with LLM configuration
    """
    configs = {
        LLMProvider.GPT_OSS_20B: {"cost_per_token": 0.0001},
        LLMProvider.QWEN3_32B: {"cost_per_token": 0.0002},
        LLMProvider.QWEN3_235B: {"cost_per_token": 0.001},
        LLMProvider.NEMOTRON: {"cost_per_token": 0.0005},
        LLMProvider.LLAMA4: {"cost_per_token": 0.002},
        LLMProvider.GEMINI_FLASH: {"cost_per_token": 0.0001}
    }
    return configs.get(llm_provider, {"cost_per_token": 0.001})


    def get_cost_analysis(self, days_back: int = 7) -> Dict:
        """
        Get detailed cost analysis for a period.

        Args:
            days_back: Number of days to analyze

        Returns:
            Dictionary with cost analysis
        """
        current_date = datetime.now().date()

        # Collect data for period
        period_data = []
        for i in range(days_back):
            date = current_date - timedelta(days=i)
            daily = self.daily_costs.get(date, {})
            if daily:
                period_data.append({
                    'date': date.isoformat(),
                    'cost': daily.get('total_cost', 0.0),
                    'queries': daily.get('query_count', 0),
                    'tokens': daily.get('tokens_used', 0),
                    'avg_time': daily.get('avg_response_time', 0.0),
                    'llm_breakdown': daily.get('llm_breakdown', {})
                })

        # Calculate statistics
        costs = [d['cost'] for d in period_data]
        queries = [d['queries'] for d in period_data]

        total_cost = sum(costs)
        total_queries = sum(queries)
        avg_cost_per_day = statistics.mean(costs) if costs else 0
        avg_cost_per_query = total_cost / total_queries if total_queries > 0 else 0

        # LLM cost breakdown
        llm_costs = {}
        for llm in LLMProvider:
            llm_costs[llm.value] = sum(d['llm_breakdown'].get(llm.value, 0) for d in period_data)

        # Cost trends
        cost_trend = "stable"
        if len(costs) >= 3:
            recent_avg = statistics.mean(costs[:3])
            earlier_avg = statistics.mean(costs[-3:])
            if recent_avg > earlier_avg * 1.2:
                cost_trend = "increasing"
            elif recent_avg < earlier_avg * 0.8:
                cost_trend = "decreasing"

        # Projections
        daily_projection = avg_cost_per_day
        monthly_projection = avg_cost_per_day * 30
        yearly_projection = avg_cost_per_day * 365

        return {
            'status': 'success',
            'period': {
                'days': days_back,
                'start_date': (current_date - timedelta(days=days_back)).isoformat(),
                'end_date': current_date.isoformat()
            },
            'summary': {
                'total_cost': round(total_cost, 2),
                'total_queries': total_queries,
                'average_cost_per_day': round(avg_cost_per_day, 2),
                'average_cost_per_query': round(avg_cost_per_query, 4),
                'cost_trend': cost_trend
            },
            'daily_breakdown': period_data,
            'llm_breakdown': {
                llm: round(cost, 2) for llm, cost in llm_costs.items()
            },
            'projections': {
                'daily': round(daily_projection, 2),
                'monthly': round(monthly_projection, 2),
                'yearly': round(yearly_projection, 2)
            },
            'efficiency_metrics': {
                'cost_per_token': round(avg_cost_per_query / 500, 6) if avg_cost_per_query > 0 else 0,  # Assuming 500 tokens avg
                'queries_per_day': round(total_queries / days_back, 1) if days_back > 0 else 0
            }
        }

    def optimize_cost(self, target_budget: Optional[float] = None) -> Dict:
        """
        Provide cost optimization recommendations.

        Args:
            target_budget: Target daily budget (optional)

        Returns:
            Dictionary with optimization recommendations
        """
        current_budget = target_budget or self.daily_budget
        current_date = datetime.now().date()

        # Get recent data (last 7 days)
        recent_costs = []
        for i in range(1, 8):
            date = current_date - timedelta(days=i)
            recent_costs.append(self.daily_costs.get(date, {}).get('total_cost', 0.0))

        avg_daily_cost = statistics.mean(recent_costs) if recent_costs else 0

        # Calculate optimization potential
        current_vs_budget = (avg_daily_cost / current_budget) if current_budget > 0 else 0

        recommendations = []

        # Budget exceeded recommendations
        if current_vs_budget > 1.0:
            recommendations.append({
                'priority': 'critical',
                'category': 'budget_control',
                'recommendation': 'Daily budget exceeded',
                'actions': [
                    'Switch to lower-cost LLMs (gpt-oss-20b) for simple queries',
                    'Implement stricter caching',
                    'Reduce complex query frequency'
                ],
                'potential_savings': round(avg_daily_cost * 0.3, 2)
            })

        # Cost analysis by LLM
        current_date_data = self.daily_costs.get(current_date, {})
        llm_breakdown = current_date_data.get('llm_breakdown', {})

        expensive_llms = []
        for llm, cost in llm_breakdown.items():
            if cost > current_budget * 0.4:  # If LLM costs > 40% of daily budget
                expensive_llms.append((llm, cost))

        if expensive_llms:
            recommendations.append({
                'priority': 'high',
                'category': 'llm_optimization',
                'recommendation': 'High-cost LLM usage detected',
                'details': expensive_llms,
                'actions': [
                    'Route more queries to gpt-oss-20b for simple queries',
                    'Use qwen3-32b as default instead of qwen3-235b',
                    'Implement query complexity classification'
                ],
                'potential_savings': round(sum(cost for _, cost in expensive_llms) * 0.4, 2)
            })

        # Caching recommendations
        cache_hit_rate_estimate = 0.3  # Simulated
        if cache_hit_rate_estimate < 0.6:
            recommendations.append({
                'priority': 'medium',
                'category': 'caching',
                'recommendation': 'Low cache hit rate',
                'actions': [
                    'Increase cache TTL for common queries',
                    'Implement query deduplication',
                    'Cache complex analysis results'
                ],
                'potential_savings': round(avg_daily_cost * 0.25, 2)
            })

        # Query optimization
        query_count = current_date_data.get('query_count', 0)
        if query_count > 100:  # High query volume
            recommendations.append({
                'priority': 'medium',
                'category': 'query_optimization',
                'recommendation': 'High query volume detected',
                'actions': [
                    'Implement query batching',
                    'Use parallel processing efficiently',
                    'Combine similar queries'
                ],
                'potential_savings': round(avg_daily_cost * 0.15, 2)
            })

        # Calculate total potential savings
        total_potential_savings = sum(
            rec.get('potential_savings', 0) for rec in recommendations
        )

        # Calculate new projected budget with optimizations
        optimized_projection = max(0, avg_daily_cost - total_potential_savings)

        return {
            'status': 'success',
            'current_budget': current_budget,
            'average_daily_cost': round(avg_daily_cost, 2),
            'budget_utilization': round(current_vs_budget * 100, 1),
            'recommendations': recommendations,
            'optimization_summary': {
                'total_potential_savings': round(total_potential_savings, 2),
                'optimized_daily_projection': round(optimized_projection, 2),
                'savings_percentage': round(
                    (total_potential_savings / avg_daily_cost * 100) if avg_daily_cost > 0 else 0, 1
                ),
                'budget_after_optimization': round(current_budget - optimized_projection, 2)
            }
        }

    def _get_optimization_suggestions(self,
                                     llm_provider: LLMProvider,
                                     query_cost: float) -> List[str]:
        """Get immediate optimization suggestions for a query."""
        suggestions = []

        # LLM-specific suggestions
        if llm_provider == LLMProvider.QWEN3_235B and query_cost > 0.1:
            suggestions.append(
                "Consider using qwen3-32b for simpler queries to reduce cost"
            )

        if llm_provider == LLMProvider.LLAMA4 and query_cost > 0.2:
            suggestions.append(
                "Use llama4 only for truly long-context queries; qwen3-235b for complex analysis"
            )

        # Cost-based suggestions
        if query_cost > 0.05:
            suggestions.append(
                "Query cost is high; consider caching or simplifying the query"
            )

        if not suggestions:
            suggestions.append("Cost is within optimal range")

        return suggestions

    def get_cost_forecast(self, days_ahead: int = 30) -> Dict:
        """
        Forecast future costs based on historical trends.

        Args:
            days_ahead: Number of days to forecast

        Returns:
            Dictionary with cost forecast
        """
        # Get historical data (last 30 days)
        historical_costs = []
        current_date = datetime.now().date()

        for i in range(1, 31):
            date = current_date - timedelta(days=i)
            daily_cost = self.daily_costs.get(date, {}).get('total_cost', 0.0)
            historical_costs.append(daily_cost)

        # Calculate trend
        if len(historical_costs) >= 7:
            recent_7 = historical_costs[:7]
            earlier_7 = historical_costs[-7:]

            recent_avg = statistics.mean(recent_7)
            earlier_avg = statistics.mean(earlier_7)

            if recent_avg > earlier_avg * 1.1:
                trend = "increasing"
                growth_rate = (recent_avg / earlier_avg - 1) * 100
            elif recent_avg < earlier_avg * 0.9:
                trend = "decreasing"
                growth_rate = (recent_avg / earlier_avg - 1) * 100
            else:
                trend = "stable"
                growth_rate = 0
        else:
            trend = "insufficient_data"
            growth_rate = 0

        # Generate forecast
        last_known_cost = historical_costs[0] if historical_costs else 0
        forecast = []

        for day in range(1, days_ahead + 1):
            if trend == "increasing":
                projected_cost = last_known_cost * (1 + growth_rate / 100) ** day
            elif trend == "decreasing":
                projected_cost = last_known_cost * (1 - abs(growth_rate) / 100) ** day
            else:
                projected_cost = last_known_cost

            # Add some randomness (in production, would use proper forecasting)
            projected_cost *= (0.95 + 0.1 * (day % 10) / 10)

            forecast.append({
                'day': day,
                'date': (current_date + timedelta(days=day)).isoformat(),
                'projected_cost': round(projected_cost, 2),
                'confidence': 'medium'
            })

        # Calculate forecast summary
        total_forecast = sum(f['projected_cost'] for f in forecast)
        avg_daily = total_forecast / days_ahead if days_ahead > 0 else 0

        # Budget impact
        total_budget_needed = total_forecast
        days_to_exhaust_budget = None
        if avg_daily > 0:
            days_to_exhaust_budget = int(self.daily_budget / avg_daily)

        return {
            'status': 'success',
            'forecast': {
                'period_days': days_ahead,
                'trend': trend,
                'growth_rate': round(growth_rate, 2),
                'total_projected_cost': round(total_forecast, 2),
                'average_daily_cost': round(avg_daily, 2),
                'budget_impact': {
                    'total_budget_needed': round(total_budget_needed, 2),
                    'days_until_exhaustion': days_to_exhaust_budget,
                    'budget_sufficient': total_forecast <= self.daily_budget * days_ahead
                },
                'daily_forecast': forecast
            }
        }
