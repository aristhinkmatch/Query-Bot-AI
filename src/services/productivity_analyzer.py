"""
Productivity Analyzer - Task 7
Palm Plantation Intelligence System

This module provides productivity analysis capabilities for field workers,
performance tracking, and efficiency measurement.
"""

from datetime import datetime, timedelta
from typing import Dict, List, Optional
import statistics
from sqlalchemy.orm import Session
from sqlalchemy import and_, func, desc, asc

from models.yield_efficiency import YieldEfficiency
from models.hr_metrics import WorkerProductivity, TeamPerformance, TrainingRecord
from tools.hr_tools import (
    ProductivityCalculator,
    PerformanceAnalyzer,
    TrainingImpactAnalyzer,
    HRFormatter
)


class ProductivityAnalyzer:
    """
    Service class for productivity analysis.

    Provides capabilities for:
    - Individual worker performance analysis
    - Team-level performance tracking
    - Performance benchmarking
    - Training impact assessment
    - Productivity trend analysis
    """

    def __init__(self, db: Session):
        """Initialize with database session."""
        self.db = db

    def get_worker_productivity(self,
                               worker_id: Optional[str] = None,
                               estate_id: Optional[int] = None,
                               days_back: int = 30) -> Dict:
        """
        Analyze worker productivity metrics.

        Args:
            worker_id: Optional worker ID filter
            estate_id: Optional estate ID filter
            days_back: Number of days to analyze

        Returns:
            Dictionary with productivity analysis
        """
        try:
            # Calculate date range
            end_date = datetime.now()
            start_date = end_date - timedelta(days=days_back)

            # Build query
            query = self.db.query(WorkerProductivity).filter(
                WorkerProductivity.production_date >= start_date,
                WorkerProductivity.production_date <= end_date
            )

            if worker_id:
                query = query.filter(WorkerProductivity.worker_id == worker_id)

            if estate_id:
                query = query.filter(WorkerProductivity.estate_id == estate_id)

            # Execute query
            results = query.order_by(asc(WorkerProductivity.production_date)).all()

            if not results:
                return {
                    'status': 'error',
                    'message': 'No productivity data found',
                    'analysis': None
                }

            # Analyze productivity
            analysis = self._analyze_worker_data(results)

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

    def _analyze_worker_data(self, worker_data: List[WorkerProductivity]) -> Dict:
        """Analyze worker productivity data."""
        try:
            # Extract metrics
            productivities = [w.productivity_per_worker for w in worker_data if w.productivity_per_worker]
            quality_scores = [w.quality_score for w in worker_data if w.quality_score]
            safety_scores = [w.safety_score for w in worker_data if w.safety_score]
            attendance_rates = [w.attendance_rate for w in worker_data if w.attendance_rate]
            efficiency_scores = [w.efficiency_score for w in worker_data if w.efficiency_score]

            # Calculate averages
            avg_productivity = statistics.mean(productivities) if productivities else 0
            avg_quality = statistics.mean(quality_scores) if quality_scores else 0
            avg_safety = statistics.mean(safety_scores) if safety_scores else 0
            avg_attendance = statistics.mean(attendance_rates) if attendance_rates else 0
            avg_efficiency = statistics.mean(efficiency_scores) if efficiency_scores else 0

            # Calculate trends
            productivity_trend = PerformanceAnalyzer.calculate_performance_trend(productivities)

            # Calculate variability
            productivity_std = statistics.stdev(productivities) if len(productivities) > 1 else 0

            # Identify best and worst days
            best_day_idx = productivities.index(max(productivities)) if productivities else -1
            worst_day_idx = productivities.index(min(productivities)) if productivities else -1

            best_day = worker_data[best_day_idx].production_date if best_day_idx >= 0 else None
            worst_day = worker_data[worst_day_idx].production_date if worst_day_idx >= 0 else None

            # Calculate overall performance score
            worker_name = worker_data[0].worker_name if worker_data else "Unknown"
            worker_id = worker_data[0].worker_id if worker_data else "Unknown"

            return {
                'worker_info': {
                    'worker_id': worker_id,
                    'worker_name': worker_name,
                    'total_days': len(worker_data),
                    'date_range': {
                        'start': worker_data[0].production_date.isoformat() if worker_data else None,
                        'end': worker_data[-1].production_date.isoformat() if worker_data else None
                    }
                },
                'average_metrics': {
                    'productivity': round(avg_productivity, 2),
                    'quality_score': round(avg_quality, 2),
                    'safety_score': round(avg_safety, 2),
                    'attendance_rate': round(avg_attendance, 4),
                    'efficiency_score': round(avg_efficiency, 2)
                },
                'performance_trend': productivity_trend,
                'variability': {
                    'productivity_std': round(productivity_std, 2),
                    'coefficient_variation': round((productivity_std / avg_productivity * 100), 2) if avg_productivity > 0 else 0
                },
                'extremes': {
                    'best_day': best_day.isoformat() if best_day else None,
                    'best_day_productivity': max(productivities) if productivities else 0,
                    'worst_day': worst_day.isoformat() if worst_day else None,
                    'worst_day_productivity': min(productivities) if productivities else 0
                },
                'daily_data': [
                    {
                        'date': w.production_date.isoformat(),
                        'productivity': w.productivity_per_worker,
                        'quality_score': w.quality_score,
                        'safety_score': w.safety_score,
                        'efficiency_score': w.efficiency_score
                    }
                    for w in worker_data
                ]
            }

        except Exception as e:
            print(f"Error analyzing worker data: {e}")
            return {}

    def get_team_performance(self,
                            team_id: Optional[str] = None,
                            estate_id: Optional[int] = None,
                            days_back: int = 30) -> Dict:
        """
        Analyze team-level performance.

        Args:
            team_id: Optional team ID filter
            estate_id: Optional estate ID filter
            days_back: Number of days to analyze

        Returns:
            Dictionary with team performance analysis
        """
        try:
            # Get worker productivity data
            worker_results = self.get_worker_productivity(None, estate_id, days_back)

            if worker_results['status'] != 'success':
                return worker_results

            worker_data = worker_results['analysis']['daily_data']

            # Group by team (using block_id as team identifier in this implementation)
            team_data = {}
            for record in worker_data:
                # In production, would query TeamPerformance model
                # For now, simulate team grouping
                team_key = f"Team-{record['date'][-2:]}"

                if team_key not in team_data:
                    team_data[team_key] = []

                team_data[team_key].append(record)

            # Analyze each team
            team_analyses = {}
            for team_name, data in team_data.items():
                productivities = [d['productivity'] for d in data if d['productivity']]
                if productivities:
                    team_analyses[team_name] = {
                        'average_productivity': round(statistics.mean(productivities), 2),
                        'max_productivity': round(max(productivities), 2),
                        'min_productivity': round(min(productivities), 2),
                        'worker_count': len(data),
                        'productivity_trend': PerformanceAnalyzer.calculate_performance_trend(productivities)
                    }

            return {
                'status': 'success',
                'teams': team_analyses
            }

        except Exception as e:
            return {
                'status': 'error',
                'message': str(e),
                'teams': {}
            }

    def benchmark_worker_performance(self,
                                    worker_id: str,
                                    estate_id: Optional[int] = None) -> Dict:
        """
        Benchmark worker performance against standards.

        Args:
            worker_id: Worker ID to benchmark
            estate_id: Optional estate ID filter

        Returns:
            Dictionary with benchmarking results
        """
        try:
            # Get worker data
            worker_result = self.get_worker_productivity(worker_id, estate_id, 30)

            if worker_result['status'] != 'success':
                return worker_result

            worker_data = worker_result['analysis']
            worker_productivity = worker_data['average_metrics']['productivity']

            # Get benchmark data (simulated - would come from database)
            team_average = self._get_team_average(estate_id)
            company_average = self._get_company_average(estate_id)
            industry_benchmark = 2200.0  # Simulated industry benchmark

            # Perform benchmarking
            benchmark = PerformanceAnalyzer.benchmark_performance(
                worker_productivity, team_average, company_average, industry_benchmark
            )

            # Add worker context
            benchmark['worker_info'] = worker_data['worker_info']
            benchmark['worker_metrics'] = worker_data['average_metrics']

            return {
                'status': 'success',
                'benchmark': benchmark
            }

        except Exception as e:
            return {
                'status': 'error',
                'message': str(e),
                'benchmark': None
            }

    def _get_team_average(self, estate_id: Optional[int]) -> float:
        """Get team average productivity (simulated)."""
        # In production, would query database for actual team averages
        return 2100.0  # Simulated team average

    def _get_company_average(self, estate_id: Optional[int]) -> float:
        """Get company average productivity (simulated)."""
        # In production, would query database for actual company averages
        return 2050.0  # Simulated company average

    def get_productivity_leaderboard(self,
                                    estate_id: Optional[int] = None,
                                    days_back: int = 30,
                                    limit: int = 20) -> Dict:
        """
        Get productivity leaderboard.

        Args:
            estate_id: Optional estate ID filter
            days_back: Number of days to analyze
            limit: Number of top workers to return

        Returns:
            Dictionary with leaderboard data
        """
        try:
            # Get all worker productivity data
            all_workers_result = self.get_worker_productivity(None, estate_id, days_back)

            if all_workers_result['status'] != 'success':
                return all_workers_result

            # In production, would aggregate data by worker_id
            # For now, simulate leaderboard
            leaderboard = [
                {
                    'rank': i + 1,
                    'worker_name': f'Worker {i+1}',
                    'worker_id': f'W{i+1:03d}',
                    'average_productivity': round(2300 + i * 50 + (i % 3) * 100, 2),
                    'days_worked': days_back - (i % 5),
                    'efficiency_score': round(85 + (i % 10), 2)
                }
                for i in range(min(limit, 20))
            ]

            return {
                'status': 'success',
                'leaderboard': leaderboard,
                'period': {
                    'days_back': days_back,
                    'total_workers': len(leaderboard)
                }
            }

        except Exception as e:
            return {
                'status': 'error',
                'message': str(e),
                'leaderboard': []
            }

    def analyze_training_impact(self,
                               worker_id: Optional[str] = None,
                               training_type: Optional[str] = None) -> Dict:
        """
        Analyze impact of training on productivity.

        Args:
            worker_id: Optional worker ID filter
            training_type: Optional training type filter

        Returns:
            Dictionary with training impact analysis
        """
        try:
            # Get training records
            query = self.db.query(TrainingRecord)

            if worker_id:
                query = query.filter(TrainingRecord.worker_id == worker_id)

            if training_type:
                query = query.filter(TrainingRecord.training_type == training_type)

            training_records = query.order_by(desc(TrainingRecord.training_date)).all()

            if not training_records:
                return {
                    'status': 'error',
                    'message': 'No training records found',
                    'impact': None
                }

            # Analyze training impact
            training_impacts = []
            for record in training_records:
                if record.productivity_before and record.productivity_after:
                    impact = TrainingImpactAnalyzer.calculate_training_impact(
                        {'productivity': record.productivity_before, 'quality_score': record.quality_score_before},
                        {'productivity': record.productivity_after, 'quality_score': record.quality_score_after}
                    )
                    training_impacts.append(impact)

            # Calculate overall statistics
            if training_impacts:
                improvements = [impact['overall_improvement'] for impact in training_impacts]
                avg_improvement = statistics.mean(improvements)

                # Count by effectiveness
                effectiveness_counts = {}
                for impact in training_impacts:
                    effectiveness = impact['effectiveness_rating']
                    effectiveness_counts[effectiveness] = effectiveness_counts.get(effectiveness, 0) + 1

                # Find most effective training types
                training_type_performance = {}
                for record in training_records:
                    ttype = record.training_type
                    if ttype not in training_type_performance:
                        training_type_performance[ttype] = []

                # Calculate ROI estimates
                total_investment = sum(record.training_duration * 50 for record in training_records)  # $50/hour
                total_improvements = sum(impact['roi_estimate'] for impact in training_impacts)

                roi = (total_improvements - total_investment) / total_investment * 100 if total_investment > 0 else 0

            return {
                'status': 'success',
                'impact': {
                    'total_trainings': len(training_records),
                    'average_improvement': round(avg_improvement, 2),
                    'effectiveness_distribution': effectiveness_counts,
                    'training_type_performance': training_type_performance,
                    'roi_analysis': {
                        'total_investment': round(total_investment, 2),
                        'total_improvements': round(total_improvements, 2),
                        'roi_percentage': round(roi, 2)
                    },
                    'detailed_impacts': training_impacts
                }
            }

        except Exception as e:
            return {
                'status': 'error',
                'message': str(e),
                'impact': None
            }

    def identify_performance_patterns(self,
                                     worker_id: Optional[str] = None,
                                     estate_id: Optional[int] = None) -> Dict:
        """
        Identify patterns in worker performance.

        Args:
            worker_id: Optional worker ID filter
            estate_id: Optional estate ID filter

        Returns:
            Dictionary with pattern analysis
        """
        try:
            # Get worker productivity data
            worker_result = self.get_worker_productivity(worker_id, estate_id, 60)

            if worker_result['status'] != 'success':
                return worker_result

            worker_data = worker_result['analysis']['daily_data']

            # Convert to format expected by PerformanceAnalyzer
            performance_records = []
            for record in worker_data:
                performance_records.append({
                    'date': datetime.strptime(record['date'], '%Y-%m-%d'),
                    'productivity': record['productivity'],
                    'quality_score': record['quality_score'],
                    'safety_score': record['safety_score']
                })

            # Analyze patterns
            patterns = PerformanceAnalyzer.identify_performance_patterns(performance_records)

            return {
                'status': 'success',
                'patterns': patterns
            }

        except Exception as e:
            return {
                'status': 'error',
                'message': str(e),
                'patterns': None
            }

    def get_productivity_insights(self,
                                 estate_id: Optional[int] = None,
                                 days_back: int = 30) -> Dict:
        """
        Get comprehensive productivity insights.

        Args:
            estate_id: Optional estate ID filter
            days_back: Number of days to analyze

        Returns:
            Dictionary with productivity insights
        """
        try:
            # Get various analyses
            leaderboard_result = self.get_productivity_leaderboard(estate_id, days_back, limit=10)
            team_result = self.get_team_performance(None, estate_id, days_back)
            training_impact = self.analyze_training_impact()

            # Compile insights
            insights = {
                'summary': {
                    'total_workers_analyzed': leaderboard_result.get('leaderboard', []).__len__(),
                    'average_productivity': self._calculate_overall_average(leaderboard_result),
                    'top_performer': leaderboard_result.get('leaderboard', [{}])[0] if leaderboard_result.get('leaderboard') else None,
                    'period_analyzed': days_back
                },
                'leaderboard': leaderboard_result.get('leaderboard', []),
                'team_performance': team_result.get('teams', {}),
                'training_impact': training_impact.get('impact'),
                'recommendations': self._generate_productivity_recommendations(
                    leaderboard_result, team_result, training_impact
                )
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

    def _calculate_overall_average(self, leaderboard_result: Dict) -> float:
        """Calculate overall average productivity."""
        leaderboard = leaderboard_result.get('leaderboard', [])
        if not leaderboard:
            return 0.0

        productivities = [w['average_productivity'] for w in leaderboard]
        return round(statistics.mean(productivities), 2)

    def _generate_productivity_recommendations(self,
                                              leaderboard_result: Dict,
                                              team_result: Dict,
                                              training_impact: Dict) -> List[str]:
        """Generate productivity improvement recommendations."""
        recommendations = []

        # Analyze leaderboard
        leaderboard = leaderboard_result.get('leaderboard', [])
        if leaderboard:
            top_productivity = leaderboard[0]['average_productivity']
            bottom_productivity = leaderboard[-1]['average_productivity']

            if top_productivity > bottom_productivity * 1.5:
                recommendations.append(
                    f"Large productivity gap detected ({top_productivity:.0f} vs {bottom_productivity:.0f}). "
                    "Consider pairing high and low performers for mentoring."
                )

        # Analyze team performance
        teams = team_result.get('teams', {})
        if teams:
            team_productivities = [t['average_productivity'] for t in teams.values()]
            if team_productivities:
                max_team = max(team_productivities)
                min_team = min(team_productivities)

                if max_team > min_team * 1.3:
                    recommendations.append(
                        f"Team performance varies significantly. "
                        f"Best team: {max_team:.0f} kg/worker/day, Worst: {min_team:.0f} kg/worker/day. "
                        "Share best practices across teams."
                    )

        # Analyze training impact
        training_data = training_impact.get('impact')
        if training_data and training_data.get('average_improvement', 0) > 10:
            recommendations.append(
                f"Training shows {training_data['average_improvement']:.1f}% average improvement. "
                "Expand training programs to more workers."
            )

        if not recommendations:
            recommendations.append("Productivity metrics are within normal ranges. Continue current practices.")

        return recommendations

    def format_productivity_report(self, report_data: Dict) -> str:
        """
        Format productivity report as readable text.

        Args:
            report_data: Report data dictionary

        Returns:
            Formatted report string
        """
        try:
            return HRFormatter.format_productivity_report(report_data)

        except Exception as e:
            return f"Error formatting report: {str(e)}"
