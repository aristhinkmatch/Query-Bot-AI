"""
HR Tools - Task 7
Palm Plantation Intelligence System

This module provides utility functions for HR productivity analysis,
performance tracking, and labor optimization.
"""

from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
import statistics
import math


class ProductivityCalculator:
    """
    Utility class for calculating HR productivity metrics.
    """

    @staticmethod
    def calculate_daily_productivity(tbs_produced: float,
                                    hours_worked: float,
                                    workers_count: int) -> Dict:
        """
        Calculate daily productivity metrics.

        Args:
            tbs_produced: Total TBS produced (kg)
            hours_worked: Total hours worked
            workers_count: Number of workers

        Returns:
            Dictionary with productivity metrics
        """
        if workers_count <= 0 or hours_worked <= 0:
            return {
                'tbs_per_worker': 0,
                'tbs_per_hour': 0,
                'tbs_per_worker_hour': 0
            }

        tbs_per_worker = tbs_produced / workers_count
        tbs_per_hour = tbs_produced / hours_worked
        tbs_per_worker_hour = tbs_per_worker / hours_worked

        return {
            'tbs_per_worker': round(tbs_per_worker, 2),
            'tbs_per_hour': round(tbs_per_hour, 2),
            'tbs_per_worker_hour': round(tbs_per_worker_hour, 2)
        }

    @staticmethod
    def calculate_productivity_rate(current_productivity: float,
                                   baseline_productivity: float) -> float:
        """
        Calculate productivity rate change percentage.

        Args:
            current_productivity: Current productivity value
            baseline_productivity: Baseline productivity value

        Returns:
            Percentage change (positive = improvement, negative = decline)
        """
        if baseline_productivity <= 0:
            return 0.0

        rate = ((current_productivity - baseline_productivity) / baseline_productivity) * 100
        return round(rate, 2)

    @staticmethod
    def calculate_efficiency_score(productivity: float,
                                  quality_score: float,
                                  safety_score: float,
                                  attendance_rate: float) -> float:
        """
        Calculate overall efficiency score.

        Args:
            productivity: Productivity score (0-100)
            quality_score: Quality score (0-100)
            safety_score: Safety score (0-100)
            attendance_rate: Attendance rate (0-1)

        Returns:
            Overall efficiency score (0-100)
        """
        # Weighted scoring
        weights = {
            'productivity': 0.4,  # 40% weight
            'quality': 0.3,       # 30% weight
            'safety': 0.2,        # 20% weight
            'attendance': 0.1     # 10% weight
        }

        efficiency = (
            (productivity / 100) * weights['productivity'] +
            (quality_score / 100) * weights['quality'] +
            (safety_score / 100) * weights['safety'] +
            (attendance_rate) * weights['attendance']
        ) * 100

        return round(efficiency, 2)

    @staticmethod
    def calculate_team_performance(worker_metrics: List[Dict]) -> Dict:
        """
        Calculate team-level performance metrics.

        Args:
            worker_metrics: List of worker performance dictionaries

        Returns:
            Dictionary with team performance metrics
        """
        if not worker_metrics:
            return {
                'average_productivity': 0,
                'total_production': 0,
                'top_performers': [],
                'needs_training': [],
                'team_efficiency': 0
            }

        # Calculate metrics
        productivities = [w.get('productivity', 0) for w in worker_metrics]
        qualities = [w.get('quality_score', 0) for w in worker_metrics]
        safeties = [w.get('safety_score', 0) for w in worker_metrics]
        attendances = [w.get('attendance_rate', 0) for w in worker_metrics]

        # Team averages
        avg_productivity = statistics.mean(productivities)
        avg_quality = statistics.mean(qualities)
        avg_safety = statistics.mean(safeties)
        avg_attendance = statistics.mean(attendances)

        # Calculate team efficiency
        team_efficiency = ProductivityCalculator.calculate_efficiency_score(
            avg_productivity, avg_quality, avg_safety, avg_attendance
        )

        # Identify top performers (top 25%)
        sorted_workers = sorted(worker_metrics,
                               key=lambda x: x.get('productivity', 0),
                               reverse=True)
        top_count = max(1, len(sorted_workers) // 4)
        top_performers = [w.get('name', f'Worker {i+1}')
                         for i in range(top_count)]

        # Identify workers needing training (bottom 25%)
        needs_training = [w.get('name', f'Worker {i+1}')
                         for i in range(len(sorted_workers) - top_count, len(sorted_workers))]

        return {
            'average_productivity': round(avg_productivity, 2),
            'average_quality': round(avg_quality, 2),
            'average_safety': round(avg_safety, 2),
            'average_attendance': round(avg_attendance, 4),
            'team_efficiency': round(team_efficiency, 2),
            'top_performers': top_performers,
            'needs_training': needs_training,
            'total_workers': len(worker_metrics)
        }

    @staticmethod
    def calculate_labor_cost_per_kg(tbs_produced: float,
                                   labor_cost: float) -> float:
        """
        Calculate labor cost per kg TBS produced.

        Args:
            tbs_produced: Total TBS produced (kg)
            labor_cost: Total labor cost

        Returns:
            Cost per kg (currency per kg)
        """
        if tbs_produced <= 0:
            return 0.0

        cost_per_kg = labor_cost / tbs_produced
        return round(cost_per_kg, 4)


class PerformanceAnalyzer:
    """
    Utility class for performance analysis and benchmarking.
    """

    @staticmethod
    def calculate_performance_trend(daily_productivities: List[float],
                                   days: int = 30) -> Dict:
        """
        Calculate productivity trend over time.

        Args:
            daily_productivities: List of daily productivity values
            days: Number of days to analyze

        Returns:
            Dictionary with trend analysis
        """
        if len(daily_productivities) < 7:
            return {
                'trend': 'insufficient_data',
                'trend_value': 0,
                'trend_percentage': 0
            }

        # Calculate linear trend
        n = len(daily_productivities)
        x = list(range(n))

        x_mean = statistics.mean(x)
        y_mean = statistics.mean(daily_productivities)

        numerator = sum((x[i] - x_mean) * (daily_productivities[i] - y_mean) for i in range(n))
        denominator = sum((x[i] - x_mean) ** 2 for i in range(n))

        if denominator == 0:
            return {'trend': 'stable', 'trend_value': 0, 'trend_percentage': 0}

        slope = numerator / denominator

        # Determine trend direction
        if slope > 5:
            trend = 'improving'
        elif slope < -5:
            trend = 'declining'
        else:
            trend = 'stable'

        # Calculate trend percentage
        avg_productivity = statistics.mean(daily_productivities)
        trend_percentage = (slope / avg_productivity) * 100 if avg_productivity > 0 else 0

        return {
            'trend': trend,
            'trend_value': round(slope, 2),
            'trend_percentage': round(trend_percentage, 2),
            'average_productivity': round(avg_productivity, 2),
            'current_productivity': round(daily_productivities[-1], 2) if daily_productivities else 0
        }

    @staticmethod
    def benchmark_performance(worker_productivity: float,
                            team_average: float,
                            company_average: float,
                            industry_benchmark: float) -> Dict:
        """
        Benchmark worker performance against various standards.

        Args:
            worker_productivity: Worker's productivity
            team_average: Team average productivity
            company_average: Company average productivity
            industry_benchmark: Industry benchmark productivity

        Returns:
            Dictionary with benchmarking results
        """
        benchmarks = {
            'team': {
                'value': team_average,
                'ratio': round(worker_productivity / team_average, 2) if team_average > 0 else 0,
                'status': 'above' if worker_productivity > team_average else 'below'
            },
            'company': {
                'value': company_average,
                'ratio': round(worker_productivity / company_average, 2) if company_average > 0 else 0,
                'status': 'above' if worker_productivity > company_average else 'below'
            },
            'industry': {
                'value': industry_benchmark,
                'ratio': round(worker_productivity / industry_benchmark, 2) if industry_benchmark > 0 else 0,
                'status': 'above' if worker_productivity > industry_benchmark else 'below'
            }
        }

        # Determine overall performance level
        ratios = [b['ratio'] for b in benchmarks.values() if b['value'] > 0]
        avg_ratio = statistics.mean(ratios) if ratios else 1.0

        if avg_ratio >= 1.2:
            performance_level = 'excellent'
        elif avg_ratio >= 1.1:
            performance_level = 'above_average'
        elif avg_ratio >= 0.9:
            performance_level = 'average'
        elif avg_ratio >= 0.8:
            performance_level = 'below_average'
        else:
            performance_level = 'poor'

        return {
            'benchmarks': benchmarks,
            'average_ratio': round(avg_ratio, 2),
            'performance_level': performance_level,
            'percentile_estimate': min(99, max(1, int(avg_ratio * 50)))
        }

    @staticmethod
    def identify_performance_patterns(worker_data: List[Dict]) -> Dict:
        """
        Identify patterns in worker performance.

        Args:
            worker_data: List of worker performance records

        Returns:
            Dictionary with pattern analysis
        """
        if len(worker_data) < 7:
            return {'status': 'insufficient_data'}

        # Analyze time-based patterns
        time_patterns = PerformanceAnalyzer._analyze_time_patterns(worker_data)

        # Analyze block-based patterns
        block_patterns = PerformanceAnalyzer._analyze_block_patterns(worker_data)

        # Analyze weather impact
        weather_patterns = PerformanceAnalyzer._analyze_weather_patterns(worker_data)

        return {
            'status': 'success',
            'time_patterns': time_patterns,
            'block_patterns': block_patterns,
            'weather_patterns': weather_patterns
        }

    @staticmethod
    def _analyze_time_patterns(worker_data: List[Dict]) -> Dict:
        """Analyze time-based performance patterns."""
        # Group by day of week
        day_performance = {}
        for record in worker_data:
            day = record.get('date', '').strftime('%A') if record.get('date') else 'Unknown'
            if day not in day_performance:
                day_performance[day] = []
            day_performance[day].append(record.get('productivity', 0))

        # Calculate average by day
        day_averages = {
            day: statistics.mean(values)
            for day, values in day_performance.items()
        }

        # Find best and worst days
        if day_averages:
            best_day = max(day_averages.keys(), key=lambda k: day_averages[k])
            worst_day = min(day_averages.keys(), key=lambda k: day_averages[k])
        else:
            best_day = worst_day = None

        return {
            'best_day': best_day,
            'best_day_average': round(day_averages.get(best_day, 0), 2),
            'worst_day': worst_day,
            'worst_day_average': round(day_averages.get(worst_day, 0), 2),
            'day_variance': round(statistics.stdev(day_averages.values()) if len(day_averages) > 1 else 0, 2)
        }

    def _analyze_block_patterns(worker_data: List[Dict]) -> Dict:
        """Analyze block-based performance patterns."""
        # Group by block
        block_performance = {}
        for record in worker_data:
            block = record.get('block', 'Unknown')
            if block not in block_performance:
                block_performance[block] = []
            block_performance[block].append(record.get('productivity', 0))

        # Calculate average by block
        block_averages = {
            block: statistics.mean(values)
            for block, values in block_performance.items()
        }

        # Find best and worst blocks
        if block_averages:
            best_block = max(block_averages.keys(), key=lambda k: block_averages[k])
            worst_block = min(block_averages.keys(), key=lambda k: block_averages[k])
        else:
            best_block = worst_block = None

        return {
            'best_block': best_block,
            'best_block_average': round(block_averages.get(best_block, 0), 2),
            'worst_block': worst_block,
            'worst_block_average': round(block_averages.get(worst_block, 0), 2),
            'block_variance': round(statistics.stdev(block_averages.values()) if len(block_averages) > 1 else 0, 2)
        }

    def _analyze_weather_patterns(worker_data: List[Dict]) -> Dict:
        """Analyze weather impact on performance."""
        # This would integrate with weather data in production
        # For now, return placeholder analysis
        return {
            'weather_correlation': 0.65,
            'optimal_conditions': {
                'temperature': '26-30°C',
                'humidity': '60-75%',
                'rainfall': 'Minimal'
            },
            'impact_summary': 'Weather conditions moderately affect productivity'
        }


class LaborOptimizer:
    """
    Utility class for labor allocation optimization.
    """

    @staticmethod
    def optimize_worker_allocation(worker_skills: Dict,
                                  block_requirements: Dict,
                                  worker_count: int) -> Dict:
        """
        Optimize worker allocation across blocks.

        Args:
            worker_skills: Dictionary mapping worker ID to skill level
            block_requirements: Dictionary mapping block to difficulty level
            worker_count: Number of workers available

        Returns:
            Dictionary with optimal allocation
        """
        # Simple greedy algorithm for worker allocation
        allocations = {}
        unassigned_blocks = list(block_requirements.keys())

        # Sort workers by skill (highest first)
        sorted_workers = sorted(worker_skills.items(),
                              key=lambda x: x[1],
                              reverse=True)

        # Sort blocks by difficulty (highest first)
        sorted_blocks = sorted(block_requirements.items(),
                             key=lambda x: x[1],
                             reverse=True)

        # Allocate workers to blocks
        for i, (worker_id, skill) in enumerate(sorted_workers):
            if i < len(sorted_blocks):
                block_id = sorted_blocks[i][0]
                allocations[worker_id] = {
                    'block': block_id,
                    'skill_match': min(skill / sorted_blocks[i][1], 1.0) if sorted_blocks[i][1] > 0 else 1.0
                }

        # Calculate allocation efficiency
        total_match = sum(alloc['skill_match'] for alloc in allocations.values())
        efficiency = (total_match / len(allocations) * 100) if allocations else 0

        return {
            'allocations': allocations,
            'efficiency': round(efficiency, 2),
            'allocated_workers': len(allocations),
            'unallocated_workers': max(0, worker_count - len(allocations))
        }

    @staticmethod
    def calculate_optimal_team_size(production_target: float,
                                   worker_productivity: float,
                                   block_difficulty: float) -> int:
        """
        Calculate optimal team size for a block.

        Args:
            production_target: Target production (kg)
            worker_productivity: Average worker productivity (kg/day)
            block_difficulty: Block difficulty factor (1.0 = normal, >1.0 = difficult)

        Returns:
            Optimal number of workers
        """
        if worker_productivity <= 0:
            return 1

        adjusted_productivity = worker_productivity / block_difficulty
        optimal_size = math.ceil(production_target / adjusted_productivity)

        return max(1, optimal_size)

    @staticmethod
    def calculate_labor_cost_optimization(current_cost: float,
                                         optimized_allocation: Dict) -> Dict:
        """
        Calculate cost savings from labor optimization.

        Args:
            current_cost: Current labor cost
            optimized_allocation: Optimized allocation data

        Returns:
            Dictionary with cost optimization metrics
        """
        # Simplified cost calculation
        efficiency = optimized_allocation.get('efficiency', 0)
        allocated_workers = optimized_allocation.get('allocated_workers', 0)

        # Estimate cost reduction based on efficiency improvement
        cost_reduction_percentage = max(0, (efficiency - 70) * 0.5)  # 0.5% per 1% efficiency above 70%
        optimized_cost = current_cost * (1 - cost_reduction_percentage / 100)
        savings = current_cost - optimized_cost

        return {
            'current_cost': current_cost,
            'optimized_cost': round(optimized_cost, 2),
            'cost_savings': round(savings, 2),
            'savings_percentage': round(cost_reduction_percentage, 2),
            'efficiency_gain': round(efficiency - 70, 2) if efficiency > 70 else 0
        }


class TrainingImpactAnalyzer:
    """
    Utility class for analyzing training impact on productivity.
    """

    @staticmethod
    def calculate_training_impact(before_metrics: Dict,
                                 after_metrics: Dict) -> Dict:
        """
        Calculate the impact of training on productivity.

        Args:
            before_metrics: Pre-training metrics
            after_metrics: Post-training metrics

        Returns:
            Dictionary with training impact analysis
        """
        # Calculate improvements
        productivity_change = (
            ((after_metrics.get('productivity', 0) - before_metrics.get('productivity', 0))
             / before_metrics.get('productivity', 1)) * 100
        )

        quality_change = (
            ((after_metrics.get('quality_score', 0) - before_metrics.get('quality_score', 0))
             / before_metrics.get('quality_score', 1)) * 100
        )

        safety_change = (
            ((after_metrics.get('safety_score', 0) - before_metrics.get('safety_score', 0))
             / before_metrics.get('safety_score', 1)) * 100
        )

        # Calculate overall improvement score
        overall_improvement = (productivity_change + quality_change + safety_change) / 3

        # Determine training effectiveness
        if overall_improvement >= 20:
            effectiveness = 'highly_effective'
        elif overall_improvement >= 10:
            effectiveness = 'effective'
        elif overall_improvement >= 5:
            effectiveness = 'moderately_effective'
        elif overall_improvement >= 0:
            effectiveness = 'minimally_effective'
        else:
            effectiveness = 'ineffective'

        return {
            'productivity_change': round(productivity_change, 2),
            'quality_change': round(quality_change, 2),
            'safety_change': round(safety_change, 2),
            'overall_improvement': round(overall_improvement, 2),
            'effectiveness_rating': effectiveness,
            'roi_estimate': round(overall_improvement * 1.5, 2)  # Estimated ROI
        }

    @staticmethod
    def identify_training_needs(worker_performances: List[Dict]) -> Dict:
        """
        Identify workers who would benefit from training.

        Args:
            worker_performances: List of worker performance data

        Returns:
            Dictionary with training needs analysis
        """
        if not worker_performances:
            return {'status': 'no_data'}

        # Calculate average performance
        productivities = [w.get('productivity', 0) for w in worker_performances]
        qualities = [w.get('quality_score', 0) for w in worker_performances]
        safeties = [w.get('safety_score', 0) for w in worker_performances]

        avg_productivity = statistics.mean(productivities)
        avg_quality = statistics.mean(qualities)
        avg_safety = statistics.mean(safeties)

        # Identify training needs
        needs_training = []
        needs_advanced_training = []
        ready_for_mentoring = []

        for worker in worker_performances:
            name = worker.get('name', 'Unknown')
            productivity = worker.get('productivity', 0)
            quality = worker.get('quality_score', 0)
            safety = worker.get('safety_score', 0)

            # Determine training type needed
            if productivity < avg_productivity * 0.8 or quality < avg_quality * 0.85:
                needs_training.append(name)
            elif productivity > avg_productivity * 1.2 and quality > avg_quality * 1.1:
                ready_for_mentoring.append(name)
            elif productivity < avg_productivity * 0.7 or quality < avg_quality * 0.75:
                needs_advanced_training.append(name)

        return {
            'status': 'success',
            'needs_training': needs_training,
            'needs_advanced_training': needs_advanced_training,
            'ready_for_mentoring': ready_for_mentoring,
            'training_recommendations': {
                'basic_training_count': len(needs_training),
                'advanced_training_count': len(needs_advanced_training),
                'mentoring_opportunities': len(ready_for_mentoring)
            }
        }


class HRFormatter:
    """
    Utility class for formatting HR data for display.
    """

    @staticmethod
    def format_productivity_report(report_data: Dict) -> str:
        """
        Format productivity report as readable text.

        Args:
            report_data: Productivity report data

        Returns:
            Formatted report string
        """
        lines = []
        lines.append("=" * 70)
        lines.append("HR PRODUCTIVITY REPORT")
        lines.append("=" * 70)
        lines.append("")

        # Executive summary
        summary = report_data.get('summary', {})
        lines.append("EXECUTIVE SUMMARY:")
        lines.append(f"  Total Workers: {summary.get('total_workers', 0)}")
        lines.append(f"  Average Productivity: {summary.get('average_productivity', 0):.2f} kg/worker/day")
        lines.append(f"  Team Efficiency: {summary.get('team_efficiency', 0):.2f}%")
        lines.append("")

        # Top performers
        top_performers = summary.get('top_performers', [])
        if top_performers:
            lines.append("TOP PERFORMERS:")
            for performer in top_performers:
                lines.append(f"  • {performer}")
            lines.append("")

        # Training needs
        training_needs = report_data.get('training_needs', {})
        if training_needs:
            lines.append("TRAINING RECOMMENDATIONS:")
            needs = training_needs.get('needs_training', [])
            if needs:
                lines.append(f"  Workers needing training: {len(needs)}")
                lines.append(f"  Workers: {', '.join(needs[:5])}")
            lines.append("")

        lines.append("=" * 70)

        return "\n".join(lines)

    @staticmethod
    def format_performance_benchmarking(benchmark_data: Dict) -> str:
        """
        Format performance benchmarking data.

        Args:
            benchmark_data: Benchmarking data

        Returns:
            Formatted report string
        """
        lines = []
        lines.append("=" * 70)
        lines.append("PERFORMANCE BENCHMARKING REPORT")
        lines.append("=" * 70)
        lines.append("")

        benchmarks = benchmark_data.get('benchmarks', {})
        for benchmark_name, benchmark_info in benchmarks.items():
            lines.append(f"{benchmark_name.upper()} BENCHMARK:")
            lines.append(f"  Average: {benchmark_info['value']:.2f} kg/worker/day")
            lines.append(f"  Performance Ratio: {benchmark_info['ratio']:.2f}x")
            lines.append(f"  Status: {benchmark_info['status'].title()}")
            lines.append("")

        performance_level = benchmark_data.get('performance_level', 'unknown')
        lines.append(f"Overall Performance Level: {performance_level.upper()}")
        lines.append("")

        lines.append("=" * 70)

        return "\n".join(lines)

    @staticmethod
    def format_labor_optimization(optimization_data: Dict) -> str:
        """
        Format labor optimization results.

        Args:
            optimization_data: Optimization data

        Returns:
            Formatted report string
        """
        lines = []
        lines.append("=" * 70)
        lines.append("LABOR OPTIMIZATION REPORT")
        lines.append("=" * 70)
        lines.append("")

        allocations = optimization_data.get('allocations', {})
        if allocations:
            lines.append("WORKER ALLOCATIONS:")
            for worker_id, allocation in allocations.items():
                lines.append(f"  Worker {worker_id}: Block {allocation['block']} "
                           f"(Skill Match: {allocation['skill_match']:.2f})")
            lines.append("")

        efficiency = optimization_data.get('efficiency', 0)
        lines.append(f"Allocation Efficiency: {efficiency:.2f}%")
        lines.append("")

        cost_optimization = optimization_data.get('cost_optimization', {})
        if cost_optimization:
            lines.append("COST OPTIMIZATION:")
            lines.append(f"  Current Cost: ${cost_optimization.get('current_cost', 0):.2f}")
            lines.append(f"  Optimized Cost: ${cost_optimization.get('optimized_cost', 0):.2f}")
            lines.append(f"  Savings: ${cost_optimization.get('cost_savings', 0):.2f} "
                        f"({cost_optimization.get('savings_percentage', 0):.2f}%)")
            lines.append("")

        lines.append("=" * 70)

        return "\n".join(lines)
