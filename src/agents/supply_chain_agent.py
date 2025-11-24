"""
Supply Chain Optimization Agent - Task 4
Palm Plantation Intelligence System

This agent specializes in TBS sourcing strategy, supply chain optimization,
logistics efficiency, and third-party supplier management.
"""

from datetime import datetime, timedelta, timezone
from typing import Dict, List, Optional, Tuple
import logging
from sqlalchemy.orm import Session
from sqlalchemy import func, and_, desc
import pandas as pd
import numpy as np

try:
    # Relative import for package usage
    from ..database import SessionLocal
    from ..models import PlantationProduction, PlantationEstate, BSPDomainMetrics
except ImportError:
    # Absolute import for standalone execution
    from database import SessionLocal
    from models import PlantationProduction, PlantationEstate, BSPDomainMetrics

# Configure logging
logger = logging.getLogger(__name__)

class SupplyChainAgent:
    """
    Specialized agent for supply chain optimization.

    Capabilities:
    - TBS source tracking (home ground vs third party vs plasma)
    - Supply chain efficiency analysis
    - Supplier performance evaluation
    - Logistics optimization recommendations
    - Cost analysis and sourcing strategy
    """

    def __init__(self, session: Session = None):
        self.session = session or SessionLocal()
        self.supply_thresholds = {
            'home_ground_optimal_min': 0.60,    # At least 60% from own plantations
            'home_ground_optimal_max': 0.80,    # At most 80% from own plantations
            'third_party_warning': 0.40,        # >40% third party is warning
            'third_party_critical': 0.50,       # >50% third party is critical
            'plasma_target': 0.15,              # 15% plasma is target
            'variance_threshold': 0.20,         # 20% variance threshold
            'efficiency_min': 0.75              # Minimum efficiency threshold
        }

    def get_supply_chain_summary(self, start_date: datetime, end_date: datetime,
                                estate_id: int = None) -> Dict:
        """
        Get comprehensive supply chain summary for a period.

        Args:
            start_date: Start date for analysis
            end_date: End date for analysis
            estate_id: Specific estate ID (default: all estates)

        Returns:
            Dict containing supply chain metrics
        """
        try:
            # Build query
            query = self.session.query(PlantationProduction).filter(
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

            # Calculate supply totals
            total_tbs_receive = sum(r.tbs_receive for r in records)
            total_home_ground = sum(r.tbs_home_ground for r in records)
            total_third_party = sum(r.tbs_third_party for r in records)
            total_plasma = sum(r.tbs_plasma for r in records)

            # Calculate source percentages
            home_ground_pct = (total_home_ground / total_tbs_receive) if total_tbs_receive > 0 else 0
            third_party_pct = (total_third_party / total_tbs_receive) if total_tbs_receive > 0 else 0
            plasma_pct = (total_plasma / total_tbs_receive) if total_tbs_receive > 0 else 0

            # Calculate efficiency by source
            home_ground_efficiency = self._calculate_source_efficiency(records, 'home_ground')
            third_party_efficiency = self._calculate_source_efficiency(records, 'third_party')
            plasma_efficiency = self._calculate_source_efficiency(records, 'plasma')

            # Cost analysis (simplified)
            estimated_costs = self._estimate_supply_costs(
                total_home_ground, total_third_party, total_plasma
            )

            # Risk assessment
            risk_assessment = self._assess_supply_risk(
                home_ground_pct, third_party_pct, plasma_pct
            )

            # Estate breakdown
            estate_breakdown = self._get_estate_supply_breakdown(records, start_date, end_date)

            return {
                'status': 'success',
                'period': {
                    'start_date': start_date.date().isoformat(),
                    'end_date': end_date.date().isoformat(),
                    'days': (end_date - start_date).days + 1,
                    'records_analyzed': len(records)
                },
                'supply_summary': {
                    'total_tbs_received': round(total_tbs_receive, 2),
                    'sources': {
                        'home_ground': {
                            'volume': round(total_home_ground, 2),
                            'percentage': round(home_ground_pct, 4),
                            'efficiency': round(home_ground_efficiency, 4),
                            'status': self._assess_source_status(home_ground_pct, 'home_ground')
                        },
                        'third_party': {
                            'volume': round(total_third_party, 2),
                            'percentage': round(third_party_pct, 4),
                            'efficiency': round(third_party_efficiency, 4),
                            'status': self._assess_source_status(third_party_pct, 'third_party')
                        },
                        'plasma': {
                            'volume': round(total_plasma, 2),
                            'percentage': round(plasma_pct, 4),
                            'efficiency': round(plasma_efficiency, 4),
                            'status': self._assess_source_status(plasma_pct, 'plasma')
                        }
                    },
                    'balance_assessment': self._assess_source_balance(home_ground_pct, third_party_pct, plasma_pct)
                },
                'cost_analysis': estimated_costs,
                'risk_assessment': risk_assessment,
                'estate_breakdown': estate_breakdown,
                'alerts': self._generate_supply_alerts(records),
                'insights': self._generate_supply_insights(records),
                'recommendations': self._generate_optimization_recommendations(
                    home_ground_pct, third_party_pct, plasma_pct,
                    home_ground_efficiency, third_party_efficiency, plasma_efficiency
                )
            }

        except Exception as e:
            logger.error(f"Error generating supply chain summary: {e}")
            return {
                'status': 'error',
                'message': str(e)
            }

    def get_supply_chain_trends(self, period_days: int = 30, estate_id: int = None) -> Dict:
        """
        Analyze supply chain trends over time.

        Args:
            period_days: Number of days to analyze
            estate_id: Specific estate ID (default: all estates)

        Returns:
            Dict containing trend analysis
        """
        try:
            end_date = datetime.now(timezone.utc)
            start_date = end_date - timedelta(days=period_days)

            query = self.session.query(PlantationProduction).filter(
                and_(
                    PlantationProduction.production_date >= start_date,
                    PlantationProduction.production_date <= end_date
                )
            )

            if estate_id:
                query = query.filter(PlantationProduction.estate_id == estate_id)

            records = query.order_by(PlantationProduction.production_date).all()

            if len(records) < 7:
                return {
                    'status': 'insufficient_data',
                    'message': f'Need at least 7 days of data. Found {len(records)} records.'
                }

            # Convert to DataFrame
            data = []
            for record in records:
                estate = self.session.query(PlantationEstate).filter(
                    PlantationEstate.id == record.estate_id
                ).first()

                total_sources = record.tbs_home_ground + record.tbs_third_party + record.tbs_plasma

                data.append({
                    'date': record.production_date.date(),
                    'estate_code': estate.estate_code if estate else 'Unknown',
                    'tbs_receive': record.tbs_receive,
                    'tbs_home_ground': record.tbs_home_ground,
                    'tbs_third_party': record.tbs_third_party,
                    'tbs_plasma': record.tbs_plasma,
                    'tbs_efficiency': record.tbs_efficiency or 0,
                    'home_ground_pct': (record.tbs_home_ground / total_sources) if total_sources > 0 else 0,
                    'third_party_pct': (record.tbs_third_party / total_sources) if total_sources > 0 else 0,
                    'plasma_pct': (record.tbs_plasma / total_sources) if total_sources > 0 else 0
                })

            df = pd.DataFrame(data)

            # Calculate daily totals
            daily_totals = df.groupby('date').agg({
                'tbs_receive': 'sum',
                'tbs_home_ground': 'sum',
                'tbs_third_party': 'sum',
                'tbs_plasma': 'sum',
                'tbs_efficiency': 'mean'
            }).reset_index()

            # Calculate daily percentages
            daily_totals['total_sources'] = (
                daily_totals['tbs_home_ground'] +
                daily_totals['tbs_third_party'] +
                daily_totals['tbs_plasma']
            )

            daily_totals['home_ground_pct'] = daily_totals['tbs_home_ground'] / daily_totals['total_sources']
            daily_totals['third_party_pct'] = daily_totals['tbs_third_party'] / daily_totals['total_sources']
            daily_totals['plasma_pct'] = daily_totals['tbs_plasma'] / daily_totals['total_sources']

            # Calculate moving averages
            daily_totals['home_ground_pct_ma7'] = daily_totals['home_ground_pct'].rolling(window=7).mean()
            daily_totals['third_party_pct_ma7'] = daily_totals['third_party_pct'].rolling(window=7).mean()

            # Calculate trends
            home_ground_trend = self._calculate_trend_slope(daily_totals['home_ground_pct'].values)
            third_party_trend = self._calculate_trend_slope(daily_totals['third_party_pct'].values)
            plasma_trend = self._calculate_trend_slope(daily_totals['plasma_pct'].values)
            efficiency_trend = self._calculate_trend_slope(daily_totals['tbs_efficiency'].values)

            # Identify patterns
            patterns = self._identify_supply_patterns(daily_totals)

            # Performance insights
            insights = self._analyze_supply_trends(daily_totals)

            return {
                'status': 'success',
                'period': {
                    'days_analyzed': period_days,
                    'start_date': start_date.date().isoformat(),
                    'end_date': end_date.date().isoformat(),
                    'data_points': len(daily_totals)
                },
                'trend_analysis': {
                    'home_ground_trend': {
                        'direction': self._interpret_trend(home_ground_trend),
                        'slope': round(home_ground_trend, 6)
                    },
                    'third_party_trend': {
                        'direction': self._interpret_trend(third_party_trend),
                        'slope': round(third_party_trend, 6)
                    },
                    'plasma_trend': {
                        'direction': self._interpret_trend(plasma_trend),
                        'slope': round(plasma_trend, 6)
                    },
                    'efficiency_trend': {
                        'direction': self._interpret_trend(efficiency_trend),
                        'slope': round(efficiency_trend, 6)
                    }
                },
                'daily_data': daily_totals.to_dict('records'),
                'patterns': patterns,
                'insights': insights,
                'recommendations': self._generate_trend_recommendations(
                    home_ground_trend, third_party_trend, plasma_trend
                )
            }

        except Exception as e:
            logger.error(f"Error generating supply chain trends: {e}")
            return {
                'status': 'error',
                'message': str(e)
            }

    def get_sourcing_strategy_recommendations(self, target_daily_volume: float = None) -> Dict:
        """
        Generate strategic sourcing recommendations.

        Args:
            target_daily_volume: Target daily TBS volume

        Returns:
            Dict containing strategic recommendations
        """
        try:
            # Get recent performance (last 30 days)
            end_date = datetime.now(timezone.utc)
            start_date = end_date - timedelta(days=30)

            records = self.session.query(PlantationProduction).filter(
                and_(
                    PlantationProduction.production_date >= start_date,
                    PlantationProduction.production_date < end_date
                )
            ).all()

            if not records:
                return {
                    'status': 'no_data',
                    'message': 'Insufficient data for strategic analysis'
                }

            # Calculate current sourcing patterns
            total_home_ground = sum(r.tbs_home_ground for r in records)
            total_third_party = sum(r.tbs_third_party for r in records)
            total_plasma = sum(r.tbs_plasma for r in records)
            total_volume = total_home_ground + total_third_party + total_plasma

            current_home_pct = total_home_ground / total_volume if total_volume > 0 else 0
            current_third_party_pct = total_third_party / total_volume if total_volume > 0 else 0
            current_plasma_pct = total_plasma / total_volume if total_volume > 0 else 0

            # Calculate average daily volumes
            avg_daily_volume = total_volume / 30
            avg_daily_home = total_home_ground / 30
            avg_daily_third_party = total_third_party / 30
            avg_daily_plasma = total_plasma / 30

            # Target volume (use provided or calculate from trend)
            if target_daily_volume is None:
                # Simple projection based on last 7 days
                recent_records = [r for r in records if (end_date - r.production_date).days <= 7]
                if recent_records:
                    target_daily_volume = sum(r.tbs_receive for r in recent_records) / len(recent_records)
                else:
                    target_daily_volume = avg_daily_volume

            # Generate strategic scenarios
            scenarios = self._generate_sourcing_scenarios(
                current_home_pct, current_third_party_pct, current_plasma_pct,
                target_daily_volume
            )

            # Calculate risk mitigation strategies
            mitigation_strategies = self._generate_mitigation_strategies(
                current_home_pct, current_third_party_pct
            )

            return {
                'status': 'success',
                'current_state': {
                    'avg_daily_volume': round(avg_daily_volume, 2),
                    'home_ground_pct': round(current_home_pct, 4),
                    'third_party_pct': round(current_third_party_pct, 4),
                    'plasma_pct': round(current_plasma_pct, 4),
                    'balance_status': self._assess_source_balance(
                        current_home_pct, current_third_party_pct, current_plasma_pct
                    )
                },
                'target_state': {
                    'target_daily_volume': round(target_daily_volume, 2),
                    'recommended_mix': {
                        'home_ground': 0.70,  # 70% from own plantations
                        'third_party': 0.20,   # 20% from third party
                        'plasma': 0.10         # 10% from plasma
                    }
                },
                'strategic_scenarios': scenarios,
                'risk_mitigation': mitigation_strategies,
                'implementation_plan': self._create_implementation_plan(scenarios)
            }

        except Exception as e:
            logger.error(f"Error generating sourcing strategy: {e}")
            return {
                'status': 'error',
                'message': str(e)
            }

    def _calculate_source_efficiency(self, records: List[PlantationProduction], source: str) -> float:
        """Calculate average efficiency for a specific source."""
        efficiencies = []

        for record in records:
            if source == 'home_ground' and record.tbs_home_ground > 0:
                if record.tbs_efficiency:
                    efficiencies.append(record.tbs_efficiency)
            elif source == 'third_party' and record.tbs_third_party > 0:
                if record.tbs_efficiency:
                    efficiencies.append(record.tbs_efficiency)
            elif source == 'plasma' and record.tbs_plasma > 0:
                if record.tbs_efficiency:
                    efficiencies.append(record.tbs_efficiency)

        return np.mean(efficiencies) if efficiencies else 0

    def _estimate_supply_costs(self, home_ground: float, third_party: float, plasma: float) -> Dict:
        """Estimate costs for different supply sources (simplified)."""
        # Assumed cost coefficients (relative to home ground = 1.0)
        cost_coefficients = {
            'home_ground': 1.0,
            'third_party': 1.15,  # 15% premium
            'plasma': 1.05        # 5% premium
        }

        total_home_cost = home_ground * cost_coefficients['home_ground']
        total_third_party_cost = third_party * cost_coefficients['third_party']
        total_plasma_cost = plasma * cost_coefficients['plasma']
        total_cost = total_home_cost + total_third_party_cost + total_plasma_cost

        return {
            'estimated_costs': {
                'home_ground': round(total_home_cost, 2),
                'third_party': round(total_third_party_cost, 2),
                'plasma': round(total_plasma_cost, 2),
                'total': round(total_cost, 2)
            },
            'cost_breakdown': {
                'home_ground_pct': round((total_home_cost / total_cost * 100) if total_cost > 0 else 0, 2),
                'third_party_pct': round((total_third_party_cost / total_cost * 100) if total_cost > 0 else 0, 2),
                'plasma_pct': round((total_plasma_cost / total_cost * 100) if total_cost > 0 else 0, 2)
            },
            'cost_efficiency_index': round(
                (home_ground + third_party + plasma) / total_cost, 4
            ) if total_cost > 0 else 0
        }

    def _assess_supply_risk(self, home_pct: float, third_party_pct: float, plasma_pct: float) -> Dict:
        """Assess supply chain risk level."""
        risk_score = 0
        risk_factors = []

        # High dependency on third party increases risk
        if third_party_pct > self.supply_thresholds['third_party_critical']:
            risk_score += 3
            risk_factors.append('Critical third-party dependency')
        elif third_party_pct > self.supply_thresholds['third_party_warning']:
            risk_score += 2
            risk_factors.append('High third-party dependency')

        # Low home ground percentage increases risk
        if home_pct < 0.50:
            risk_score += 2
            risk_factors.append('Low own plantation supply')

        # Plasma percentage assessment
        if plasma_pct < 0.05:
            risk_score += 1
            risk_factors.append('Underutilizing plasma suppliers')

        # Determine risk level
        if risk_score >= 4:
            risk_level = 'high'
        elif risk_score >= 2:
            risk_level = 'medium'
        else:
            risk_level = 'low'

        return {
            'risk_level': risk_level,
            'risk_score': risk_score,
            'risk_factors': risk_factors,
            'mitigation_priority': 'immediate' if risk_level == 'high' else 'moderate' if risk_level == 'medium' else 'low'
        }

    def _assess_source_status(self, percentage: float, source: str) -> str:
        """Assess the status of a specific source."""
        if source == 'home_ground':
            if percentage >= self.supply_thresholds['home_ground_optimal_min']:
                return 'optimal'
            elif percentage >= 0.50:
                return 'adequate'
            else:
                return 'insufficient'
        elif source == 'third_party':
            if percentage >= self.supply_thresholds['third_party_critical']:
                return 'critical'
            elif percentage >= self.supply_thresholds['third_party_warning']:
                return 'warning'
            else:
                return 'acceptable'
        elif source == 'plasma':
            if percentage >= self.supply_thresholds['plasma_target']:
                return 'optimal'
            elif percentage >= 0.10:
                return 'adequate'
            else:
                return 'underutilized'

        return 'unknown'

    def _assess_source_balance(self, home_pct: float, third_party_pct: float, plasma_pct: float) -> str:
        """Assess overall source balance health."""
        if (home_pct >= self.supply_thresholds['home_ground_optimal_min'] and
            home_pct <= self.supply_thresholds['home_ground_optimal_max'] and
            third_party_pct <= self.supply_thresholds['third_party_warning']):
            return 'optimal'
        elif home_pct >= 0.60:
            return 'good'
        elif home_pct >= 0.50:
            return 'acceptable'
        else:
            return 'imbalanced'

    def _get_estate_supply_breakdown(self, records: List[PlantationProduction],
                                   start_date: datetime, end_date: datetime) -> List[Dict]:
        """Get supply chain breakdown by estate."""
        estate_data = {}

        for record in records:
            estate_id = record.estate_id
            if estate_id not in estate_data:
                estate = self.session.query(PlantationEstate).filter(
                    PlantationEstate.id == estate_id
                ).first()

                estate_data[estate_id] = {
                    'estate_id': estate_id,
                    'estate_code': estate.estate_code if estate else 'Unknown',
                    'estate_name': estate.estate_name if estate else 'Unknown Estate',
                    'tbs_receive': 0,
                    'tbs_home_ground': 0,
                    'tbs_third_party': 0,
                    'tbs_plasma': 0,
                    'tbs_efficiencies': []
                }

            estate_data[estate_id]['tbs_receive'] += record.tbs_receive
            estate_data[estate_id]['tbs_home_ground'] += record.tbs_home_ground
            estate_data[estate_id]['tbs_third_party'] += record.tbs_third_party
            estate_data[estate_id]['tbs_plasma'] += record.tbs_plasma

            if record.tbs_efficiency:
                estate_data[estate_id]['tbs_efficiencies'].append(record.tbs_efficiency)

        # Calculate percentages and stats
        for estate_id in estate_data:
            data = estate_data[estate_id]
            total_sources = data['tbs_home_ground'] + data['tbs_third_party'] + data['tbs_plasma']

            data['home_ground_pct'] = (data['tbs_home_ground'] / total_sources) if total_sources > 0 else 0
            data['third_party_pct'] = (data['tbs_third_party'] / total_sources) if total_sources > 0 else 0
            data['plasma_pct'] = (data['tbs_plasma'] / total_sources) if total_sources > 0 else 0

            data['avg_efficiency'] = np.mean(data['tbs_efficiencies']) if data['tbs_efficiencies'] else 0
            data['balance_status'] = self._assess_source_balance(
                data['home_ground_pct'], data['third_party_pct'], data['plasma_pct']
            )

        return list(estate_data.values())

    def _calculate_trend_slope(self, series: np.ndarray) -> float:
        """Calculate trend slope using linear regression."""
        if len(series) < 2:
            return 0

        x = np.arange(len(series))
        slope, _ = np.polyfit(x, series, 1)
        return slope

    def _interpret_trend(self, slope: float) -> str:
        """Interpret trend direction."""
        if slope > 0.001:
            return 'increasing'
        elif slope < -0.001:
            return 'decreasing'
        else:
            return 'stable'

    def _identify_supply_patterns(self, df: pd.DataFrame) -> List[str]:
        """Identify patterns in supply chain data."""
        patterns = []

        # Check for seasonal or weekly patterns
        if len(df) >= 14:
            df['day_of_week'] = pd.to_datetime(df['date']).dt.dayofweek
            weekly_home = df.groupby('day_of_week')['home_ground_pct'].mean()
            weekly_third_party = df.groupby('day_of_week')['third_party_pct'].mean()

            home_std = weekly_home.std()
            third_party_std = weekly_third_party.std()

            if home_std > 0.05:
                patterns.append("Home ground supply varies significantly by day of week")

            if third_party_std > 0.05:
                patterns.append("Third-party supply varies significantly by day of week")

        return patterns

    def _analyze_supply_trends(self, df: pd.DataFrame) -> List[str]:
        """Analyze supply trends and generate insights."""
        insights = []

        # Overall trend analysis
        home_trend = self._calculate_trend_slope(df['home_ground_pct'].values)
        third_party_trend = self._calculate_trend_slope(df['third_party_pct'].values)

        if home_trend > 0.002:
            insights.append("Home ground supply increasing - good for supply security")
        elif home_trend < -0.002:
            insights.append("Home ground supply declining - investigate capacity")

        if third_party_trend > 0.002:
            insights.append("Third-party dependency increasing - monitor costs and risks")
        elif third_party_trend < -0.002:
            insights.append("Third-party dependency reducing - supply chain stabilizing")

        # Variance analysis
        home_variance = df['home_ground_pct'].std()
        if home_variance > 0.10:
            insights.append("High variance in home ground supply - stabilize sourcing")

        return insights

    def _generate_sourcing_scenarios(self, current_home: float, current_third: float,
                                   current_plasma: float, target_volume: float) -> List[Dict]:
        """Generate sourcing scenarios."""
        scenarios = []

        # Scenario 1: Optimize for cost
        scenarios.append({
            'name': 'Cost Optimization',
            'description': 'Maximize home ground supply to minimize costs',
            'home_ground': 0.75,
            'third_party': 0.15,
            'plasma': 0.10,
            'estimated_cost_reduction': '10-15%',
            'risk_level': 'low',
            'implementation_timeline': '30-60 days'
        })

        # Scenario 2: Balance for risk
        scenarios.append({
            'name': 'Risk Balanced',
            'description': 'Balanced approach for supply security',
            'home_ground': 0.65,
            'third_party': 0.25,
            'plasma': 0.10,
            'estimated_cost_reduction': '5-8%',
            'risk_level': 'low',
            'implementation_timeline': '60-90 days'
        })

        # Scenario 3: Security focused
        scenarios.append({
            'name': 'Supply Security',
            'description': 'Maximize supply sources diversity',
            'home_ground': 0.60,
            'third_party': 0.25,
            'plasma': 0.15,
            'estimated_cost_reduction': '0-5%',
            'risk_level': 'very_low',
            'implementation_timeline': '90-120 days'
        })

        return scenarios

    def _generate_mitigation_strategies(self, home_pct: float, third_party_pct: float) -> List[Dict]:
        """Generate risk mitigation strategies."""
        strategies = []

        if third_party_pct > 0.40:
            strategies.append({
                'priority': 'high',
                'category': 'third_party_dependency',
                'title': 'Reduce Third-Party Dependency',
                'description': 'Current third-party dependency exceeds safe threshold',
                'actions': [
                    'Expand home plantation harvesting capacity',
                    'Negotiate long-term contracts with current suppliers',
                    'Identify alternative local suppliers'
                ]
            })

        if home_pct < 0.60:
            strategies.append({
                'priority': 'medium',
                'category': 'home_capacity',
                'title': 'Increase Home Ground Supply',
                'description': 'Home ground supply below optimal range',
                'actions': [
                    'Increase harvesting frequency',
                    'Optimize transportation logistics',
                    'Invest in additional equipment'
                ]
            })

        return strategies

    def _create_implementation_plan(self, scenarios: List[Dict]) -> List[Dict]:
        """Create implementation plan for sourcing strategies."""
        plan = [
            {
                'phase': 'Immediate (0-30 days)',
                'actions': [
                    'Establish baseline metrics and KPI dashboard',
                    'Review current supplier contracts',
                    'Identify quick wins in supply chain'
                ]
            },
            {
                'phase': 'Short-term (30-90 days)',
                'actions': [
                    'Implement preferred sourcing scenario',
                    'Optimize logistics routes and schedules',
                    'Negotiate improved supplier terms'
                ]
            },
            {
                'phase': 'Medium-term (90-180 days)',
                'actions': [
                    'Invest in supply chain infrastructure',
                    'Develop alternative supplier relationships',
                    'Implement predictive supply planning'
                ]
            }
        ]

        return plan

    def _generate_supply_alerts(self, records: List[PlantationProduction]) -> List[Dict]:
        """Generate supply chain alerts."""
        alerts = []

        for record in records:
            estate = self.session.query(PlantationEstate).filter(
                PlantationEstate.id == record.estate_id
            ).first()

            estate_name = estate.estate_name if estate else f"Estate {record.estate_id}"

            total_sources = record.tbs_home_ground + record.tbs_third_party + record.tbs_plasma

            if total_sources > 0:
                home_pct = record.tbs_home_ground / total_sources
                third_party_pct = record.tbs_third_party / total_sources

                # Third-party dependency alert
                if third_party_pct > self.supply_thresholds['third_party_critical']:
                    alerts.append({
                        'type': 'critical',
                        'category': 'supply_dependency',
                        'estate': estate_name,
                        'date': record.production_date.date().isoformat(),
                        'message': f'Critical third-party dependency: {third_party_pct:.1%}',
                        'metric': 'Third-Party',
                        'value': third_party_pct,
                        'threshold': self.supply_thresholds['third_party_critical']
                    })
                elif third_party_pct > self.supply_thresholds['third_party_warning']:
                    alerts.append({
                        'type': 'warning',
                        'category': 'supply_dependency',
                        'estate': estate_name,
                        'date': record.production_date.date().isoformat(),
                        'message': f'High third-party dependency: {third_party_pct:.1%}',
                        'metric': 'Third-Party',
                        'value': third_party_pct,
                        'threshold': self.supply_thresholds['third_party_warning']
                    })

                # Efficiency alert
                if record.tbs_efficiency and record.tbs_efficiency < self.supply_thresholds['efficiency_min']:
                    alerts.append({
                        'type': 'warning',
                        'category': 'supply_efficiency',
                        'estate': estate_name,
                        'date': record.production_date.date().isoformat(),
                        'message': f'Low TBS efficiency: {record.tbs_efficiency:.2%}',
                        'metric': 'Efficiency',
                        'value': record.tbs_efficiency,
                        'threshold': self.supply_thresholds['efficiency_min']
                    })

        return alerts

    def _generate_supply_insights(self, records: List[PlantationProduction]) -> List[str]:
        """Generate supply chain insights."""
        insights = []

        # Calculate average source distribution
        total_home = sum(r.tbs_home_ground for r in records)
        total_third = sum(r.tbs_third_party for r in records)
        total_plasma = sum(r.tbs_plasma for r in records)
        total_sources = total_home + total_third + total_plasma

        if total_sources > 0:
            home_pct = total_home / total_sources
            third_party_pct = total_third / total_sources
            plasma_pct = total_plasma / total_sources

            if home_pct >= 0.70:
                insights.append(f"Strong home ground supply: {home_pct:.1%}")
            elif home_pct < 0.50:
                insights.append(f"Low home ground supply: {home_pct:.1%} - consider increasing capacity")

            if third_party_pct > 0.40:
                insights.append(f"High third-party dependency: {third_party_pct:.1%} - monitor risks")

            if plasma_pct < 0.10:
                insights.append(f"Underutilizing plasma suppliers: {plasma_pct:.1%}")

        return insights

    def _generate_optimization_recommendations(self, home_pct: float, third_party_pct: float,
                                             plasma_pct: float, home_eff: float,
                                             third_party_eff: float, plasma_eff: float) -> List[Dict]:
        """Generate optimization recommendations."""
        recommendations = []

        if home_pct < 0.60:
            recommendations.append({
                'priority': 'high',
                'category': 'capacity_expansion',
                'title': 'Increase Home Ground Supply',
                'description': f'Home ground supply at {home_pct:.1%}, below optimal 70%',
                'actions': [
                    'Increase harvesting capacity',
                    'Optimize transportation logistics',
                    'Review estate expansion opportunities'
                ],
                'potential_impact': 'Cost reduction, supply security'
            })

        if third_party_pct > 0.35:
            recommendations.append({
                'priority': 'medium',
                'category': 'risk_management',
                'title': 'Reduce Third-Party Dependency',
                'description': f'Third-party dependency at {third_party_pct:.1%}, above safe threshold',
                'actions': [
                    'Diversify supplier base',
                    'Negotiate long-term contracts',
                    'Develop alternative sources'
                ],
                'potential_impact': 'Risk reduction, cost stability'
            })

        if plasma_pct < 0.10:
            recommendations.append({
                'priority': 'medium',
                'category': 'source_optimization',
                'title': 'Expand Plasma Supplier Network',
                'description': f'Plasma supply at {plasma_pct:.1%}, below target 15%',
                'actions': [
                    'Recruit additional plasma farmers',
                    'Improve plasma collection efficiency',
                    'Offer technical support to plasma farmers'
                ],
                'potential_impact': 'Supply diversification, community development'
            })

        return recommendations

    def _generate_trend_recommendations(self, home_trend: float, third_party_trend: float,
                                      plasma_trend: float) -> List[Dict]:
        """Generate trend-based recommendations."""
        recommendations = []

        if third_party_trend > 0.005:
            recommendations.append({
                'priority': 'high',
                'category': 'trend_intervention',
                'title': 'Address Rising Third-Party Dependency',
                'description': 'Third-party dependency trending upward',
                'urgency': 'immediate'
            })

        if home_trend < -0.002:
            recommendations.append({
                'priority': 'high',
                'category': 'capacity_preservation',
                'title': 'Reverse Home Ground Supply Decline',
                'description': 'Home ground supply showing negative trend',
                'urgency': 'within_month'
            })

        return recommendations


def get_supply_chain_agent(session: Session = None) -> SupplyChainAgent:
    """Factory function to get Supply Chain Agent instance."""
    return SupplyChainAgent(session)


if __name__ == "__main__":
    # Test the Supply Chain Agent
    agent = SupplyChainAgent()

    # Test supply chain summary
    print("Testing Supply Chain Summary...")
    end_date = datetime.now(timezone.utc)
    start_date = end_date - timedelta(days=30)
    summary = agent.get_supply_chain_summary(start_date, end_date)
    print(f"Summary Status: {summary.get('status')}")

    agent.session.close()
