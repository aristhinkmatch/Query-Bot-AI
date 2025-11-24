"""
Yield Calculation Tools - Task 3
Palm Plantation Intelligence System

This module provides utility functions for calculating and analyzing
CPO and PK yield efficiency metrics.
"""

import math
from typing import Dict, List, Tuple, Optional
import statistics

class YieldCalculator:
    """
    Utility class for yield calculations.
    """

    # Standard benchmarks (as per specification)
    CPO_BENCHMARKS = {
        'excellent': 0.22,    # 22%+ excellent
        'good': 0.20,         # 20-22% good
        'average': 0.18,      # 18-20% average
        'warning': 0.16,      # 16-18% warning
        'critical': 0.14      # <16% critical
    }

    PK_BENCHMARKS = {
        'excellent': 0.055,   # 5.5%+ excellent
        'good': 0.05,         # 5-5.5% good
        'average': 0.045,     # 4.5-5% average
        'warning': 0.04,      # 4-4.5% warning
        'critical': 0.035     # <4% critical
    }

    @staticmethod
    def calculate_cpo_yield(cpo_produce: float, ffb_process: float) -> float:
        """
        Calculate CPO yield percentage.

        Args:
            cpo_produce: Amount of CPO produced (kg)
            ffb_process: Amount of FFB processed (kg)

        Returns:
            CPO yield as decimal (e.g., 0.20 for 20%)

        Formula: CPO_Produce / FFB_Process
        Target: 18-23% for good quality
        """
        if ffb_process <= 0:
            return 0.0
        yield_rate = cpo_produce / ffb_process
        return round(yield_rate, 4)

    @staticmethod
    def calculate_pk_yield(pk_produce: float, ffb_process: float) -> float:
        """
        Calculate PK yield percentage.

        Args:
            pk_produce: Amount of PK produced (kg)
            ffb_process: Amount of FFB processed (kg)

        Returns:
            PK yield as decimal (e.g., 0.045 for 4.5%)

        Formula: PK_Produce / FFB_Process
        Target: 2-5% typically
        """
        if ffb_process <= 0:
            return 0.0
        yield_rate = pk_produce / ffb_process
        return round(yield_rate, 4)

    @staticmethod
    def calculate_tbs_efficiency(tbs_receive: float, ffb_process: float) -> float:
        """
        Calculate TBS efficiency.

        Args:
            tbs_receive: Total TBS received (kg)
            ffb_process: FFB processed (kg)

        Returns:
            TBS efficiency as decimal

        Formula: FFB_Process / TBS_Receive
        Target: 85%+ efficiency
        """
        if tbs_receive <= 0:
            return 0.0
        efficiency = ffb_process / tbs_receive
        return round(efficiency, 4)

    @staticmethod
    def calculate_total_oil_yield(cpo_yield: float, pk_yield: float) -> float:
        """
        Calculate total oil yield (CPO + PK).

        Args:
            cpo_yield: CPO yield rate
            pk_yield: PK yield rate

        Returns:
            Total oil yield as decimal
        """
        total = cpo_yield + pk_yield
        return round(total, 4)

    @staticmethod
    def calculate_variance(actual_yield: float, benchmark_yield: float) -> Dict[str, float]:
        """
        Calculate yield variance from benchmark.

        Args:
            actual_yield: Actual yield achieved
            benchmark_yield: Expected/Benchmark yield

        Returns:
            Dictionary with variance details
        """
        if benchmark_yield <= 0:
            return {
                'absolute_variance': 0.0,
                'percentage_variance': 0.0
            }

        absolute_variance = actual_yield - benchmark_yield
        percentage_variance = (absolute_variance / benchmark_yield) * 100

        return {
            'absolute_variance': round(absolute_variance, 4),
            'percentage_variance': round(percentage_variance, 2)
        }

    @staticmethod
    def assess_cpo_status(yield_rate: float) -> str:
        """
        Assess CPO yield status based on benchmarks.

        Args:
            yield_rate: CPO yield rate

        Returns:
            Status string: excellent, good, average, warning, critical
        """
        if yield_rate >= YieldCalculator.CPO_BENCHMARKS['excellent']:
            return 'excellent'
        elif yield_rate >= YieldCalculator.CPO_BENCHMARKS['good']:
            return 'good'
        elif yield_rate >= YieldCalculator.CPO_BENCHMARKS['average']:
            return 'average'
        elif yield_rate >= YieldCalculator.CPO_BENCHMARKS['warning']:
            return 'warning'
        else:
            return 'critical'

    @staticmethod
    def assess_pk_status(yield_rate: float) -> str:
        """
        Assess PK yield status based on benchmarks.

        Args:
            yield_rate: PK yield rate

        Returns:
            Status string: excellent, good, average, warning, critical
        """
        if yield_rate >= YieldCalculator.PK_BENCHMARKS['excellent']:
            return 'excellent'
        elif yield_rate >= YieldCalculator.PK_BENCHMARKS['good']:
            return 'good'
        elif yield_rate >= YieldCalculator.PK_BENCHMARKS['average']:
            return 'average'
        elif yield_rate >= YieldCalculator.PK_BENCHMARKS['warning']:
            return 'warning'
        else:
            return 'critical'

    @staticmethod
    def calculate_yield_improvement_potential(current_yield: float, target_yield: float,
                                              total_ffb: float) -> Dict:
        """
        Calculate potential improvement from yield optimization.

        Args:
            current_yield: Current average yield
            target_yield: Target yield
            total_ffb: Total FFB processed

        Returns:
            Dictionary with improvement potential
        """
        if current_yield <= 0:
            return {
                'additional_production': 0.0,
                'improvement_percentage': 0.0,
                'feasibility': 'invalid'
            }

        improvement_rate = (target_yield - current_yield) / current_yield
        additional_production = (target_yield - current_yield) * total_ffb

        # Assess feasibility
        if improvement_rate > 0.1:  # >10% improvement
            feasibility = 'aggressive'
        elif improvement_rate > 0.05:  # 5-10% improvement
            feasibility = 'moderate'
        else:
            feasibility = 'achievable'

        return {
            'additional_production': round(additional_production, 2),
            'improvement_rate': round(improvement_rate * 100, 2),
            'improvement_percentage': round(improvement_rate * 100, 2),
            'feasibility': feasibility
        }

    @staticmethod
    def format_yield_percentage(yield_rate: float) -> str:
        """
        Format yield as percentage string.

        Args:
            yield_rate: Yield rate as decimal

        Returns:
            Formatted percentage string
        """
        return f"{yield_rate * 100:.2f}%"

    @staticmethod
    def calculate_yield_trend(yields: List[float], periods: int = 7) -> Dict:
        """
        Calculate yield trend over time.

        Args:
            yields: List of yield values
            periods: Number of periods for moving average

        Returns:
            Dictionary with trend analysis
        """
        if len(yields) < 2:
            return {
                'direction': 'insufficient_data',
                'slope': 0.0,
                'strength': 'unknown'
            }

        # Calculate moving average
        if len(yields) >= periods:
            ma_current = statistics.mean(yields[-periods:])
            ma_previous = statistics.mean(yields[-periods*2:-periods]) if len(yields) >= periods * 2 else ma_current
        else:
            ma_current = statistics.mean(yields)
            ma_previous = ma_current

        # Calculate trend
        change = ma_current - ma_previous
        if abs(change) < 0.001:
            direction = 'stable'
        elif change > 0:
            direction = 'improving'
        else:
            direction = 'declining'

        # Calculate slope
        n = len(yields)
        x = list(range(n))
        x_mean = statistics.mean(x)
        y_mean = statistics.mean(yields)

        numerator = sum((x[i] - x_mean) * (yields[i] - y_mean) for i in range(n))
        denominator = sum((x[i] - x_mean) ** 2 for i in range(n))

        slope = numerator / denominator if denominator != 0 else 0

        # Calculate R-squared for trend strength
        y_pred = [slope * (x[i] - x_mean) + y_mean for i in range(n)]
        ss_res = sum((yields[i] - y_pred[i]) ** 2 for i in range(n))
        ss_tot = sum((yields[i] - y_mean) ** 2 for i in range(n))
        r_squared = 1 - (ss_res / ss_tot) if ss_tot > 0 else 0

        if r_squared > 0.7:
            strength = 'strong'
        elif r_squared > 0.4:
            strength = 'moderate'
        else:
            strength = 'weak'

        return {
            'direction': direction,
            'slope': round(slope, 6),
            'strength': strength,
            'change': round(change, 4),
            'current_ma': round(ma_current, 4),
            'previous_ma': round(ma_previous, 4)
        }

    @staticmethod
    def compare_yields(yield1: float, yield2: float) -> Dict:
        """
        Compare two yield values.

        Args:
            yield1: First yield value
            yield2: Second yield value

        Returns:
            Dictionary with comparison results
        """
        if yield2 == 0:
            return {
                'absolute_difference': 0.0,
                'percentage_difference': 0.0,
                'better_yield': 'invalid',
                'improvement': 0.0
            }

        absolute_diff = yield1 - yield2
        percentage_diff = (absolute_diff / yield2) * 100

        if abs(absolute_diff) < 0.001:
            better = 'equal'
            improvement = 0.0
        elif yield1 > yield2:
            better = 'yield1'
            improvement = percentage_diff
        else:
            better = 'yield2'
            improvement = -percentage_diff

        return {
            'absolute_difference': round(absolute_diff, 4),
            'percentage_difference': round(percentage_diff, 2),
            'better_yield': better,
            'improvement': round(improvement, 2)
        }


class YieldFormatter:
    """
    Utility class for formatting yield data.
    """

    @staticmethod
    def format_yield_report(yield_data: Dict) -> str:
        """
        Format yield data as a readable report.

        Args:
            yield_data: Dictionary containing yield metrics

        Returns:
            Formatted report string
        """
        lines = []

        # Header
        lines.append("=" * 60)
        lines.append("YIELD EFFICIENCY REPORT")
        lines.append("=" * 60)
        lines.append("")

        # CPO Yield
        if 'cpo_yield' in yield_data:
            cpo = yield_data['cpo_yield']
            lines.append(f"CPO Yield: {cpo['value']:.2%}")
            lines.append(f"  Status: {cpo['status'].upper()}")
            if 'variance' in cpo:
                variance = cpo['variance']
                lines.append(f"  Variance: {variance['absolute']:.4f} ({variance['percentage']:+.2f}%)")
            lines.append("")

        # PK Yield
        if 'pk_yield' in yield_data:
            pk = yield_data['pk_yield']
            lines.append(f"PK Yield: {pk['value']:.2%}")
            lines.append(f"  Status: {pk['status'].upper()}")
            if 'variance' in pk:
                variance = pk['variance']
                lines.append(f"  Variance: {variance['absolute']:.4f} ({variance['percentage']:+.2f}%)")
            lines.append("")

        # Total Oil
        if 'total_oil_yield' in yield_data:
            lines.append(f"Total Oil Yield: {yield_data['total_oil_yield']:.2%}")
            lines.append("")

        # Recommendations
        if 'recommendations' in yield_data and yield_data['recommendations']:
            lines.append("RECOMMENDATIONS:")
            for rec in yield_data['recommendations']:
                lines.append(f"  • {rec}")
            lines.append("")

        lines.append("=" * 60)

        return "\n".join(lines)

    @staticmethod
    def format_yield_table(yield_records: List[Dict]) -> str:
        """
        Format yield records as a table.

        Args:
            yield_records: List of yield record dictionaries

        Returns:
            Formatted table string
        """
        if not yield_records:
            return "No yield data available"

        # Determine columns
        headers = ['Date', 'Estate', 'CPO Yield', 'PK Yield', 'Status']
        rows = [headers]

        for record in yield_records:
            date = record.get('date', 'N/A')
            estate = record.get('estate_id', 'N/A')
            cpo_yield = f"{record.get('cpo_yield', 0):.2%}"
            pk_yield = f"{record.get('pk_yield', 0):.2%}"
            status = record.get('status', 'N/A')

            rows.append([date, str(estate), cpo_yield, pk_yield, status])

        # Calculate column widths
        col_widths = [max(len(str(row[i])) for row in rows) for i in range(len(headers))]

        # Format table
        lines = []
        # Header
        lines.append("  ".join(headers[i].ljust(col_widths[i]) for i in range(len(headers))))
        lines.append("-" * sum(col_widths) + "---")

        # Data rows
        for row in rows[1:]:
            lines.append("  ".join(str(row[i]).ljust(col_widths[i]) for i in range(len(row))))

        return "\n".join(lines)


class YieldBenchmark:
    """
    Utility class for yield benchmarking.
    """

    CPO_TARGETS = {
        'min': 0.18,   # 18% minimum
        'max': 0.23,   # 23% maximum
        'optimal': 0.205  # 20.5% optimal
    }

    PK_TARGETS = {
        'min': 0.04,   # 4% minimum
        'max': 0.06,   # 6% maximum
        'optimal': 0.05  # 5% optimal
    }

    @staticmethod
    def evaluate_cpo_performance(yield_rate: float) -> Dict:
        """
        Evaluate CPO performance against targets.

        Args:
            yield_rate: CPO yield rate

        Returns:
            Dictionary with evaluation results
        """
        status = YieldCalculator.assess_cpo_status(yield_rate)

        # Calculate score (0-100)
        if yield_rate >= YieldBenchmark.CPO_TARGETS['optimal']:
            score = 100
        elif yield_rate >= YieldBenchmark.CPO_TARGETS['min']:
            # Linear interpolation
            score = 70 + ((yield_rate - YieldBenchmark.CPO_TARGETS['min']) /
                         (YieldBenchmark.CPO_TARGETS['optimal'] - YieldBenchmark.CPO_TARGETS['min']) * 30)
        else:
            # Below minimum
            score = max(0, (yield_rate / YieldBenchmark.CPO_TARGETS['min']) * 70)

        return {
            'score': round(score, 1),
            'status': status,
            'target_range': f"{YieldBenchmark.CPO_TARGETS['min']:.1%} - {YieldBenchmark.CPO_TARGETS['max']:.1%}",
            'gap_to_optimal': round(yield_rate - YieldBenchmark.CPO_TARGETS['optimal'], 4),
            'performance_level': 'excellent' if score >= 90 else 'good' if score >= 80 else 'average' if score >= 70 else 'needs_improvement'
        }

    @staticmethod
    def evaluate_pk_performance(yield_rate: float) -> Dict:
        """
        Evaluate PK performance against targets.

        Args:
            yield_rate: PK yield rate

        Returns:
            Dictionary with evaluation results
        """
        status = YieldCalculator.assess_pk_status(yield_rate)

        # Calculate score (0-100)
        if yield_rate >= YieldBenchmark.PK_TARGETS['optimal']:
            score = 100
        elif yield_rate >= YieldBenchmark.PK_TARGETS['min']:
            # Linear interpolation
            score = 70 + ((yield_rate - YieldBenchmark.PK_TARGETS['min']) /
                         (YieldBenchmark.PK_TARGETS['optimal'] - YieldBenchmark.PK_TARGETS['min']) * 30)
        else:
            # Below minimum
            score = max(0, (yield_rate / YieldBenchmark.PK_TARGETS['min']) * 70)

        return {
            'score': round(score, 1),
            'status': status,
            'target_range': f"{YieldBenchmark.PK_TARGETS['min']:.2%} - {YieldBenchmark.PK_TARGETS['max']:.2%}",
            'gap_to_optimal': round(yield_rate - YieldBenchmark.PK_TARGETS['optimal'], 4),
            'performance_level': 'excellent' if score >= 90 else 'good' if score >= 80 else 'average' if score >= 70 else 'needs_improvement'
        }
