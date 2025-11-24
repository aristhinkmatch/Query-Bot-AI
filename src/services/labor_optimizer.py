"""
Labor Optimizer - Task 7
Palm Plantation Intelligence System

This module provides labor allocation optimization capabilities for maximizing
productivity while minimizing costs.
"""

from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
import statistics
from sqlalchemy.orm import Session

from models.hr_metrics import WorkerProductivity, LaborCostAnalysis
from tools.hr_tools import LaborOptimizer, ProductivityCalculator, HRFormatter


class LaborOptimizerService:
    """
    Service class for labor optimization.

    Provides capabilities for:
    - Worker allocation optimization
    - Team composition recommendations
    - Cost optimization analysis
    - Labor efficiency improvement
    """

    def __init__(self, db: Session):
        """Initialize with database session."""
        self.db = db

    def optimize_worker_allocation(self,
                                  estate_id: Optional[int] = None,
                                  target_date: Optional[datetime] = None) -> Dict:
        """
        Optimize worker allocation across blocks and teams.

        Args:
            estate_id: Optional estate ID filter
            target_date: Target date for optimization (defaults to tomorrow)

        Returns:
            Dictionary with optimized allocation
        """
        try:
            if target_date is None:
                target_date = datetime.now() + timedelta(days=1)

            # Get current worker data
            worker_data = self._get_worker_data(estate_id, days_back=30)

            if not worker_data:
                return {
                    'status': 'error',
                    'message': 'No worker data available for optimization',
                    'optimization': None
                }

            # Get block requirements (simulated - would come from production planning)
            block_requirements = self._get_block_requirements(estate_id, target_date)

            # Build worker skills profile
            worker_skills = {}
            for worker in worker_data:
                worker_skills[worker['worker_id']] = worker['average_productivity'] / 2000  # Normalize skill

            # Perform optimization
            optimization_result = LaborOptimizer.optimize_worker_allocation(
                worker_skills, block_requirements, len(worker_data)
            )

            # Calculate expected outcomes
            expected_outcomes = self._calculate_expected_outcomes(
                worker_data, optimization_result, block_requirements
            )

            # Calculate cost optimization
            current_cost = self._estimate_current_cost(worker_data)
            cost_optimization = LaborOptimizer.calculate_labor_cost_optimization(
                current_cost, optimization_result
            )

            # Generate recommendations
            recommendations = self._generate_allocation_recommendations(
                optimization_result, expected_outcomes
            )

            return {
                'status': 'success',
                'optimization': {
                    'target_date': target_date.isoformat(),
                    'estate_id': estate_id,
                    'allocations': optimization_result['allocations'],
                    'optimization_metrics': {
                        'efficiency': optimization_result['efficiency'],
                        'allocated_workers': optimization_result['allocated_workers'],
                        'unallocated_workers': optimization_result['unallocated_workers']
                    },
                    'expected_outcomes': expected_outcomes,
                    'cost_optimization': cost_optimization,
                    'recommendations': recommendations
                }
            }

        except Exception as e:
            return {
                'status': 'error',
                'message': str(e),
                'optimization': None
            }

    def _get_worker_data(self, estate_id: Optional[int], days_back: int) -> List[Dict]:
        """Get worker performance data."""
        try:
            end_date = datetime.now()
            start_date = end_date - timedelta(days=days_back)

            query = self.db.query(WorkerProductivity).filter(
                WorkerProductivity.production_date >= start_date,
                WorkerProductivity.production_date <= end_date
            )

            if estate_id:
                query = query.filter(WorkerProductivity.estate_id == estate_id)

            results = query.all()

            # Aggregate by worker
            worker_aggregates = {}
            for worker in results:
                worker_id = worker.worker_id
                if worker_id not in worker_aggregates:
                    worker_aggregates[worker_id] = {
                        'worker_id': worker_id,
                        'worker_name': worker.worker_name,
                        'productivities': [],
                        'quality_scores': [],
                        'safety_scores': [],
                        'efficiency_scores': [],
                        'blocks': []
                    }

                worker_aggregates[worker_id]['productivities'].append(worker.productivity_per_worker or 0)
                worker_aggregates[worker_id]['quality_scores'].append(worker.quality_score or 0)
                worker_aggregates[worker_id]['safety_scores'].append(worker.safety_score or 0)
                worker_aggregates[worker_id]['efficiency_scores'].append(worker.efficiency_score or 0)
                worker_aggregates[worker_id]['blocks'].append(worker.block_id)

            # Calculate averages
            worker_data = []
            for worker_id, data in worker_aggregates.items():
                avg_productivity = statistics.mean(data['productivities']) if data['productivities'] else 0
                avg_quality = statistics.mean(data['quality_scores']) if data['quality_scores'] else 0
                avg_safety = statistics.mean(data['safety_scores']) if data['safety_scores'] else 0
                avg_efficiency = statistics.mean(data['efficiency_scores']) if data['efficiency_scores'] else 0

                worker_data.append({
                    'worker_id': worker_id,
                    'worker_name': data['worker_name'],
                    'average_productivity': round(avg_productivity, 2),
                    'average_quality': round(avg_quality, 2),
                    'average_safety': round(avg_safety, 2),
                    'average_efficiency': round(avg_efficiency, 2),
                    'preferred_blocks': list(set(data['blocks']))
                })

            return worker_data

        except Exception as e:
            print(f"Error getting worker data: {e}")
            return []

    def _get_block_requirements(self, estate_id: Optional[int], target_date: datetime) -> Dict:
        """
        Get block requirements for optimization (simulated).

        In production, this would come from production planning system.
        """
        # Simulated block requirements
        block_requirements = {
            'Block-A-01': {'difficulty': 1.0, 'target_production': 25000, 'priority': 'high'},
            'Block-A-02': {'difficulty': 1.2, 'target_production': 23000, 'priority': 'high'},
            'Block-B-01': {'difficulty': 0.9, 'target_production': 28000, 'priority': 'medium'},
            'Block-B-02': {'difficulty': 1.1, 'target_production': 24000, 'priority': 'high'},
            'Block-C-01': {'difficulty': 0.8, 'target_production': 30000, 'priority': 'medium'},
            'Block-C-02': {'difficulty': 1.3, 'target_production': 20000, 'priority': 'high'},
            'Block-D-01': {'difficulty': 1.0, 'target_production': 26000, 'priority': 'low'}
        }

        return block_requirements

    def _calculate_expected_outcomes(self,
                                    worker_data: List[Dict],
                                    optimization_result: Dict,
                                    block_requirements: Dict) -> Dict:
        """Calculate expected outcomes from optimization."""
        try:
            allocations = optimization_result['allocations']
            total_expected_production = 0
            total_efficiency = 0

            for worker_id, allocation in allocations.items():
                block = allocation['block']
                skill_match = allocation['skill_match']

                # Find worker data
                worker_info = next((w for w in worker_data if w['worker_id'] == worker_id), None)
                if not worker_info:
                    continue

                # Calculate expected production
                base_productivity = worker_info['average_productivity']
                block_difficulty = block_requirements.get(block, {}).get('difficulty', 1.0)
                expected_productivity = base_productivity * skill_match / block_difficulty

                total_expected_production += expected_productivity
                total_efficiency += skill_match

            avg_efficiency = (total_efficiency / len(allocations) * 100) if allocations else 0

            return {
                'expected_total_production': round(total_expected_production, 2),
                'average_efficiency': round(avg_efficiency, 2),
                'workers_allocated': len(allocations),
                'blocks_covered': len(set(allocations[wid]['block'] for wid in allocations))
            }

        except Exception as e:
            print(f"Error calculating expected outcomes: {e}")
            return {}

    def _estimate_current_cost(self, worker_data: List[Dict]) -> float:
        """Estimate current labor cost."""
        # Simulate current cost
        # Average wage: $25/day, average 25 workers
        avg_wage = 25.0
        return len(worker_data) * avg_wage

    def _generate_allocation_recommendations(self,
                                           optimization_result: Dict,
                                           expected_outcomes: Dict) -> List[str]:
        """Generate recommendations for allocation optimization."""
        recommendations = []

        efficiency = optimization_result.get('efficiency', 0)
        allocated = optimization_result.get('allocated_workers', 0)
        unallocated = optimization_result.get('unallocated_workers', 0)

        if efficiency < 70:
            recommendations.append("Consider redistributing workers to improve skill-block matching")
        elif efficiency > 90:
            recommendations.append("Allocation efficiency is excellent - maintain current distribution")

        if unallocated > 0:
            recommendations.append(f"Consider hiring {unallocated} additional workers or redistributing workload")

        expected_production = expected_outcomes.get('expected_total_production', 0)
        if expected_production > 150000:
            recommendations.append("Expected production is high - ensure adequate equipment and resources")

        if not recommendations:
            recommendations.append("Worker allocation is optimized for current conditions")

        return recommendations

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
            # Get worker data to calculate average productivity
            worker_data = self._get_worker_data(estate_id, days_back=30)
            avg_productivity = statistics.mean([w['average_productivity'] for w in worker_data]) if worker_data else 2000

            # Get block difficulty (simulated)
            block_difficulty = 1.0  # Would come from block requirements

            # Calculate optimal team size
            optimal_size = LaborOptimizer.calculate_optimal_team_size(
                production_target, avg_productivity, block_difficulty
            )

            # Calculate efficiency ranges
            min_efficient_size = max(1, optimal_size - 2)
            max_efficient_size = optimal_size + 2

            # Calculate expected outcomes
            expected_production_min = min_efficient_size * avg_productivity / block_difficulty
            expected_production_max = max_efficient_size * avg_productivity / block_difficulty
            expected_production_optimal = optimal_size * avg_productivity / block_difficulty

            # Estimate costs
            avg_wage = 25.0  # Daily wage
            min_cost = min_efficient_size * avg_wage
            max_cost = max_efficient_size * avg_wage
            optimal_cost = optimal_size * avg_wage

            # Cost per kg calculation
            cost_per_kg_min = min_cost / expected_production_min if expected_production_min > 0 else 0
            cost_per_kg_max = max_cost / expected_production_max if expected_production_max > 0 else 0
            cost_per_kg_optimal = optimal_cost / expected_production_optimal if expected_production_optimal > 0 else 0

            return {
                'status': 'success',
                'calculation': {
                    'block_id': block_id,
                    'production_target': production_target,
                    'optimal_team_size': optimal_size,
                    'efficiency_range': {
                        'min_size': min_efficient_size,
                        'max_size': max_efficient_size
                    },
                    'expected_production': {
                        'min_size': round(expected_production_min, 2),
                        'optimal_size': round(expected_production_optimal, 2),
                        'max_size': round(expected_production_max, 2)
                    },
                    'cost_analysis': {
                        'min_size': round(min_cost, 2),
                        'optimal_size': round(optimal_cost, 2),
                        'max_size': round(max_cost, 2),
                        'cost_per_kg': {
                            'min_size': round(cost_per_kg_min, 4),
                            'optimal_size': round(cost_per_kg_optimal, 4),
                            'max_size': round(cost_per_kg_max, 4)
                        }
                    },
                    'recommendations': self._generate_team_size_recommendations(
                        optimal_size, production_target, avg_productivity
                    )
                }
            }

        except Exception as e:
            return {
                'status': 'error',
                'message': str(e),
                'calculation': None
            }

    def _generate_team_size_recommendations(self,
                                           optimal_size: int,
                                           production_target: float,
                                           avg_productivity: float) -> List[str]:
        """Generate recommendations for team size."""
        recommendations = []

        if optimal_size < 3:
            recommendations.append("Small team size - ensure adequate supervision and support")
        elif optimal_size > 10:
            recommendations.append("Large team size - consider dividing into smaller specialized teams")

        # Check if target is achievable
        max_production = optimal_size * avg_productivity
        if max_production < production_target * 0.9:
            recommendations.append(
                f"Target may be challenging ({production_target:.0f} kg vs max {max_production:.0f} kg). "
                "Consider extending timeline or increasing team size."
            )

        if not recommendations:
            recommendations.append(f"Optimal team size of {optimal_size} workers is recommended")

        return recommendations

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
            # Get worker data
            worker_data = self._get_worker_data(estate_id, days_back)
            total_production = sum(w['average_productivity'] for w in worker_data) * (days_back / len(worker_data))

            # Calculate cost metrics (simulated)
            avg_wage = 25.0
            total_workers = len(worker_data)
            total_cost = total_workers * avg_wage * days_back

            cost_per_kg = total_cost / total_production if total_production > 0 else 0

            # Calculate efficiency score
            # Higher score = better efficiency (lower cost per kg)
            efficiency_score = max(0, 100 - (cost_per_kg * 20))

            # Benchmark against targets
            target_cost_per_kg = 0.01  # Target: $0.01 per kg
            vs_target = ((target_cost_per_kg - cost_per_kg) / target_cost_per_kg * 100) if target_cost_per_kg > 0 else 0

            # Cost breakdown
            cost_breakdown = {
                'regular_wages': total_cost * 0.85,
                'overtime': total_cost * 0.10,
                'benefits': total_cost * 0.05
            }

            # Optimization opportunities
            if efficiency_score < 70:
                optimization_potential = (70 - efficiency_score) * total_cost / 100
            else:
                optimization_potential = 0

            # Generate recommendations
            recommendations = self._generate_cost_optimization_recommendations(
                efficiency_score, cost_per_kg, vs_target
            )

            return {
                'status': 'success',
                'analysis': {
                    'period': {
                        'days': days_back,
                        'total_workers': total_workers,
                        'average_workers_per_day': total_workers
                    },
                    'cost_metrics': {
                        'total_cost': round(total_cost, 2),
                        'cost_per_kg': round(cost_per_kg, 4),
                        'cost_per_worker_day': avg_wage
                    },
                    'efficiency_metrics': {
                        'efficiency_score': round(efficiency_score, 2),
                        'vs_target': round(vs_target, 2),
                        'total_production': round(total_production, 2)
                    },
                    'cost_breakdown': {k: round(v, 2) for k, v in cost_breakdown.items()},
                    'optimization': {
                        'potential_savings': round(optimization_potential, 2),
                        'optimization_percentage': round((optimization_potential / total_cost * 100), 2) if total_cost > 0 else 0
                    },
                    'recommendations': recommendations
                }
            }

        except Exception as e:
            return {
                'status': 'error',
                'message': str(e),
                'analysis': None
            }

    def _generate_cost_optimization_recommendations(self,
                                                   efficiency_score: float,
                                                   cost_per_kg: float,
                                                   vs_target: float) -> List[str]:
        """Generate cost optimization recommendations."""
        recommendations = []

        if efficiency_score < 60:
            recommendations.append("Low efficiency detected - review worker allocation and training programs")
        elif efficiency_score > 80:
            recommendations.append("Good efficiency - maintain current practices and identify best practices")

        if cost_per_kg > 0.015:
            recommendations.append("High cost per kg - focus on productivity improvements")
        elif cost_per_kg < 0.008:
            recommendations.append("Excellent cost efficiency - share best practices with other estates")

        if vs_target < -10:
            recommendations.append("Significantly above target cost - implement immediate cost reduction measures")

        if not recommendations:
            recommendations.append("Cost efficiency is within acceptable ranges")

        return recommendations

    def get_labor_optimization_report(self,
                                     estate_id: Optional[int] = None,
                                     target_date: Optional[datetime] = None) -> Dict:
        """
        Generate comprehensive labor optimization report.

        Args:
            estate_id: Optional estate ID filter
            target_date: Target date for optimization

        Returns:
            Dictionary with comprehensive report
        """
        try:
            # Get all optimization analyses
            allocation_optimization = self.optimize_worker_allocation(estate_id, target_date)
            cost_analysis = self.analyze_labor_cost_efficiency(estate_id)

            # Compile comprehensive report
            report = {
                'executive_summary': {
                    'report_date': datetime.now().isoformat(),
                    'estate_id': estate_id,
                    'target_date': (target_date or datetime.now() + timedelta(days=1)).isoformat()
                },
                'worker_allocation': allocation_optimization.get('optimization'),
                'cost_efficiency': cost_analysis.get('analysis'),
                'key_recommendations': self._compile_optimization_recommendations(
                    allocation_optimization, cost_analysis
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

    def _compile_optimization_recommendations(self,
                                             allocation_optimization: Dict,
                                             cost_analysis: Dict) -> List[str]:
        """Compile all optimization recommendations."""
        recommendations = []

        # Allocation recommendations
        if allocation_optimization.get('optimization'):
            alloc_recs = allocation_optimization['optimization'].get('recommendations', [])
            recommendations.extend(alloc_recs)

        # Cost recommendations
        if cost_analysis.get('analysis'):
            cost_recs = cost_analysis['analysis'].get('recommendations', [])
            recommendations.extend(cost_recs)

        # Remove duplicates and limit to top 5
        unique_recs = list(dict.fromkeys(recommendations))
        return unique_recs[:5]

    def format_optimization_report(self, report_data: Dict) -> str:
        """
        Format labor optimization report as readable text.

        Args:
            report_data: Report data dictionary

        Returns:
            Formatted report string
        """
        try:
            return HRFormatter.format_labor_optimization(report_data)

        except Exception as e:
            return f"Error formatting report: {str(e)}"
