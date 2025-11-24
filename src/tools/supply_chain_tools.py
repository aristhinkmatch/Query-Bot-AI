"""
Supply Chain Tools - Task 4
Palm Plantation Intelligence System

This module provides utility functions for supply chain optimization,
sourcing analysis, cost calculations, and supplier performance metrics.
"""

import math
from typing import Dict, List, Tuple, Optional
import statistics

class SupplyChainCalculator:
    """
    Utility class for supply chain calculations.
    """

    # Standard cost benchmarks (as per specification)
    COST_BENCHMARKS = {
        'home_ground_base': 0.12,    # Base cost per kg
        'third_party_premium': 0.25,  # 25% premium over base
        'plasma_premium': 0.10,       # 10% premium over base
        'logistics_cost': 0.02        # Additional logistics cost
    }

    # Sourcing mix recommendations
    OPTIMAL_SOURCING_MIX = {
        'home_ground_min': 0.60,     # 60% minimum from own plantations
        'home_ground_max': 0.80,     # 80% maximum from own plantations
        'third_party_max': 0.30,     # 30% maximum from third party
        'plasma_target': 0.15        # 15% target from plasma
    }

    @staticmethod
    def calculate_source_percentage(home_ground: float, third_party: float,
                                   plasma: float, total: float) -> Dict[str, float]:
        """
        Calculate percentage breakdown of TBS sources.

        Args:
            home_ground: Volume from own plantations (kg)
            third_party: Volume from third-party suppliers (kg)
            plasma: Volume from plasma farmers (kg)
            total: Total volume (kg)

        Returns:
            Dictionary with source percentages
        """
        if total <= 0:
            return {
                'home_ground_pct': 0.0,
                'third_party_pct': 0.0,
                'plasma_pct': 0.0
            }

        return {
            'home_ground_pct': round((home_ground / total) * 100, 2),
            'third_party_pct': round((third_party / total) * 100, 2),
            'plasma_pct': round((plasma / total) * 100, 2)
        }

    @staticmethod
    def calculate_source_cost(home_ground: float, third_party: float,
                             plasma: float) -> Dict[str, float]:
        """
        Calculate costs for each TBS source.

        Args:
            home_ground: Volume from own plantations (kg)
            third_party: Volume from third-party suppliers (kg)
            plasma: Volume from plasma farmers (kg)

        Returns:
            Dictionary with cost breakdown
        """
        base_cost = SupplyChainCalculator.COST_BENCHMARKS['home_ground_base']

        home_ground_cost = home_ground * base_cost
        third_party_cost = third_party * base_cost * (1 + SupplyChainCalculator.COST_BENCHMARKS['third_party_premium'])
        plasma_cost = plasma * base_cost * (1 + SupplyChainCalculator.COST_BENCHMARKS['plasma_premium'])

        total_cost = home_ground_cost + third_party_cost + plasma_cost
        total_volume = home_ground + third_party + plasma

        return {
            'home_ground_cost': round(home_ground_cost, 2),
            'third_party_cost': round(third_party_cost, 2),
            'plasma_cost': round(plasma_cost, 2),
            'total_cost': round(total_cost, 2),
            'cost_per_kg': round(total_cost / total_volume, 4) if total_volume > 0 else 0
        }

    @staticmethod
    def calculate_cost_premium(actual_cost: float, base_cost: float) -> Dict[str, float]:
        """
        Calculate cost premium over base price.

        Args:
            actual_cost: Actual cost per kg
            base_cost: Base cost per kg

        Returns:
            Dictionary with premium details
        """
        if base_cost <= 0:
            return {
                'premium_amount': 0.0,
                'premium_percentage': 0.0
            }

        premium_amount = actual_cost - base_cost
        premium_percentage = (premium_amount / base_cost) * 100

        return {
            'premium_amount': round(premium_amount, 4),
            'premium_percentage': round(premium_percentage, 2)
        }

    @staticmethod
    def calculate_supplier_reliability(deliveries_count: int, missed_deliveries: int,
                                      quality_score: Optional[float] = None) -> Dict[str, float]:
        """
        Calculate supplier reliability score.

        Args:
            deliveries_count: Total number of deliveries
            missed_deliveries: Number of missed deliveries
            quality_score: Quality score (0-100)

        Returns:
            Dictionary with reliability metrics
        """
        if deliveries_count <= 0:
            return {
                'delivery_success_rate': 0.0,
                'reliability_score': 0.0
            }

        # Delivery success rate (70% weight)
        delivery_success_rate = ((deliveries_count - missed_deliveries) / deliveries_count) * 100
        delivery_score = delivery_success_rate * 0.7

        # Quality score (30% weight)
        quality_score_component = (quality_score * 0.3) if quality_score else 15

        # Overall reliability score
        reliability_score = delivery_score + quality_score_component

        return {
            'delivery_success_rate': round(delivery_success_rate, 2),
            'miss_rate': round((missed_deliveries / deliveries_count) * 100, 2),
            'reliability_score': round(reliability_score, 2)
        }

    @staticmethod
    def assess_sourcing_balance(home_ground_pct: float, third_party_pct: float,
                               plasma_pct: float) -> Dict[str, any]:
        """
        Assess if sourcing mix is balanced.

        Args:
            home_ground_pct: Percentage from own plantations
            third_party_pct: Percentage from third-party
            plasma_pct: Percentage from plasma

        Returns:
            Dictionary with balance assessment
        """
        optimal = SupplyChainCalculator.OPTIMAL_SOURCING_MIX

        # Check against thresholds
        home_ground_status = (
            'optimal' if optimal['home_ground_min'] <= home_ground_pct / 100 <= optimal['home_ground_max']
            else 'low' if home_ground_pct / 100 < optimal['home_ground_min']
            else 'high'
        )

        third_party_status = (
            'optimal' if third_party_pct / 100 <= optimal['third_party_max']
            else 'high'
        )

        plasma_status = (
            'optimal' if abs(plasma_pct / 100 - optimal['plasma_target']) < 0.05
            else 'low' if plasma_pct / 100 < optimal['plasma_target'] - 0.05
            else 'high'
        )

        # Overall balance score
        balance_score = 0
        if home_ground_status == 'optimal':
            balance_score += 40
        if third_party_status == 'optimal':
            balance_score += 30
        if plasma_status == 'optimal':
            balance_score += 30

        overall_status = (
            'optimal' if balance_score >= 80
            else 'good' if balance_score >= 60
            else 'needs_improvement' if balance_score >= 40
            else 'critical'
        )

        return {
            'home_ground_status': home_ground_status,
            'third_party_status': third_party_status,
            'plasma_status': plasma_status,
            'balance_score': balance_score,
            'overall_status': overall_status
        }

    @staticmethod
    def calculate_cost_efficiency(cost_per_kg: float, cpo_yield: float) -> float:
        """
        Calculate cost efficiency (cost per kg of CPO produced).

        Args:
            cost_per_kg: Cost per kg of TBS
            cpo_yield: CPO yield percentage

        Returns:
            Cost efficiency (cost per kg CPO)
        """
        if cpo_yield <= 0:
            return 0.0
        return round(cost_per_kg / cpo_yield, 2)

    @staticmethod
    def calculate_savings_potential(current_mix: Dict[str, float],
                                   optimal_mix: Dict[str, float],
                                   daily_volume: float) -> Dict[str, float]:
        """
        Calculate potential savings from optimal sourcing mix.

        Args:
            current_mict: Current sourcing percentages
            optimal_mix: Optimal sourcing percentages
            daily_volume: Daily TBS volume

        Returns:
            Dictionary with savings potential
        """
        base_cost = SupplyChainCalculator.COST_BENCHMARKS['home_ground_base']

        # Current cost
        current_cost = (
            daily_volume * (current_mix['home_ground'] / 100) * base_cost +
            daily_volume * (current_mix['third_party'] / 100) * base_cost * 1.25 +
            daily_volume * (current_mix['plasma'] / 100) * base_cost * 1.10
        )

        # Optimal cost
        optimal_cost = (
            daily_volume * (optimal_mix['home_ground'] / 100) * base_cost +
            daily_volume * (optimal_mix['third_party'] / 100) * base_cost * 1.25 +
            daily_volume * (optimal_mix['plasma'] / 100) * base_cost * 1.10
        )

        daily_savings = current_cost - optimal_cost
        monthly_savings = daily_savings * 30
        annual_savings = daily_savings * 365

        return {
            'daily_savings': round(daily_savings, 2),
            'monthly_savings': round(monthly_savings, 2),
            'annual_savings': round(annual_savings, 2),
            'savings_percentage': round((daily_savings / current_cost * 100), 2) if current_cost > 0 else 0
        }

    @staticmethod
    def calculate_delivery_variance(deliveries: List[Dict]) -> Dict[str, float]:
        """
        Calculate delivery performance variance.

        Args:
            deliveries: List of delivery records

        Returns:
            Dictionary with variance metrics
        """
        if not deliveries:
            return {
                'volume_variance': 0.0,
                'on_time_rate': 0.0,
                'consistency_score': 0.0
            }

        volumes = [d.get('volume', 0) for d in deliveries]
        on_time_count = sum(1 for d in deliveries if d.get('on_time', False))

        # Volume variance
        avg_volume = statistics.mean(volumes) if volumes else 0
        volume_variance = statistics.stdev(volumes) / avg_volume * 100 if len(volumes) > 1 and avg_volume > 0 else 0

        # On-time rate
        on_time_rate = (on_time_count / len(deliveries)) * 100

        # Consistency score (inverse of variance)
        consistency_score = max(0, 100 - volume_variance)

        return {
            'volume_variance': round(volume_variance, 2),
            'on_time_rate': round(on_time_rate, 2),
            'consistency_score': round(consistency_score, 2)
        }

    @staticmethod
    def format_cost(cost: float, currency: str = "USD") -> str:
        """
        Format cost for display.

        Args:
            cost: Cost value
            currency: Currency symbol

        Returns:
            Formatted cost string
        """
        return f"{currency} {cost:.4f}/kg"


class SupplyChainFormatter:
    """
    Utility class for formatting supply chain data.
    """

    @staticmethod
    def format_supplier_report(supplier_data: Dict) -> str:
        """
        Format supplier data as a readable report.

        Args:
            supplier_data: Dictionary containing supplier metrics

        Returns:
            Formatted report string
        """
        lines = []

        # Header
        lines.append("=" * 60)
        lines.append("SUPPLIER PERFORMANCE REPORT")
        lines.append("=" * 60)
        lines.append("")

        # Supplier info
        if 'supplier' in supplier_data:
            lines.append(f"Supplier: {supplier_data['supplier']}")
        if 'period' in supplier_data:
            lines.append(f"Period: {supplier_data['period'].get('start_date', 'N/A')} to {supplier_data['period'].get('end_date', 'N/A')}")
        lines.append("")

        # Performance summary
        if 'summary' in supplier_data:
            summary = supplier_data['summary']
            lines.append("PERFORMANCE SUMMARY:")
            lines.append(f"  Total Deliveries: {summary.get('total_records', 0)}")
            lines.append(f"  TBS Delivered: {summary.get('total_tbs_delivered', 0):,.2f} kg")
            lines.append(f"  Delivery Compliance: {summary.get('delivery_compliance', 0):.2f}%")
            lines.append(f"  Average CPO Yield: {summary.get('average_cpo_yield', 0):.2%}")
            lines.append(f"  Reliability Score: {summary.get('average_reliability_score', 0):.1f}/100")
            lines.append("")

        # Performance distribution
        if 'performance_distribution' in supplier_data:
            lines.append("PERFORMANCE DISTRIBUTION:")
            dist = supplier_data['performance_distribution']
            for rating, data in dist.items():
                lines.append(f"  {rating.capitalize()}: {data['count']} ({data['percentage']:.1f}%)")
            lines.append("")

        # Risk assessment
        if 'risk_assessment' in supplier_data:
            lines.append("RISK ASSESSMENT:")
            risk = supplier_data['risk_assessment']
            lines.append(f"  Risk Level: {risk['risk_level'].upper()}")
            lines.append(f"  High Risk Count: {risk['high_risk_count']}")
            lines.append("")

        lines.append("=" * 60)

        return "\n".join(lines)

    @staticmethod
    def format_cost_comparison(cost_data: Dict) -> str:
        """
        Format cost comparison as a table.

        Args:
            cost_data: Dictionary containing cost comparison

        Returns:
            Formatted table string
        """
        lines = []

        # Header
        lines.append("=" * 60)
        lines.append("TBS SOURCE COST COMPARISON")
        lines.append("=" * 60)
        lines.append("")

        # Comparison table
        if 'cost_comparison' in cost_data:
            comparison = cost_data['cost_comparison']
            lines.append(f"{'Source':<20} {'Cost/kg':<15} {'Premium':<15} {'Quality Cost':<15}")
            lines.append("-" * 65)

            for source, data in comparison.items():
                premium = data.get('premium', 'base')
                lines.append(
                    f"{source.replace('_', ' ').title():<20} "
                    f"${data['cost_per_kg']:<14.4f} "
                    f"{premium:<15} "
                    f"${data.get('quality_adjusted_cost', 0):<14.2f}"
                )

            lines.append("")

        # Analysis
        if 'cost_analysis' in cost_data:
            analysis = cost_data['cost_analysis']
            lines.append("COST ANALYSIS:")
            lines.append(f"  Most Expensive: {analysis['most_expensive'].replace('_', ' ').title()}")
            lines.append(f"  Least Expensive: {analysis['least_expensive'].replace('_', ' ').title()}")
            lines.append("")

        lines.append("=" * 60)

        return "\n".join(lines)


class SupplyChainBenchmark:
    """
    Utility class for supply chain benchmarking.
    """

    # Performance benchmarks
    DELIVERY_BENCHMARKS = {
        'excellent': 95,   # 95%+ on-time delivery
        'good': 85,        # 85-94% on-time delivery
        'average': 75,     # 75-84% on-time delivery
        'poor': 65,        # 65-74% on-time delivery
        'critical': 0      # <65% on-time delivery
    }

    QUALITY_BENCHMARKS = {
        'excellent': 90,   # 90+ quality score
        'good': 80,        # 80-89 quality score
        'average': 70,     # 70-79 quality score
        'poor': 60,        # 60-69 quality score
        'critical': 0      # <60 quality score
    }

    COST_BENCHMARKS = {
        'low': 1.10,       # <10% premium
        'moderate': 1.20,  # 10-20% premium
        'high': 1.30,      # 20-30% premium
        'excessive': 99.0  # >30% premium
    }

    @staticmethod
    def evaluate_delivery_performance(on_time_rate: float) -> str:
        """
        Evaluate delivery performance against benchmarks.

        Args:
            on_time_rate: Percentage of on-time deliveries

        Returns:
            Performance rating
        """
        if on_time_rate >= SupplyChainBenchmark.DELIVERY_BENCHMARKS['excellent']:
            return 'excellent'
        elif on_time_rate >= SupplyChainBenchmark.DELIVERY_BENCHMARKS['good']:
            return 'good'
        elif on_time_rate >= SupplyChainBenchmark.DELIVERY_BENCHMARKS['average']:
            return 'average'
        elif on_time_rate >= SupplyChainBenchmark.DELIVERY_BENCHMARKS['poor']:
            return 'poor'
        else:
            return 'critical'

    @staticmethod
    def evaluate_quality_performance(quality_score: float) -> str:
        """
        Evaluate quality performance against benchmarks.

        Args:
            quality_score: Quality score (0-100)

        Returns:
            Performance rating
        """
        if quality_score >= SupplyChainBenchmark.QUALITY_BENCHMARKS['excellent']:
            return 'excellent'
        elif quality_score >= SupplyChainBenchmark.QUALITY_BENCHMARKS['good']:
            return 'good'
        elif quality_score >= SupplyChainBenchmark.QUALITY_BENCHMARKS['average']:
            return 'average'
        elif quality_score >= SupplyChainBenchmark.QUALITY_BENCHMARKS['poor']:
            return 'poor'
        else:
            return 'critical'

    @staticmethod
    def evaluate_cost_performance(cost_premium: float) -> str:
        """
        Evaluate cost performance against benchmarks.

        Args:
            cost_premium: Cost premium percentage

        Returns:
            Cost rating
        """
        if cost_premium <= SupplyChainBenchmark.COST_BENCHMARKS['low'] * 100:
            return 'low'
        elif cost_premium <= SupplyChainBenchmark.COST_BENCHMARKS['moderate'] * 100:
            return 'moderate'
        elif cost_premium <= SupplyChainBenchmark.COST_BENCHMARKS['high'] * 100:
            return 'high'
        else:
            return 'excessive'

    @staticmethod
    def get_performance_score(delivery_rate: float, quality_score: float,
                             cost_premium: float) -> Dict[str, float]:
        """
        Calculate overall performance score.

        Args:
            delivery_rate: On-time delivery percentage
            quality_score: Quality score (0-100)
            cost_premium: Cost premium percentage

        Returns:
            Dictionary with performance scores
        """
        # Delivery score (40% weight)
        delivery_score = delivery_rate

        # Quality score (35% weight)
        quality_score_component = quality_score

        # Cost score (25% weight) - lower premium is better
        cost_score = max(0, 100 - cost_premium)

        # Overall weighted score
        overall_score = (delivery_score * 0.4) + (quality_score_component * 0.35) + (cost_score * 0.25)

        return {
            'delivery_score': round(delivery_score, 2),
            'quality_score': round(quality_score_component, 2),
            'cost_score': round(cost_score, 2),
            'overall_score': round(overall_score, 2)
        }
