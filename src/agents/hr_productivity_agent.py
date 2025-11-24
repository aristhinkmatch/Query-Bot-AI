"""
HR Productivity Agent - Task 7
Palm Plantation Intelligence System

This module provides a conversational interface for HR productivity analysis,
performance tracking, and labor optimization.
"""

from datetime import datetime, timedelta
from typing import Dict, List, Optional
from sqlalchemy.orm import Session

from services.productivity_analyzer import ProductivityAnalyzer
from services.labor_optimizer import LaborOptimizerService
from models.hr_metrics import WorkerProductivity, TeamPerformance, TrainingRecord
from tools.hr_tools import HRFormatter


class HRProductivityAgent:
    """
    Conversational agent for HR productivity management.

    Provides natural language interface for:
    - Worker performance tracking and analysis
    - Team productivity benchmarking
    - Labor allocation optimization
    - Training impact assessment
    - Cost efficiency analysis
    """

    def __init__(self, db: Session):
        """Initialize with database session."""
        self.db = db
        self.productivity_analyzer = ProductivityAnalyzer(db)
        self.labor_optimizer = LaborOptimizerService(db)

    def get_productivity_summary(self,
                                worker_id: Optional[str] = None,
                                estate_id: Optional[int] = None,
                                days_back: int = 30) -> Dict:
        """
        Get comprehensive productivity summary.

        Args:
            worker_id: Optional worker ID filter
            estate_id: Optional estate ID filter
            days_back: Number of days to analyze

        Returns:
            Dictionary with productivity summary
        """
        try:
            # Get individual worker productivity
            if worker_id:
                productivity_result = self.productivity_analyzer.get_worker_productivity(
                    worker_id, estate_id, days_back
                )
            else:
                # Get all workers
                productivity_result = self.productivity_analyzer.get_worker_productivity(
                    None, estate_id, days_back
                )

            if productivity_result['status'] != 'success':
                return productivity_result

            # Get team performance
            team_result = self.productivity_analyzer.get_team_performance(
                None, estate_id, days_back
            )

            # Get leaderboard
            leaderboard_result = self.productivity_analyzer.get_productivity_leaderboard(
                estate_id, days_back
            )

            # Get benchmarks for top performer
            benchmark_result = None
            if leaderboard_result['status'] == 'success' and leaderboard_result['leaderboard']:
                top_worker = leaderboard_result['leaderboard'][0]
                benchmark_result = self.productivity_analyzer.benchmark_worker_performance(
                    top_worker['worker_id'], estate_id
                )

            # Compile comprehensive summary
            summary = {
                'productivity_analysis': productivity_result['analysis'],
                'team_performance': team_result.get('teams'),
                'leaderboard': leaderboard_result.get('leaderboard'),
                'benchmark': benchmark_result.get('benchmark') if benchmark_result else None,
                'metadata': {
                    'worker_id': worker_id,
                    'estate_id': estate_id,
                    'period': days_back,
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

    def get_team_performance_summary(self,
                                    team_id: Optional[str] = None,
                                    estate_id: Optional[int] = None,
                                    days_back: int = 30) -> Dict:
        """
        Get team performance summary.

        Args:
            team_id: Optional team ID filter
            estate_id: Optional estate ID filter
            days_back: Number of days to analyze

        Returns:
            Dictionary with team performance summary
        """
        try:
            result = self.productivity_analyzer.get_team_performance(
                team_id, estate_id, days_back
            )

            return result

        except Exception as e:
            return {
                'status': 'error',
                'message': str(e),
                'teams': {}
            }

    def get_performance_leaderboard(self,
                                   estate_id: Optional[int] = None,
                                   days_back: int = 30,
                                   limit: int = 20) -> Dict:
        """
        Get performance leaderboard.

        Args:
            estate_id: Optional estate ID filter
            days_back: Number of days to analyze
            limit: Number of top workers to return

        Returns:
            Dictionary with leaderboard data
        """
        try:
            result = self.productivity_analyzer.get_productivity_leaderboard(
                estate_id, days_back, limit
            )

            return result

        except Exception as e:
            return {
                'status': 'error',
                'message': str(e),
                'leaderboard': []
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
            result = self.productivity_analyzer.benchmark_worker_performance(
                worker_id, estate_id
            )

            return result

        except Exception as e:
            return {
                'status': 'error',
                'message': str(e),
                'benchmark': None
            }

    def get_training_impact_analysis(self,
                                    worker_id: Optional[str] = None,
                                    training_type: Optional[str] = None) -> Dict:
        """
        Analyze training impact on productivity.

        Args:
            worker_id: Optional worker ID filter
            training_type: Optional training type filter

        Returns:
            Dictionary with training impact analysis
        """
        try:
            result = self.productivity_analyzer.analyze_training_impact(
                worker_id, training_type
            )

            return result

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
            result = self.productivity_analyzer.identify_performance_patterns(
                worker_id, estate_id
            )

            return result

        except Exception as e:
            return {
                'status': 'error',
                'message': str(e),
                'patterns': None
            }

    def optimize_labor_allocation(self,
                                 estate_id: Optional[int] = None,
                                 target_date: Optional[datetime] = None) -> Dict:
        """
        Optimize labor allocation across blocks and teams.

        Args:
            estate_id: Optional estate ID filter
            target_date: Target date for optimization

        Returns:
            Dictionary with optimized allocation
        """
        try:
            result = self.labor_optimizer.optimize_worker_allocation(
                estate_id, target_date
            )

            return result

        except Exception as e:
            return {
                'status': 'error',
                'message': str(e),
                'optimization': None
            }

    def calculate_optimal_team_size(self,
                                   block_id: str,
                                   production_target: float,
                                   estate_id: Optional[int] = None) -> Dict:
        """
        Calculate optimal team size for a specific block.

        Args:
            block_id: Block ID
            production_target: Target production for block
            estate_id: Optional estate ID filter

        Returns:
            Dictionary with optimal team size calculation
        """
        try:
            result = self.labor_optimizer.calculate_optimal_team_size(
                block_id, production_target, estate_id
            )

            return result

        except Exception as e:
            return {
                'status': 'error',
                'message': str(e),
                'calculation': None
            }

    def analyze_labor_cost_efficiency(self,
                                     estate_id: Optional[int] = None,
                                     days_back: int = 30) -> Dict:
        """
        Analyze labor cost efficiency.

        Args:
            estate_id: Optional estate ID filter
            days_back: Number of days to analyze

        Returns:
            Dictionary with cost efficiency analysis
        """
        try:
            result = self.labor_optimizer.analyze_labor_cost_efficiency(
                estate_id, days_back
            )

            return result

        except Exception as e:
            return {
                'status': 'error',
                'message': str(e),
                'analysis': None
            }

    def get_cost_analysis_per_kg(self,
                                 estate_id: Optional[int] = None,
                                 days_back: int = 30) -> Dict:
        """
        Calculate labor cost per kg TBS produced.

        Args:
            estate_id: Optional estate ID filter
            days_back: Number of days to analyze

        Returns:
            Dictionary with cost per kg analysis
        """
        try:
            # Get cost efficiency analysis
            cost_result = self.labor_optimizer.analyze_labor_cost_efficiency(
                estate_id, days_back
            )

            if cost_result['status'] != 'success':
                return cost_result

            cost_data = cost_result['analysis']
            cost_per_kg = cost_data['cost_metrics']['cost_per_kg']

            # Get industry benchmark
            industry_benchmark = 0.010  # $0.010 per kg
            vs_benchmark = ((industry_benchmark - cost_per_kg) / industry_benchmark * 100) if industry_benchmark > 0 else 0

            # Calculate cost trends
            cost_trend = "stable"  # Would analyze historical data in production

            return {
                'status': 'success',
                'cost_analysis': {
                    'cost_per_kg': round(cost_per_kg, 4),
                    'currency': 'USD',
                    'industry_benchmark': industry_benchmark,
                    'vs_benchmark_pct': round(vs_benchmark, 2),
                    'trend': cost_trend,
                    'cost_breakdown': cost_data['cost_breakdown'],
                    'efficiency_score': cost_data['efficiency_metrics']['efficiency_score'],
                    'recommendations': cost_data['recommendations']
                }
            }

        except Exception as e:
            return {
                'status': 'error',
                'message': str(e),
                'cost_analysis': None
            }

    def get_comprehensive_insights(self,
                                  estate_id: Optional[int] = None,
                                  days_back: int = 30) -> Dict:
        """
        Get comprehensive HR productivity insights.

        Args:
            estate_id: Optional estate ID filter
            days_back: Number of days to analyze

        Returns:
            Dictionary with comprehensive insights
        """
        try:
            result = self.productivity_analyzer.get_productivity_insights(
                estate_id, days_back
            )

            return result

        except Exception as e:
            return {
                'status': 'error',
                'message': str(e),
                'insights': None
            }

    def handle_natural_language_query(self, query: str) -> Dict:
        """
        Handle natural language query about HR productivity.

        Args:
            query: Natural language query string

        Returns:
            Dictionary with response
        """
        try:
            query_lower = query.lower()

            # Parse query intent
            if 'productivity' in query_lower or 'performance' in query_lower:
                # Performance-related query
                return self._handle_productivity_query(query_lower)

            elif 'team' in query_lower or 'leaderboard' in query_lower:
                # Team or leaderboard query
                return self._handle_team_query(query_lower)

            elif 'cost' in query_lower or 'efficiency' in query_lower:
                # Cost or efficiency query
                return self._handle_cost_query(query_lower)

            elif 'training' in query_lower or 'impact' in query_lower:
                # Training-related query
                return self._handle_training_query(query_lower)

            elif 'labor' in query_lower or 'allocation' in query_lower or 'optimize' in query_lower:
                # Labor optimization query
                return self._handle_optimization_query(query_lower)

            elif 'worker' in query_lower and ('benchmark' in query_lower or 'compare' in query_lower):
                # Benchmark query
                return self._handle_benchmark_query(query_lower)

            else:
                return {
                    'status': 'error',
                    'message': 'Unable to parse query. Try asking about productivity, team performance, costs, training, or labor optimization.',
                    'response': None
                }

        except Exception as e:
            return {
                'status': 'error',
                'message': str(e),
                'response': None
            }

    def _handle_productivity_query(self, query: str) -> Dict:
        """Handle productivity-related queries."""
        import re

        # Extract worker ID
        worker_match = re.search(r'worker\s+(\w+)', query)
        worker_id = worker_match.group(1) if worker_match else None

        # Extract days
        days_match = re.search(r'(\d+)\s*day', query)
        days_back = int(days_match.group(1)) if days_match else 30

        return self.get_productivity_summary(worker_id, None, days_back)

    def _handle_team_query(self, query: str) -> Dict:
        """Handle team-related queries."""
        import re

        # Extract days
        days_match = re.search(r'(\d+)\s*day', query)
        days_back = int(days_match.group(1)) if days_match else 30

        # Check if it's a leaderboard request
        if 'leaderboard' in query or 'top' in query:
            limit_match = re.search(r'top\s+(\d+)', query)
            limit = int(limit_match.group(1)) if limit_match else 20
            return self.get_performance_leaderboard(None, days_back, limit)
        else:
            return self.get_team_performance_summary(None, None, days_back)

    def _handle_cost_query(self, query: str) -> Dict:
        """Handle cost-related queries."""
        import re

        # Extract days
        days_match = re.search(r'(\d+)\s*day', query)
        days_back = int(days_match.group(1)) if days_match else 30

        # Check if it's cost per kg request
        if 'per kg' in query or 'cost per kg' in query:
            return self.get_cost_analysis_per_kg(None, days_back)
        else:
            return self.analyze_labor_cost_efficiency(None, days_back)

    def _handle_training_query(self, query: str) -> Dict:
        """Handle training-related queries."""
        import re

        # Extract worker ID
        worker_match = re.search(r'worker\s+(\w+)', query)
        worker_id = worker_match.group(1) if worker_match else None

        # Extract training type
        training_types = ['harvesting', 'safety', 'equipment', 'quality', 'general']
        training_type = next((t for t in training_types if t in query), None)

        return self.get_training_impact_analysis(worker_id, training_type)

    def _handle_optimization_query(self, query: str) -> Dict:
        """Handle labor optimization queries."""
        # Extract target date if mentioned
        import re
        date_match = re.search(r'(\d{4}-\d{2}-\d{2})', query)
        target_date = None
        if date_match:
            try:
                target_date = datetime.strptime(date_match.group(1), '%Y-%m-%d')
            except:
                pass

        return self.optimize_labor_allocation(None, target_date)

    def _handle_benchmark_query(self, query: str) -> Dict:
        """Handle benchmark-related queries."""
        import re

        # Extract worker ID
        worker_match = re.search(r'worker\s+(\w+)', query)
        worker_id = worker_match.group(1) if worker_match else None

        if worker_id:
            return self.benchmark_worker_performance(worker_id, None)
        else:
            return {
                'status': 'error',
                'message': 'Please specify a worker ID for benchmarking',
                'benchmark': None
            }

    def generate_comprehensive_report(self,
                                     estate_id: Optional[int] = None,
                                     days_back: int = 30) -> Dict:
        """
        Generate comprehensive HR productivity report.

        Args:
            estate_id: Optional estate ID filter
            days_back: Number of days to analyze

        Returns:
            Dictionary with comprehensive report
        """
        try:
            # Get all analyses
            productivity_insights = self.get_comprehensive_insights(estate_id, days_back)
            cost_analysis = self.analyze_labor_cost_efficiency(estate_id, days_back)
            labor_optimization = self.optimize_labor_allocation(estate_id)

            # Get top performers for special recognition
            leaderboard = self.get_performance_leaderboard(estate_id, days_back, 10)

            # Compile comprehensive report
            report = {
                'executive_summary': {
                    'report_date': datetime.now().isoformat(),
                    'estate_id': estate_id,
                    'analysis_period_days': days_back,
                    'key_highlights': self._extract_key_highlights(
                        productivity_insights, cost_analysis, leaderboard
                    )
                },
                'productivity_insights': productivity_insights.get('insights'),
                'cost_efficiency': cost_analysis.get('analysis'),
                'labor_optimization': labor_optimization.get('optimization'),
                'top_performers': leaderboard.get('leaderboard', []),
                'recommendations': self._compile_comprehensive_recommendations(
                    productivity_insights, cost_analysis, labor_optimization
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

    def _extract_key_highlights(self,
                               productivity_insights: Dict,
                               cost_analysis: Dict,
                               leaderboard: Dict) -> List[str]:
        """Extract key highlights from all analyses."""
        highlights = []

        # Productivity highlights
        if productivity_insights.get('insights'):
            summary = productivity_insights['insights'].get('summary', {})
            if summary:
                avg_productivity = summary.get('average_productivity', 0)
                highlights.append(f"Average productivity: {avg_productivity:.0f} kg/worker/day")

        # Cost highlights
        if cost_analysis.get('analysis'):
            cost_data = cost_analysis['analysis'].get('cost_metrics', {})
            if cost_data:
                cost_per_kg = cost_data.get('cost_per_kg', 0)
                highlights.append(f"Labor cost: ${cost_per_kg:.4f} per kg TBS")

        # Top performer
        if leaderboard.get('leaderboard'):
            top_worker = leaderboard['leaderboard'][0]
            highlights.append(
                f"Top performer: {top_worker['worker_name']} "
                f"({top_worker['average_productivity']:.0f} kg/day)"
            )

        return highlights

    def _compile_comprehensive_recommendations(self,
                                             productivity_insights: Dict,
                                             cost_analysis: Dict,
                                             labor_optimization: Dict) -> List[str]:
        """Compile comprehensive recommendations from all sources."""
        recommendations = []

        # Productivity recommendations
        if productivity_insights.get('insights'):
            prod_recs = productivity_insights['insights'].get('recommendations', [])
            recommendations.extend(prod_recs)

        # Cost recommendations
        if cost_analysis.get('analysis'):
            cost_recs = cost_analysis['analysis'].get('recommendations', [])
            recommendations.extend(cost_recs)

        # Labor optimization recommendations
        if labor_optimization.get('optimization'):
            opt_recs = labor_optimization['optimization'].get('recommendations', [])
            recommendations.extend(opt_recs)

        # Remove duplicates and limit to top 10
        unique_recs = list(dict.fromkeys(recommendations))
        return unique_recs[:10]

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

    def format_benchmark_report(self, benchmark_data: Dict) -> str:
        """
        Format benchmarking report as readable text.

        Args:
            benchmark_data: Benchmarking data

        Returns:
            Formatted report string
        """
        try:
            return HRFormatter.format_performance_benchmarking(benchmark_data)

        except Exception as e:
            return f"Error formatting report: {str(e)}"

    def format_optimization_report(self, optimization_data: Dict) -> str:
        """
        Format optimization report as readable text.

        Args:
            optimization_data: Optimization data

        Returns:
            Formatted report string
        """
        try:
            return HRFormatter.format_labor_optimization(optimization_data)

        except Exception as e:
            return f"Error formatting report: {str(e)}"
