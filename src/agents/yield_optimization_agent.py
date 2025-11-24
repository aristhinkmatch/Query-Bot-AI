"""
CPO & PK Yield Optimization Agent - Task 3
Palm Plantation Intelligence System

This agent specializes in yield optimization analysis, extraction rate monitoring,
and quality improvement recommendations for CPO (Crude Palm Oil) and PK (Palm Kernel).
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

class YieldOptimizationAgent:
    """
    Specialized agent for CPO & PK yield optimization.

    Capabilities:
    - CPO & PK yield tracking and analysis
    - Extraction rate monitoring
    - Quality improvement recommendations
    - Processing efficiency optimization
    - Benchmark comparison and insights
    """

    def __init__(self, session: Session = None):
        self.session = session or SessionLocal()
        self.yield_thresholds = {
            'cpo_excellent': 0.20,      # CPO yield > 20% is excellent
            'cpo_good': 0.18,           # CPO yield > 18% is good
            'cpo_warning': 0.16,        # CPO yield < 16% needs attention
            'cpo_critical': 0.14,       # CPO yield < 14% is critical

            'pk_excellent': 0.05,       # PK yield > 5% is excellent
            'pk_good': 0.045,           # PK yield > 4.5% is good
            'pk_warning': 0.04,         # PK yield < 4% needs attention
            'pk_critical': 0.035,       # PK yield < 3.5% is critical

            'efficiency_decline_threshold': 0.05,  # 5% decline threshold
            'variance_threshold': 0.15   # 15% variance from mean
        }

    def get_yield_performance_summary(self, start_date: datetime, end_date: datetime,
                                    estate_id: int = None) -> Dict:
        """
        Get comprehensive yield performance summary for a period.

        Args:
            start_date: Start date for analysis
            end_date: End date for analysis
            estate_id: Specific estate ID (default: all estates)

        Returns:
            Dict containing yield performance metrics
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

            # Calculate totals
            total_ffb_processed = sum(r.ffb_process for r in records)
            total_cpo_produced = sum(r.cpo_produce for r in records)
            total_pk_produced = sum(r.pk_produce for r in records)

            # Calculate yields
            cpo_yield = (total_cpo_produced / total_ffb_processed) if total_ffb_processed > 0 else 0
            pk_yield = (total_pk_produced / total_ffb_processed) if total_ffb_processed > 0 else 0
            total_oil_yield = cpo_yield + pk_yield

            # Calculate yield statistics
            cpo_yields = [r.cpo_yield for r in records if r.cpo_yield is not None]
            pk_yields = [r.pk_yield for r in records if r.pk_yield is not None]

            cpo_stats = self._calculate_yield_stats(cpo_yields)
            pk_stats = self._calculate_yield_stats(pk_yields)

            # Estate breakdown
            estate_breakdown = self._get_estate_yield_breakdown(records, start_date, end_date)

            # Benchmark comparison
            benchmark_comparison = self._compare_with_benchmarks(cpo_yield, pk_yield)

            return {
                'status': 'success',
                'period': {
                    'start_date': start_date.date().isoformat(),
                    'end_date': end_date.date().isoformat(),
                    'days': (end_date - start_date).days + 1,
                    'records_analyzed': len(records)
                },
                'yield_performance': {
                    'cpo': {
                        'total_produced': round(total_cpo_produced, 2),
                        'yield_rate': round(cpo_yield, 4),
                        'status': self._assess_cpo_status(cpo_yield),
                        'statistics': cpo_stats
                    },
                    'pk': {
                        'total_produced': round(total_pk_produced, 2),
                        'yield_rate': round(pk_yield, 4),
                        'status': self._assess_pk_status(pk_yield),
                        'statistics': pk_stats
                    },
                    'combined': {
                        'total_oil_yield_rate': round(total_oil_yield, 4),
                        'status': 'excellent' if total_oil_yield >= 0.23 else 'good' if total_oil_yield >= 0.20 else 'warning'
                    }
                },
                'benchmark_comparison': benchmark_comparison,
                'estate_breakdown': estate_breakdown,
                'alerts': self._generate_yield_alerts(records),
                'insights': self._generate_yield_insights(records),
                'recommendations': self._generate_optimization_recommendations(cpo_yield, pk_yield)
            }

        except Exception as e:
            logger.error(f"Error generating yield performance summary: {e}")
            return {
                'status': 'error',
                'message': str(e)
            }

    def get_yield_trend_analysis(self, period_days: int = 30, estate_id: int = None) -> Dict:
        """
        Analyze yield trends over a specified period.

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

                data.append({
                    'date': record.production_date.date(),
                    'estate_code': estate.estate_code if estate else 'Unknown',
                    'ffb_processed': record.ffb_process,
                    'cpo_produced': record.cpo_produce,
                    'pk_produced': record.pk_produce,
                    'cpo_yield': record.cpo_yield or 0,
                    'pk_yield': record.pk_yield or 0,
                    'tbs_efficiency': record.tbs_efficiency or 0
                })

            df = pd.DataFrame(data)

            # Calculate daily totals
            daily_totals = df.groupby('date').agg({
                'ffb_processed': 'sum',
                'cpo_produced': 'sum',
                'pk_produced': 'sum',
                'cpo_yield': 'mean',
                'pk_yield': 'mean',
                'tbs_efficiency': 'mean'
            }).reset_index()

            # Calculate 7-day moving averages
            daily_totals['cpo_yield_ma7'] = daily_totals['cpo_yield'].rolling(window=7).mean()
            daily_totals['pk_yield_ma7'] = daily_totals['pk_yield'].rolling(window=7).mean()

            # Calculate trends
            cpo_trend = self._calculate_trend_slope(daily_totals['cpo_yield'].values)
            pk_trend = self._calculate_trend_slope(daily_totals['pk_yield'].values)
            efficiency_trend = self._calculate_trend_slope(daily_totals['tbs_efficiency'].values)

            # Identify patterns
            patterns = self._identify_yield_patterns(daily_totals)

            # Performance insights
            insights = self._analyze_yield_trends(daily_totals)

            return {
                'status': 'success',
                'period': {
                    'days_analyzed': period_days,
                    'start_date': start_date.date().isoformat(),
                    'end_date': end_date.date().isoformat(),
                    'data_points': len(daily_totals)
                },
                'trend_analysis': {
                    'cpo_yield_trend': {
                        'direction': self._interpret_trend(cpo_trend),
                        'slope': round(cpo_trend, 6),
                        'strength': self._calculate_trend_strength(daily_totals['cpo_yield'].values)
                    },
                    'pk_yield_trend': {
                        'direction': self._interpret_trend(pk_trend),
                        'slope': round(pk_trend, 6),
                        'strength': self._calculate_trend_strength(daily_totals['pk_yield'].values)
                    },
                    'efficiency_trend': {
                        'direction': self._interpret_trend(efficiency_trend),
                        'slope': round(efficiency_trend, 6)
                    }
                },
                'daily_data': daily_totals.to_dict('records'),
                'patterns': patterns,
                'insights': insights,
                'recommendations': self._generate_trend_recommendations(cpo_trend, pk_trend, efficiency_trend)
            }

        except Exception as e:
            logger.error(f"Error generating yield trend analysis: {e}")
            return {
                'status': 'error',
                'message': str(e)
            }

    def get_yield_optimization_scenarios(self, target_improvement: float = 0.02) -> Dict:
        """
        Generate yield optimization scenarios and projections.

        Args:
            target_improvement: Target yield improvement (default: 2%)

        Returns:
            Dict containing optimization scenarios
        """
        try:
            # Get recent performance data (last 30 days)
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
                    'message': 'Insufficient data for optimization scenarios'
                }

            # Calculate current average yields
            current_cpo_yield = np.mean([r.cpo_yield for r in records if r.cpo_yield])
            current_pk_yield = np.mean([r.pk_yield for r in records if r.pk_yield])
            current_ffb_volume = np.mean([r.ffb_process for r in records])

            # Calculate scenarios
            scenarios = []

            # Scenario 1: CPO Yield Improvement
            cpo_improved = current_cpo_yield * (1 + target_improvement)
            cpo_additional = (cpo_improved - current_cpo_yield) * current_ffb_volume
            scenarios.append({
                'name': 'CPO Yield Optimization',
                'description': f'Improve CPO yield by {target_improvement:.1%}',
                'current_yield': round(current_cpo_yield, 4),
                'target_yield': round(cpo_improved, 4),
                'improvement': round(target_improvement, 4),
                'additional_production': round(cpo_additional, 2),
                'potential_revenue_increase': round(cpo_additional * 800, 2),  # Assume $800/ton
                'priority': 'high'
            })

            # Scenario 2: PK Yield Improvement
            pk_improved = current_pk_yield * (1 + target_improvement)
            pk_additional = (pk_improved - current_pk_yield) * current_ffb_volume
            scenarios.append({
                'name': 'PK Yield Optimization',
                'description': f'Improve PK yield by {target_improvement:.1%}',
                'current_yield': round(current_pk_yield, 4),
                'target_yield': round(pk_improved, 4),
                'improvement': round(target_improvement, 4),
                'additional_production': round(pk_additional, 2),
                'potential_revenue_increase': round(pk_additional * 500, 2),  # Assume $500/ton
                'priority': 'medium'
            })

            # Scenario 3: Combined Improvement
            combined_improved = (current_cpo_yield + current_pk_yield) * (1 + target_improvement)
            combined_additional = (combined_improved - (current_cpo_yield + current_pk_yield)) * current_ffb_volume
            scenarios.append({
                'name': 'Combined Yield Optimization',
                'description': f'Improve overall oil yield by {target_improvement:.1%}',
                'current_yield': round(current_cpo_yield + current_pk_yield, 4),
                'target_yield': round(combined_improved, 4),
                'improvement': round(target_improvement, 4),
                'additional_production': round(combined_additional, 2),
                'potential_revenue_increase': round(combined_additional * 650, 2),  # Blended value
                'priority': 'high'
            })

            # Calculate best practices
            best_performers = self._identify_best_performers(records)

            return {
                'status': 'success',
                'baseline': {
                    'current_cpo_yield': round(current_cpo_yield, 4),
                    'current_pk_yield': round(current_pk_yield, 4),
                    'current_combined_yield': round(current_cpo_yield + current_pk_yield, 4),
                    'avg_daily_ffb': round(current_ffb_volume, 2),
                    'analysis_period': '30 days'
                },
                'optimization_scenarios': scenarios,
                'best_practices': best_performers,
                'implementation_roadmap': self._create_optimization_roadmap(scenarios)
            }

        except Exception as e:
            logger.error(f"Error generating optimization scenarios: {e}")
            return {
                'status': 'error',
                'message': str(e)
            }

    def _calculate_yield_stats(self, yields: List[float]) -> Dict:
        """Calculate yield statistics."""
        if not yields:
            return {}

        return {
            'mean': round(np.mean(yields), 4),
            'median': round(np.median(yields), 4),
            'std': round(np.std(yields), 4),
            'min': round(min(yields), 4),
            'max': round(max(yields), 4),
            'q25': round(np.percentile(yields, 25), 4),
            'q75': round(np.percentile(yields, 75), 4)
        }

    def _assess_cpo_status(self, yield_rate: float) -> str:
        """Assess CPO yield status."""
        if yield_rate >= self.yield_thresholds['cpo_excellent']:
            return 'excellent'
        elif yield_rate >= self.yield_thresholds['cpo_good']:
            return 'good'
        elif yield_rate >= self.yield_thresholds['cpo_warning']:
            return 'warning'
        else:
            return 'critical'

    def _assess_pk_status(self, yield_rate: float) -> str:
        """Assess PK yield status."""
        if yield_rate >= self.yield_thresholds['pk_excellent']:
            return 'excellent'
        elif yield_rate >= self.yield_thresholds['pk_good']:
            return 'good'
        elif yield_rate >= self.yield_thresholds['pk_warning']:
            return 'warning'
        else:
            return 'critical'

    def _get_estate_yield_breakdown(self, records: List[PlantationProduction],
                                  start_date: datetime, end_date: datetime) -> List[Dict]:
        """Get yield performance breakdown by estate."""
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
                    'ffb_processed': 0,
                    'cpo_produced': 0,
                    'pk_produced': 0,
                    'cpo_yields': [],
                    'pk_yields': []
                }

            estate_data[estate_id]['ffb_processed'] += record.ffb_process
            estate_data[estate_id]['cpo_produced'] += record.cpo_produce
            estate_data[estate_id]['pk_produced'] += record.pk_produce

            if record.cpo_yield:
                estate_data[estate_id]['cpo_yields'].append(record.cpo_yield)
            if record.pk_yield:
                estate_data[estate_id]['pk_yields'].append(record.pk_yield)

        # Calculate yields and stats
        for estate_id in estate_data:
            data = estate_data[estate_id]
            total_ffb = data['ffb_processed']

            data['cpo_yield_rate'] = (data['cpo_produced'] / total_ffb) if total_ffb > 0 else 0
            data['pk_yield_rate'] = (data['pk_produced'] / total_ffb) if total_ffb > 0 else 0

            data['cpo_yield_stats'] = self._calculate_yield_stats(data['cpo_yields'])
            data['pk_yield_stats'] = self._calculate_yield_stats(data['pk_yields'])

            data['status'] = 'excellent' if data['cpo_yield_rate'] >= 0.20 else 'good' if data['cpo_yield_rate'] >= 0.18 else 'warning'

        return list(estate_data.values())

    def _compare_with_benchmarks(self, cpo_yield: float, pk_yield: float) -> Dict:
        """Compare yields with industry benchmarks."""
        return {
            'cpo': {
                'current': round(cpo_yield, 4),
                'benchmark_excellent': 0.22,
                'benchmark_good': 0.20,
                'benchmark_average': 0.18,
                'status_vs_benchmark': 'above_average' if cpo_yield >= 0.20 else 'average' if cpo_yield >= 0.18 else 'below_average'
            },
            'pk': {
                'current': round(pk_yield, 4),
                'benchmark_excellent': 0.055,
                'benchmark_good': 0.05,
                'benchmark_average': 0.045,
                'status_vs_benchmark': 'above_average' if pk_yield >= 0.05 else 'average' if pk_yield >= 0.045 else 'below_average'
            }
        }

    def _calculate_trend_slope(self, series: np.ndarray) -> float:
        """Calculate trend slope using linear regression."""
        if len(series) < 2:
            return 0

        x = np.arange(len(series))
        slope, _ = np.polyfit(x, series, 1)
        return slope

    def _interpret_trend(self, slope: float) -> str:
        """Interpret trend direction."""
        if slope > 0.0001:
            return 'improving'
        elif slope < -0.0001:
            return 'declining'
        else:
            return 'stable'

    def _calculate_trend_strength(self, series: np.ndarray) -> str:
        """Calculate trend strength (R-squared)."""
        if len(series) < 3:
            return 'insufficient_data'

        x = np.arange(len(series))
        correlation_matrix = np.corrcoef(x, series)
        correlation = correlation_matrix[0, 1]
        r_squared = correlation ** 2

        if r_squared > 0.7:
            return 'strong'
        elif r_squared > 0.4:
            return 'moderate'
        else:
            return 'weak'

    def _identify_yield_patterns(self, df: pd.DataFrame) -> List[str]:
        """Identify patterns in yield data."""
        patterns = []

        # Check for weekly patterns
        if len(df) >= 14:
            df['day_of_week'] = pd.to_datetime(df['date']).dt.dayofweek
            weekly_cpo = df.groupby('day_of_week')['cpo_yield'].mean()
            weekly_pk = df.groupby('day_of_week')['pk_yield'].mean()

            cpo_std = weekly_cpo.std()
            pk_std = weekly_pk.std()

            if cpo_std > 0.01:
                patterns.append("CPO yield shows day-of-week variation")

            if pk_std > 0.005:
                patterns.append("PK yield shows day-of-week variation")

        return patterns

    def _analyze_yield_trends(self, df: pd.DataFrame) -> List[str]:
        """Analyze yield trends and generate insights."""
        insights = []

        # Overall trend analysis
        cpo_trend = self._calculate_trend_slope(df['cpo_yield'].values)
        pk_trend = self._calculate_trend_slope(df['pk_yield'].values)

        if cpo_trend > 0.0001:
            insights.append("CPO yield showing upward trend - extraction process improving")
        elif cpo_trend < -0.0001:
            insights.append("CPO yield declining - review extraction efficiency")

        if pk_trend > 0.00005:
            insights.append("PK yield improving - kernel separation process optimized")
        elif pk_trend < -0.00005:
            insights.append("PK yield declining - kernel recovery needs attention")

        # Correlation analysis
        correlation = np.corrcoef(df['cpo_yield'], df['pk_yield'])[0, 1]
        if correlation > 0.5:
            insights.append("Strong positive correlation between CPO and PK yields")
        elif correlation < -0.3:
            insights.append("Negative correlation between CPO and PK yields - investigate processing")

        return insights

    def _generate_yield_alerts(self, records: List[PlantationProduction]) -> List[Dict]:
        """Generate yield-related alerts."""
        alerts = []

        for record in records:
            estate = self.session.query(PlantationEstate).filter(
                PlantationEstate.id == record.estate_id
            ).first()

            estate_name = estate.estate_name if estate else f"Estate {record.estate_id}"

            # CPO yield alerts
            if record.cpo_yield and record.cpo_yield < self.yield_thresholds['cpo_critical']:
                alerts.append({
                    'type': 'critical',
                    'category': 'yield_performance',
                    'estate': estate_name,
                    'date': record.production_date.date().isoformat(),
                    'message': f'Critical CPO yield: {record.cpo_yield:.2%}',
                    'metric': 'CPO',
                    'value': record.cpo_yield,
                    'threshold': self.yield_thresholds['cpo_critical']
                })
            elif record.cpo_yield and record.cpo_yield < self.yield_thresholds['cpo_warning']:
                alerts.append({
                    'type': 'warning',
                    'category': 'yield_performance',
                    'estate': estate_name,
                    'date': record.production_date.date().isoformat(),
                    'message': f'Low CPO yield: {record.cpo_yield:.2%}',
                    'metric': 'CPO',
                    'value': record.cpo_yield,
                    'threshold': self.yield_thresholds['cpo_warning']
                })

            # PK yield alerts
            if record.pk_yield and record.pk_yield < self.yield_thresholds['pk_critical']:
                alerts.append({
                    'type': 'critical',
                    'category': 'yield_performance',
                    'estate': estate_name,
                    'date': record.production_date.date().isoformat(),
                    'message': f'Critical PK yield: {record.pk_yield:.2%}',
                    'metric': 'PK',
                    'value': record.pk_yield,
                    'threshold': self.yield_thresholds['pk_critical']
                })
            elif record.pk_yield and record.pk_yield < self.yield_thresholds['pk_warning']:
                alerts.append({
                    'type': 'warning',
                    'category': 'yield_performance',
                    'estate': estate_name,
                    'date': record.production_date.date().isoformat(),
                    'message': f'Low PK yield: {record.pk_yield:.2%}',
                    'metric': 'PK',
                    'value': record.pk_yield,
                    'threshold': self.yield_thresholds['pk_warning']
                })

        return alerts

    def _generate_yield_insights(self, records: List[PlantationProduction]) -> List[str]:
        """Generate yield insights."""
        insights = []

        cpo_yields = [r.cpo_yield for r in records if r.cpo_yield]
        pk_yields = [r.pk_yield for r in records if r.pk_yield]

        if cpo_yields:
            avg_cpo = np.mean(cpo_yields)
            if avg_cpo >= 0.20:
                insights.append(f"Excellent CPO extraction: {avg_cpo:.2%} average yield")
            elif avg_cpo < 0.16:
                insights.append(f"CPO yield below target: {avg_cpo:.2%} average")

        if pk_yields:
            avg_pk = np.mean(pk_yields)
            if avg_pk >= 0.05:
                insights.append(f"Outstanding PK recovery: {avg_pk:.2%} average yield")
            elif avg_pk < 0.04:
                insights.append(f"PK recovery needs improvement: {avg_pk:.2%} average")

        # Combined analysis
        if cpo_yields and pk_yields:
            avg_combined = np.mean(cpo_yields) + np.mean(pk_yields)
            if avg_combined >= 0.25:
                insights.append(f"Exceptional total oil yield: {avg_combined:.2%}")

        return insights

    def _generate_optimization_recommendations(self, cpo_yield: float, pk_yield: float) -> List[Dict]:
        """Generate yield optimization recommendations."""
        recommendations = []

        if cpo_yield < 0.18:
            recommendations.append({
                'priority': 'high',
                'category': 'extraction_optimization',
                'title': 'Improve CPO Extraction Rate',
                'description': 'CPO yield below target. Review sterilization process, digestion time, and clarification efficiency.',
                'potential_impact': '2-3% yield increase'
            })

        if pk_yield < 0.045:
            recommendations.append({
                'priority': 'medium',
                'category': 'kernel_recovery',
                'title': 'Enhance PK Recovery',
                'description': 'PK yield below target. Optimize kernel separation and improve nut cracking efficiency.',
                'potential_impact': '0.5-1% yield increase'
            })

        if cpo_yield + pk_yield < 0.22:
            recommendations.append({
                'priority': 'high',
                'category': 'process_optimization',
                'title': 'Overall Oil Recovery Enhancement',
                'description': 'Total oil yield below industry benchmark. Conduct comprehensive process audit.',
                'potential_impact': '3-5% yield increase'
            })

        return recommendations

    def _generate_trend_recommendations(self, cpo_trend: float, pk_trend: float,
                                      efficiency_trend: float) -> List[Dict]:
        """Generate trend-based recommendations."""
        recommendations = []

        if cpo_trend < -0.0001:
            recommendations.append({
                'priority': 'high',
                'category': 'trend_correction',
                'title': 'Address CPO Yield Decline',
                'description': 'CPO yield trending downward. Investigate equipment maintenance and process parameters.',
                'urgency': 'immediate'
            })

        if pk_trend < -0.00005:
            recommendations.append({
                'priority': 'medium',
                'category': 'trend_correction',
                'title': 'Reverse PK Yield Decline',
                'description': 'PK yield showing negative trend. Review kernel recovery equipment calibration.',
                'urgency': 'within_week'
            })

        return recommendations

    def _identify_best_performers(self, records: List[PlantationProduction]) -> List[Dict]:
        """Identify best performing records/estates."""
        # Sort by CPO yield
        sorted_records = sorted(records, key=lambda r: r.cpo_yield or 0, reverse=True)
        top_10_percent = int(len(sorted_records) * 0.1)

        best_performers = []
        for record in sorted_records[:top_10_percent]:
            estate = self.session.query(PlantationEstate).filter(
                PlantationEstate.id == record.estate_id
            ).first()

            best_performers.append({
                'date': record.production_date.date().isoformat(),
                'estate': estate.estate_name if estate else 'Unknown',
                'cpo_yield': record.cpo_yield,
                'pk_yield': record.pk_yield,
                'ffb_processed': record.ffb_process
            })

        return best_performers

    def _create_optimization_roadmap(self, scenarios: List[Dict]) -> List[Dict]:
        """Create implementation roadmap for optimization scenarios."""
        roadmap = []

        # Phase 1: Quick wins (0-30 days)
        roadmap.append({
            'phase': 1,
            'timeline': '0-30 days',
            'title': 'Process Calibration',
            'actions': [
                'Calibrate equipment parameters',
                'Review current operating procedures',
                'Train operators on best practices'
            ]
        })

        # Phase 2: Medium-term improvements (30-90 days)
        roadmap.append({
            'phase': 2,
            'timeline': '30-90 days',
            'title': 'Equipment Optimization',
            'actions': [
                'Implement yield optimization scenarios',
                'Upgrade extraction equipment if needed',
                'Establish continuous monitoring system'
            ]
        })

        # Phase 3: Long-term strategic improvements (90+ days)
        roadmap.append({
            'phase': 3,
            'timeline': '90+ days',
            'title': 'Strategic Enhancement',
            'actions': [
                'Implement advanced process control',
                'Consider technology upgrades',
                'Establish yield improvement culture'
            ]
        })

        return roadmap


def get_yield_optimization_agent(session: Session = None) -> YieldOptimizationAgent:
    """Factory function to get Yield Optimization Agent instance."""
    return YieldOptimizationAgent(session)


if __name__ == "__main__":
    # Test the Yield Optimization Agent
    agent = YieldOptimizationAgent()

    # Test yield performance summary
    print("Testing Yield Performance Summary...")
    end_date = datetime.now(timezone.utc)
    start_date = end_date - timedelta(days=30)
    summary = agent.get_yield_performance_summary(start_date, end_date)
    print(f"Summary Status: {summary.get('status')}")

    agent.session.close()
