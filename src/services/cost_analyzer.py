"""
Cost Analyzer Service - Task 4
Palm Plantation Intelligence System

This service provides comprehensive cost analysis for TBS procurement,
comparing costs across different sources and optimizing sourcing strategies
for maximum value.
"""

from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
from sqlalchemy.orm import Session
from sqlalchemy import func, and_, desc, asc
import pandas as pd
import numpy as np
import logging

from database import SessionLocal
from models.supplier_performance import SupplierPerformance
from query_model import PlantationProduction

logger = logging.getLogger(__name__)

class CostAnalyzer:
    """
    Service for analyzing TBS procurement costs and optimizing sourcing strategy.

    Provides cost analysis across sources, price trend tracking, cost-benefit
    analysis, and sourcing optimization recommendations.
    """

    def __init__(self, db: Optional[Session] = None):
        self.db = db or SessionLocal()

        # Cost thresholds
        self.cost_thresholds = {
            'low_cost': 0.10,      # <10% premium
            'moderate_cost': 0.20, # 10-20% premium
            'high_cost': 0.30,     # >20% premium
            'base_price': 0.12     # Base price per kg (example)
        }

    def get_cost_analysis(self, start_date: datetime, end_date: datetime,
                         estate_id: Optional[int] = None) -> Dict:
        """
        Get comprehensive cost analysis for TBS procurement.

        Args:
            start_date: Start date for analysis
            end_date: End date for analysis
            estate_id: Optional specific estate to analyze

        Returns:
            Dictionary with cost analysis metrics
        """
        try:
            # Get production data
            query = self.db.query(PlantationProduction).filter(
                and_(
                    PlantationProduction.production_date >= start_date,
                    PlantationProduction.production_date <= end_date
                )
            )

            if estate_id:
                query = query.filter(PlantationProduction.estate_id == estate_id)

            records = query.all()

            if not records:
                return {
                    'status': 'no_data',
                    'message': 'No production data found for specified period'
                }

            # Calculate source volumes and costs
            total_tbs_receive = sum(r.tbs_receive for r in records)
            total_home_ground = sum(r.tbs_home_ground for r in records)
            total_third_party = sum(r.tbs_third_party for r in records)
            total_plasma = sum(r.tbs_plasma for r in records)

            # Calculate source percentages
            home_ground_pct = (total_home_ground / total_tbs_receive * 100) if total_tbs_receive > 0 else 0
            third_party_pct = (total_third_party / total_tbs_receive * 100) if total_tbs_receive > 0 else 0
            plasma_pct = (total_plasma / total_tbs_receive * 100) if total_tbs_receive > 0 else 0

            # Estimate costs (in real implementation, these would come from supplier data)
            # For now, using example costs
            home_ground_cost = total_home_ground * self.cost_thresholds['base_price']
            third_party_cost = total_third_party * self.cost_thresholds['base_price'] * 1.25  # 25% premium
            plasma_cost = total_plasma * self.cost_thresholds['base_price'] * 1.10  # 10% premium

            total_cost = home_ground_cost + third_party_cost + plasma_cost

            # Calculate cost per kg by source
            home_ground_cost_per_kg = self.cost_thresholds['base_price']
            third_party_cost_per_kg = self.cost_thresholds['base_price'] * 1.25
            plasma_cost_per_kg = self.cost_thresholds['base_price'] * 1.10

            # Weighted average cost
            weighted_avg_cost = (
                (home_ground_cost + third_party_cost + plasma_cost) / total_tbs_receive
            ) if total_tbs_receive > 0 else 0

            # Cost efficiency (cost per kg of CPO produced)
            total_cpo = sum(r.cpo_produce for r in records)
            cost_per_kg_cpo = (total_cost / total_cpo) if total_cpo > 0 else 0

            return {
                'period': {
                    'start_date': start_date.isoformat(),
                    'end_date': end_date.isoformat()
                },
                'cost_summary': {
                    'total_tbs_processed': round(total_tbs_receive, 2),
                    'total_cost': round(total_cost, 2),
                    'weighted_average_cost_per_kg': round(weighted_avg_cost, 4),
                    'cost_per_kg_cpo': round(cost_per_kg_cpo, 2),
                    'total_cpo_produced': round(total_cpo, 2)
                },
                'source_breakdown': {
                    'home_ground': {
                        'volume': round(total_home_ground, 2),
                        'percentage': round(home_ground_pct, 2),
                        'cost': round(home_ground_cost, 2),
                        'cost_per_kg': round(home_ground_cost_per_kg, 4)
                    },
                    'third_party': {
                        'volume': round(total_third_party, 2),
                        'percentage': round(third_party_pct, 2),
                        'cost': round(third_party_cost, 2),
                        'cost_per_kg': round(third_party_cost_per_kg, 4),
                        'premium': '25%'
                    },
                    'plasma': {
                        'volume': round(total_plasma, 2),
                        'percentage': round(plasma_pct, 2),
                        'cost': round(plasma_cost, 2),
                        'cost_per_kg': round(plasma_cost_per_kg, 4),
                        'premium': '10%'
                    }
                },
                'cost_efficiency': {
                    'cost_per_kg_ffb': round(weighted_avg_cost, 4),
                    'cost_per_kg_cpo': round(cost_per_kg_cpo, 2),
                    'efficiency_rating': 'high' if cost_per_kg_cpo < 50 else 'medium' if cost_per_kg_cpo < 70 else 'low'
                }
            }

        except Exception as e:
            logger.error(f"Error calculating cost analysis: {e}")
            return {'status': 'error', 'message': str(e)}

    def compare_source_costs(self, start_date: datetime, end_date: datetime,
                            estate_id: Optional[int] = None) -> Dict:
        """
        Compare costs between different TBS sources.

        Args:
            start_date: Start date for analysis
            end_date: End date for analysis
            estate_id: Optional specific estate to analyze

        Returns:
            Dictionary with cost comparison
        """
        try:
            # Get data
            query = self.db.query(PlantationProduction).filter(
                and_(
                    PlantationProduction.production_date >= start_date,
                    PlantationProduction.production_date <= end_date
                )
            )

            if estate_id:
                query = query.filter(PlantationProduction.estate_id == estate_id)

            records = query.all()

            if not records:
                return {
                    'status': 'no_data',
                    'message': 'No data found for specified period'
                }

            # Calculate costs for each source
            home_ground_volume = sum(r.tbs_home_ground for r in records)
            third_party_volume = sum(r.tbs_third_party for r in records)
            plasma_volume = sum(r.tbs_plasma for r in records)

            # Cost per kg (estimated with premiums)
            home_ground_cost = home_ground_volume * self.cost_thresholds['base_price']
            third_party_cost = third_party_volume * self.cost_thresholds['base_price'] * 1.25
            plasma_cost = plasma_volume * self.cost_thresholds['base_price'] * 1.10

            # Cost per kg
            home_ground_cost_per_kg = self.cost_thresholds['base_price']
            third_party_cost_per_kg = self.cost_thresholds['base_price'] * 1.25
            plasma_cost_per_kg = self.cost_thresholds['base_price'] * 1.10

            # Calculate cost savings/opportunities
            savings_vs_third_party = 0
            if third_party_volume > 0:
                # If we replaced all third-party with home ground
                savings_vs_third_party = third_party_volume * (third_party_cost_per_kg - home_ground_cost_per_kg)

            savings_vs_plasma = 0
            if plasma_volume > 0:
                # If we replaced all plasma with home ground
                savings_vs_plasma = plasma_volume * (plasma_cost_per_kg - home_ground_cost_per_kg)

            # Quality-adjusted cost (cost per kg of CPO)
            total_cpo = sum(r.cpo_produce for r in records)
            avg_cpo_yield = (total_cpo / sum(r.ffb_process for r in records)) if sum(r.ffb_process for r in records) > 0 else 0

            home_ground_quality_cost = home_ground_cost_per_kg / avg_cpo_yield if avg_cpo_yield > 0 else 0
            third_party_quality_cost = third_party_cost_per_kg / avg_cpo_yield if avg_cpo_yield > 0 else 0
            plasma_quality_cost = plasma_cost_per_kg / avg_cpo_yield if avg_cpo_yield > 0 else 0

            return {
                'period': {
                    'start_date': start_date.isoformat(),
                    'end_date': end_date.isoformat()
                },
                'cost_comparison': {
                    'home_ground': {
                        'cost_per_kg': round(home_ground_cost_per_kg, 4),
                        'total_cost': round(home_ground_cost, 2),
                        'quality_adjusted_cost': round(home_ground_quality_cost, 2)
                    },
                    'third_party': {
                        'cost_per_kg': round(third_party_cost_per_kg, 4),
                        'total_cost': round(third_party_cost, 2),
                        'quality_adjusted_cost': round(third_party_quality_cost, 2),
                        'premium': '25%'
                    },
                    'plasma': {
                        'cost_per_kg': round(plasma_cost_per_kg, 4),
                        'total_cost': round(plasma_cost, 2),
                        'quality_adjusted_cost': round(plasma_quality_cost, 2),
                        'premium': '10%'
                    }
                },
                'cost_analysis': {
                    'most_expensive': 'third_party' if third_party_cost_per_kg > plasma_cost_per_kg else 'plasma',
                    'least_expensive': 'home_ground',
                    'potential_savings': {
                        'vs_third_party': round(savings_vs_third_party, 2),
                        'vs_plasma': round(savings_vs_plasma, 2)
                    }
                },
                'recommendations': self._generate_cost_recommendations(
                    home_ground_volume, third_party_volume, plasma_volume,
                    savings_vs_third_party, savings_vs_plasma
                )
            }

        except Exception as e:
            logger.error(f"Error comparing source costs: {e}")
            return {'status': 'error', 'message': str(e)}

    def analyze_cost_trends(self, days: int = 30) -> Dict:
        """
        Analyze cost trends over time.

        Args:
            days: Number of days to analyze (default: 30)

        Returns:
            Dictionary with trend analysis
        """
        try:
            end_date = datetime.now()
            start_date = end_date - timedelta(days=days)

            # Get daily cost data
            query = self.db.query(
                PlantationProduction.production_date,
                func.sum(PlantationProduction.tbs_home_ground).label('home_ground'),
                func.sum(PlantationProduction.tbs_third_party).label('third_party'),
                func.sum(PlantationProduction.tbs_plasma).label('plasma'),
                func.sum(PlantationProduction.cpo_produce).label('cpo')
            ).filter(
                and_(
                    PlantationProduction.production_date >= start_date,
                    PlantationProduction.production_date <= end_date
                )
            ).group_by(PlantationProduction.production_date).order_by(asc(PlantationProduction.production_date))

            results = query.all()

            if not results:
                return {
                    'status': 'no_data',
                    'message': f'No cost data found for last {days} days'
                }

            # Process data
            dates = [r.production_date.date() for r in results]
            home_ground_volumes = [r.home_ground or 0 for r in results]
            third_party_volumes = [r.third_party or 0 for r in results]
            plasma_volumes = [r.plasma or 0 for r in results]
            cpo_volumes = [r.cpo or 0 for r in results]

            # Calculate daily costs
            daily_costs = []
            for i in range(len(results)):
                daily_cost = (
                    home_ground_volumes[i] * self.cost_thresholds['base_price'] +
                    third_party_volumes[i] * self.cost_thresholds['base_price'] * 1.25 +
                    plasma_volumes[i] * self.cost_thresholds['base_price'] * 1.10
                )
                daily_costs.append(daily_cost)

            # Calculate trends
            if len(daily_costs) >= 2:
                cost_trend = 'increasing' if daily_costs[-1] > daily_costs[0] else 'decreasing'
                cost_change = daily_costs[-1] - daily_costs[0]
                cost_change_pct = (cost_change / daily_costs[0] * 100) if daily_costs[0] > 0 else 0
            else:
                cost_trend = 'insufficient_data'
                cost_change = 0
                cost_change_pct = 0

            # Calculate averages
            avg_daily_cost = np.mean(daily_costs)
            total_cost = sum(daily_costs)

            # Calculate cost efficiency (cost per kg CPO)
            cost_efficiency = []
            for i in range(len(results)):
                if cpo_volumes[i] > 0:
                    efficiency = daily_costs[i] / cpo_volumes[i]
                    cost_efficiency.append(efficiency)

            avg_cost_per_kg_cpo = np.mean(cost_efficiency) if cost_efficiency else 0

            return {
                'period': {
                    'start_date': start_date.date().isoformat(),
                    'end_date': end_date.date().isoformat(),
                    'days': days
                },
                'trends': {
                    'cost_trend': {
                        'direction': cost_trend,
                        'change': round(cost_change, 2),
                        'change_percentage': round(cost_change_pct, 2),
                        'current': round(daily_costs[-1], 2) if daily_costs else None,
                        'average': round(avg_daily_cost, 2)
                    }
                },
                'summary': {
                    'total_cost': round(total_cost, 2),
                    'average_daily_cost': round(avg_daily_cost, 2),
                    'average_cost_per_kg_cpo': round(avg_cost_per_kg_cpo, 2)
                },
                'insights': self._generate_cost_insights(cost_trend, cost_change_pct)
            }

        except Exception as e:
            logger.error(f"Error analyzing cost trends: {e}")
            return {'status': 'error', 'message': str(e)}

    def calculate_sourcing_optimization(self, target_daily_volume: float) -> Dict:
        """
        Calculate optimal sourcing strategy for target volume.

        Args:
            target_daily_volume: Target daily TBS volume

        Returns:
            Dictionary with optimization recommendations
        """
        try:
            # Get current sourcing mix
            recent_data = self.db.query(
                func.avg(PlantationProduction.tbs_home_ground / PlantationProduction.tbs_receive).label('home_ground_pct'),
                func.avg(PlantationProduction.tbs_third_party / PlantationProduction.tbs_receive).label('third_party_pct'),
                func.avg(PlantationProduction.tbs_plasma / PlantationProduction.tbs_receive).label('plasma_pct')
            ).filter(
                PlantationProduction.tbs_receive > 0
            ).first()

            if not recent_data:
                return {
                    'status': 'no_data',
                    'message': 'No recent sourcing data available'
                }

            current_home_ground_pct = recent_data.home_ground_pct or 0.65
            current_third_party_pct = recent_data.third_party_pct or 0.25
            current_plasma_pct = recent_data.plasma_pct or 0.10

            # Calculate current and optimal costs
            current_cost = (
                target_daily_volume * current_home_ground_pct * self.cost_thresholds['base_price'] +
                target_daily_volume * current_third_party_pct * self.cost_thresholds['base_price'] * 1.25 +
                target_daily_volume * current_plasma_pct * self.cost_thresholds['base_price'] * 1.10
            )

            # Optimal mix (more home ground, less third party)
            optimal_home_ground_pct = 0.75
            optimal_third_party_pct = 0.15
            optimal_plasma_pct = 0.10

            optimal_cost = (
                target_daily_volume * optimal_home_ground_pct * self.cost_thresholds['base_price'] +
                target_daily_volume * optimal_third_party_pct * self.cost_thresholds['base_price'] * 1.25 +
                target_daily_volume * optimal_plasma_pct * self.cost_thresholds['base_price'] * 1.10
            )

            monthly_savings = (current_cost - optimal_cost) * 30
            annual_savings = monthly_savings * 12

            return {
                'target_volume': target_daily_volume,
                'current_sourcing': {
                    'home_ground_pct': round(current_home_ground_pct * 100, 2),
                    'third_party_pct': round(current_third_party_pct * 100, 2),
                    'plasma_pct': round(current_plasma_pct * 100, 2),
                    'daily_cost': round(current_cost, 2)
                },
                'optimal_sourcing': {
                    'home_ground_pct': round(optimal_home_ground_pct * 100, 2),
                    'third_party_pct': round(optimal_third_party_pct * 100, 2),
                    'plasma_pct': round(optimal_plasma_pct * 100, 2),
                    'daily_cost': round(optimal_cost, 2)
                },
                'optimization_potential': {
                    'daily_savings': round(current_cost - optimal_cost, 2),
                    'monthly_savings': round(monthly_savings, 2),
                    'annual_savings': round(annual_savings, 2),
                    'savings_percentage': round(((current_cost - optimal_cost) / current_cost * 100), 2)
                },
                'recommendations': [
                    f"Increase home ground sourcing by {(optimal_home_ground_pct - current_home_ground_pct) * 100:.1f}%",
                    f"Reduce third-party dependency by {(current_third_party_pct - optimal_third_party_pct) * 100:.1f}%",
                    f"Potential annual savings: ${annual_savings:,.2f}",
                    "Focus on expanding own plantation capacity"
                ]
            }

        except Exception as e:
            logger.error(f"Error calculating sourcing optimization: {e}")
            return {'status': 'error', 'message': str(e)}

    def _generate_cost_recommendations(self, home_ground_vol: float, third_party_vol: float,
                                      plasma_vol: float, savings_vs_third: float,
                                      savings_vs_plasma: float) -> List[str]:
        """Generate cost optimization recommendations."""
        recommendations = []

        # Dependency warnings
        total_vol = home_ground_vol + third_party_vol + plasma_vol
        if total_vol > 0:
            third_party_pct = (third_party_vol / total_vol) * 100
            if third_party_pct > 40:
                recommendations.append(
                    f"High third-party dependency ({third_party_pct:.1f}%) - consider increasing home ground sourcing"
                )

        # Savings opportunities
        if savings_vs_third > 1000:
            recommendations.append(
                f"Potential savings vs third-party: ${savings_vs_third:,.2f} - evaluate home ground capacity"
            )

        if savings_vs_plasma > 500:
            recommendations.append(
                f"Potential savings vs plasma: ${savings_vs_plasma:,.2f} - review plasma farmer contracts"
            )

        # Cost efficiency
        if third_party_vol > home_ground_vol * 0.5:
            recommendations.append(
                "Third-party volume is high - ensure quality justifies the cost premium"
            )

        return recommendations

    def _generate_cost_insights(self, trend: str, change_pct: float) -> List[str]:
        """Generate insights from cost trend data."""
        insights = []

        if trend == 'increasing':
            insights.append(f"Cost trend is increasing ({change_pct:+.1f}%) - review pricing agreements")
        elif trend == 'decreasing':
            insights.append(f"Cost trend is decreasing ({change_pct:+.1f}%) - positive development")

        # Check for cost volatility
        if abs(change_pct) > 20:
            insights.append("High cost volatility detected - consider price stability measures")

        return insights
