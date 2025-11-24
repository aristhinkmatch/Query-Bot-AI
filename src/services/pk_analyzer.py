from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
from sqlalchemy.orm import Session
from sqlalchemy import func, and_, desc, asc
import pandas as pd
import numpy as np
import logging

from database import SessionLocal
from models.yield_efficiency import YieldEfficiency

logger = logging.getLogger(__name__)

class PKAnalyzer:
    """
    Service for analyzing PK (Palm Kernel) yield efficiency and extraction rates.

    Provides comprehensive analysis of PK production performance, trend identification,
    and optimization recommendations based on yield data.
    """

    def __init__(self, db: Optional[Session] = None):
        self.db = db or SessionLocal()

        # PK Yield Benchmarks (as per specification)
        self.benchmarks = {
            'excellent': 0.055,  # >5.5% is excellent
            'good': 0.05,        # 5-5.5% is good
            'average': 0.045,    # 4.5-5% is average
            'below_average': 0.04,  # 4-4.5% needs improvement
            'poor': 0.035        # <4% is poor
        }

        # Target range for optimal PK yield
        self.optimal_range = {
            'min': 0.04,   # 4% minimum
            'max': 0.06    # 6% maximum
        }

    def calculate_pk_yield(self, pk_produce: float, ffb_process: float) -> float:
        """
        Calculate PK yield: PK_Produce / FFB_Process ratio

        Args:
            pk_produce: Amount of PK produced (in kg)
            ffb_process: Amount of FFB processed (in kg)

        Returns:
            PK yield as decimal (e.g., 0.045 for 4.5%)
        """
        if ffb_process <= 0:
            return 0.0
        return round(pk_produce / ffb_process, 4)

    def get_pk_yield_stats(self, start_date: datetime, end_date: datetime,
                          estate_id: Optional[int] = None) -> Dict:
        """
        Get comprehensive PK yield statistics for a period.

        Args:
            start_date: Start date for analysis
            end_date: End date for analysis
            estate_id: Optional estate ID to filter by

        Returns:
            Dictionary with PK yield statistics
        """
        try:
            # Build query
            query = self.db.query(YieldEfficiency).filter(
                and_(
                    YieldEfficiency.production_date >= start_date,
                    YieldEfficiency.production_date <= end_date
                )
            )

            if estate_id:
                query = query.filter(YieldEfficiency.estate_id == estate_id)

            records = query.all()

            if not records:
                return {
                    'status': 'no_data',
                    'message': 'No PK yield data found for specified period'
                }

            # Calculate statistics
            pk_yields = [r.pk_yield for r in records if r.pk_yield is not None]

            if not pk_yields:
                return {
                    'status': 'no_yield_data',
                    'message': 'No valid PK yield values found'
                }

            # Basic statistics
            total_ffb = sum(r.ffb_process for r in records)
            total_pk = sum(r.pk_produce for r in records)
            avg_pk_yield = np.mean(pk_yields)
            median_pk_yield = np.median(pk_yields)
            std_pk_yield = np.std(pk_yields)
            min_pk_yield = np.min(pk_yields)
            max_pk_yield = np.max(pk_yields)

            # Calculate overall PK yield
            overall_yield = (total_pk / total_ffb) if total_ffb > 0 else 0.0

            # Performance distribution
            excellent_count = sum(1 for y in pk_yields if y >= self.benchmarks['excellent'])
            good_count = sum(1 for y in pk_yields if self.benchmarks['good'] <= y < self.benchmarks['excellent'])
            average_count = sum(1 for y in pk_yields if self.benchmarks['average'] <= y < self.benchmarks['good'])
            below_average_count = sum(1 for y in pk_yields if self.benchmarks['below_average'] <= y < self.benchmarks['average'])
            poor_count = sum(1 for y in pk_yields if y < self.benchmarks['below_average'])

            return {
                'period': {
                    'start_date': start_date.isoformat(),
                    'end_date': end_date.isoformat()
                },
                'statistics': {
                    'count': len(pk_yields),
                    'total_ffb_processed': total_ffb,
                    'total_pk_produced': total_pk,
                    'overall_yield': round(overall_yield, 4),
                    'average_yield': round(avg_pk_yield, 4),
                    'median_yield': round(median_pk_yield, 4),
                    'std_deviation': round(std_pk_yield, 4),
                    'min_yield': round(min_pk_yield, 4),
                    'max_yield': round(max_pk_yield, 4)
                },
                'performance_distribution': {
                    'excellent': {
                        'count': excellent_count,
                        'percentage': round((excellent_count / len(pk_yields)) * 100, 2),
                        'threshold': f">{self.benchmarks['excellent']:.2%}"
                    },
                    'good': {
                        'count': good_count,
                        'percentage': round((good_count / len(pk_yields)) * 100, 2),
                        'threshold': f"{self.benchmarks['good']:.2%}-{self.benchmarks['excellent']:.2%}"
                    },
                    'average': {
                        'count': average_count,
                        'percentage': round((average_count / len(pk_yields)) * 100, 2),
                        'threshold': f"{self.benchmarks['average']:.2%}-{self.benchmarks['good']:.2%}"
                    },
                    'below_average': {
                        'count': below_average_count,
                        'percentage': round((below_average_count / len(pk_yields)) * 100, 2),
                        'threshold': f"{self.benchmarks['below_average']:.2%}-{self.benchmarks['average']:.2%}"
                    },
                    'poor': {
                        'count': poor_count,
                        'percentage': round((poor_count / len(pk_yields)) * 100, 2),
                        'threshold': f"<{self.benchmarks['below_average']:.2%}"
                    }
                },
                'benchmark_comparison': {
                    'excellent_rate': round((excellent_count / len(pk_yields)) * 100, 2),
                    'target_achievement': 'above_target' if avg_pk_yield >= self.optimal_range['min'] else 'below_target',
                    'yield_status': self._get_yield_status(avg_pk_yield)
                }
            }

        except Exception as e:
            logger.error(f"Error calculating PK yield stats: {e}")
            return {'status': 'error', 'message': str(e)}

    def get_pk_trend(self, days: int = 30, estate_id: Optional[int] = None) -> Dict:
        """
        Get PK yield trend over a period of days.

        Args:
            days: Number of days to analyze (default: 30)
            estate_id: Optional estate ID to filter by

        Returns:
            Dictionary with trend data
        """
        try:
            end_date = datetime.now()
            start_date = end_date - timedelta(days=days)

            # Build query for daily data
            query = self.db.query(
                YieldEfficiency.production_date,
                func.avg(YieldEfficiency.pk_yield).label('avg_pk_yield'),
                func.sum(YieldEfficiency.ffb_process).label('total_ffb'),
                func.sum(YieldEfficiency.pk_produce).label('total_pk'),
                func.count(YieldEfficiency.id).label('record_count')
            ).filter(
                and_(
                    YieldEfficiency.production_date >= start_date,
                    YieldEfficiency.production_date <= end_date,
                    YieldEfficiency.pk_yield.isnot(None)
                )
            )

            if estate_id:
                query = query.filter(YieldEfficiency.estate_id == estate_id)

            query = query.group_by(YieldEfficiency.production_date).order_by(asc(YieldEfficiency.production_date))

            results = query.all()

            if not results:
                return {
                    'status': 'no_data',
                    'message': f'No PK yield data found for last {days} days'
                }

            # Process data
            dates = [r.production_date.date() for r in results]
            avg_yields = [r.avg_pk_yield or 0 for r in results]
            total_ffb = [r.total_ffb or 0 for r in results]
            total_pk = [r.total_pk or 0 for r in results]

            # Calculate 7-day moving average
            df = pd.DataFrame({
                'date': dates,
                'avg_yield': avg_yields,
                'total_ffb': total_ffb,
                'total_pk': total_pk
            })
            df['pk_yield_ma7'] = df['avg_yield'].rolling(window=7, min_periods=1).mean()

            # Calculate trend
            if len(df) >= 2:
                x = np.arange(len(df))
                y = df['avg_yield'].values
                trend_slope = np.polyfit(x, y, 1)[0]
                trend_direction = 'improving' if trend_slope > 0.0005 else 'declining' if trend_slope < -0.0005 else 'stable'
            else:
                trend_slope = 0
                trend_direction = 'insufficient_data'

            # Calculate summary statistics
            avg_yield = df['avg_yield'].mean()
            min_yield = df['avg_yield'].min()
            max_yield = df['avg_yield'].max()

            return {
                'period': {
                    'start_date': start_date.date().isoformat(),
                    'end_date': end_date.date().isoformat(),
                    'days': days
                },
                'trend': {
                    'direction': trend_direction,
                    'slope': round(trend_slope, 6),
                    'strength': self._calculate_trend_strength(df['avg_yield'].values)
                },
                'statistics': {
                    'average_yield': round(avg_yield, 4),
                    'min_yield': round(min_yield, 4),
                    'max_yield': round(max_yield, 4),
                    'yield_range': round(max_yield - min_yield, 4),
                    'data_points': len(df)
                },
                'daily_data': [
                    {
                        'date': row['date'].isoformat(),
                        'pk_yield': round(row['avg_yield'], 4),
                        'pk_yield_ma7': round(row['pk_yield_ma7'], 4),
                        'total_ffb': row['total_ffb'],
                        'total_pk': row['total_pk']
                    }
                    for _, row in df.iterrows()
                ],
                'insights': self._generate_pk_insights(df, trend_direction)
            }

        except Exception as e:
            logger.error(f"Error getting PK trend: {e}")
            return {'status': 'error', 'message': str(e)}

    def analyze_pk_variations(self, start_date: datetime, end_date: datetime,
                             estate_id: Optional[int] = None) -> Dict:
        """
        Analyze factors causing PK yield variations.

        Args:
            start_date: Start date for analysis
            end_date: End date for analysis
            estate_id: Optional estate ID to filter by

        Returns:
            Dictionary with variation analysis
        """
        try:
            query = self.db.query(YieldEfficiency).filter(
                and_(
                    YieldEfficiency.production_date >= start_date,
                    YieldEfficiency.production_date <= end_date,
                    YieldEfficiency.pk_yield.isnot(None)
                )
            )

            if estate_id:
                query = query.filter(YieldEfficiency.estate_id == estate_id)

            records = query.all()

            if not records:
                return {'status': 'no_data', 'message': 'No data for variation analysis'}

            # Analyze by processing delay
            delays = [(r.processing_delay_hours or 0, r.pk_yield) for r in records
                     if r.processing_delay_hours is not None]

            if delays:
                df_delays = pd.DataFrame(delays, columns=['delay', 'pk_yield'])
                delay_correlation = df_delays.corr().iloc[0, 1]
            else:
                delay_correlation = None

            # Analyze by moisture content
            moistures = [(r.moisture_content or 0, r.pk_yield) for r in records
                        if r.moisture_content is not None]

            if moistures:
                df_moisture = pd.DataFrame(moistures, columns=['moisture', 'pk_yield'])
                moisture_correlation = df_moisture.corr().iloc[0, 1]
            else:
                moisture_correlation = None

            # Analyze by fruit ripeness
            ripeness_analysis = {}
            for record in records:
                if record.ripeness_level:
                    ripeness = record.ripeness_level.lower()
                    if ripeness not in ripeness_analysis:
                        ripeness_analysis[ripeness] = []
                    ripeness_analysis[ripeness].append(record.pk_yield)

            ripeness_stats = {}
            for ripeness, yields in ripeness_analysis.items():
                ripeness_stats[ripeness] = {
                    'count': len(yields),
                    'avg_yield': round(np.mean(yields), 4),
                    'min_yield': round(min(yields), 4),
                    'max_yield': round(max(yields), 4)
                }

            # Generate recommendations
            recommendations = self._generate_pk_recommendations(
                delay_correlation, moisture_correlation, ripeness_stats
            )

            return {
                'period': {
                    'start_date': start_date.isoformat(),
                    'end_date': end_date.isoformat()
                },
                'variation_factors': {
                    'processing_delay': {
                        'correlation': round(delay_correlation, 4) if delay_correlation is not None else None,
                        'impact': 'negative' if delay_correlation and delay_correlation < -0.2 else 'low'
                    },
                    'moisture_content': {
                        'correlation': round(moisture_correlation, 4) if moisture_correlation is not None else None,
                        'impact': 'negative' if moisture_correlation and moisture_correlation < -0.2 else 'low'
                    },
                    'ripeness_level': ripeness_stats
                },
                'recommendations': recommendations,
                'summary': {
                    'total_records': len(records),
                    'avg_pk_yield': round(np.mean([r.pk_yield for r in records]), 4),
                    'yield_variance': round(np.std([r.pk_yield for r in records]), 4)
                }
            }

        except Exception as e:
            logger.error(f"Error analyzing PK variations: {e}")
            return {'status': 'error', 'message': str(e)}

    def get_pk_optimization_potential(self, target_improvement: float = 0.005) -> Dict:
        """
        Calculate potential PK yield improvements.

        Args:
            target_improvement: Target improvement in yield (default: 0.5% or 0.005)

        Returns:
            Dictionary with optimization potential analysis
        """
        try:
            # Get recent data (last 30 days)
            end_date = datetime.now()
            start_date = end_date - timedelta(days=30)

            records = self.db.query(YieldEfficiency).filter(
                and_(
                    YieldEfficiency.production_date >= start_date,
                    YieldEfficiency.pk_yield.isnot(None)
                )
            ).all()

            if not records:
                return {'status': 'no_data', 'message': 'No recent data available'}

            # Calculate current performance
            current_yields = [r.pk_yield for r in records]
            current_avg_yield = np.mean(current_yields)
            total_ffb = sum(r.ffb_process for r in records)

            # Calculate potential
            improved_yield = current_avg_yield * (1 + target_improvement)
            additional_pk = (improved_yield - current_avg_yield) * total_ffb

            # Calculate financial impact (assuming PK price)
            pk_price_per_kg = 5000  # Assume 5000 IDR per kg (example price)
            financial_impact = additional_pk * pk_price_per_kg

            # Identify areas for improvement
            low_yield_records = [r for r in records if r.pk_yield < self.optimal_range['min']]
            improvement_potential = len(low_yield_records) / len(records) * 100

            return {
                'current_performance': {
                    'average_pk_yield': round(current_avg_yield, 4),
                    'total_ffb_processed': total_ffb,
                    'records_analyzed': len(records)
                },
                'optimization_target': {
                    'target_improvement': f"{target_improvement * 100}%",
                    'target_yield': round(improved_yield, 4),
                    'yield_gap': round(improved_yield - current_avg_yield, 4)
                },
                'potential_impact': {
                    'additional_pk_production': round(additional_pk, 2),
                    'estimated_value_idr': round(financial_impact, 2),
                    'improvement_opportunity': f"{improvement_potential:.1f}% of records below optimal"
                },
                'focus_areas': {
                    'low_yield_records': len(low_yield_records),
                    'records_below_optimal': f"{improvement_potential:.1f}%",
                    'priority': 'high' if improvement_potential > 30 else 'medium' if improvement_potential > 15 else 'low'
                },
                'recommendations': [
                    f"Focus on records with PK yield < {self.optimal_range['min']:.2%}",
                    "Optimize kernel extraction process",
                    "Review fruit ripeness at harvest",
                    f"Target: Increase average yield from {current_avg_yield:.2%} to {improved_yield:.2%}",
                    f"Potential additional PK: {additional_pk:.0f} kg"
                ]
            }

        except Exception as e:
            logger.error(f"Error calculating PK optimization potential: {e}")
            return {'status': 'error', 'message': str(e)}

    def get_pk_alerts(self, threshold_days: int = 7) -> List[Dict]:
        """
        Get alerts for PK yield performance.

        Args:
            threshold_days: Number of days to look back for alerts

        Returns:
            List of alert dictionaries
        """
        try:
            end_date = datetime.now()
            start_date = end_date - timedelta(days=threshold_days)

            alerts = []

            # Get recent records with low PK yield
            records = self.db.query(YieldEfficiency).filter(
                and_(
                    YieldEfficiency.production_date >= start_date,
                    YieldEfficiency.pk_yield < self.benchmarks['below_average']
                )
            ).order_by(desc(YieldEfficiency.production_date)).all()

            for record in records:
                severity = "critical" if record.pk_yield < self.benchmarks['below_average'] - 0.005 else "warning"

                alert = {
                    'type': 'low_pk_yield',
                    'severity': severity,
                    'date': record.production_date.isoformat(),
                    'estate_id': record.estate_id,
                    'pk_yield': record.pk_yield,
                    'threshold': self.benchmarks['below_average'],
                    'message': f"PK yield {record.pk_yield:.2%} below {self.benchmarks['below_average']:.2%} threshold",
                    'potential_causes': []
                }

                # Add potential causes
                if record.processing_delay_hours and record.processing_delay_hours > 8:
                    alert['potential_causes'].append(f"High processing delay: {record.processing_delay_hours:.1f}h")

                if record.ripeness_level:
                    alert['potential_causes'].append(f"Ripeness level: {record.ripeness_level}")

                alerts.append(alert)

            return alerts

        except Exception as e:
            logger.error(f"Error getting PK alerts: {e}")
            return []

    def _get_yield_status(self, yield_value: float) -> str:
        """Get yield status based on benchmarks."""
        if yield_value >= self.benchmarks['excellent']:
            return "excellent"
        elif yield_value >= self.benchmarks['good']:
            return "good"
        elif yield_value >= self.benchmarks['average']:
            return "average"
        elif yield_value >= self.benchmarks['below_average']:
            return "below_average"
        else:
            return "poor"

    def _calculate_trend_strength(self, yields: np.ndarray) -> str:
        """Calculate trend strength based on R-squared."""
        if len(yields) < 2:
            return "insufficient_data"

        x = np.arange(len(yields))
        slope, intercept = np.polyfit(x, yields, 1)
        y_pred = slope * x + intercept
        ss_res = np.sum((yields - y_pred) ** 2)
        ss_tot = np.sum((yields - np.mean(yields)) ** 2)
        r_squared = 1 - (ss_res / ss_tot) if ss_tot > 0 else 0

        if r_squared > 0.7:
            return "strong"
        elif r_squared > 0.4:
            return "moderate"
        else:
            return "weak"

    def _generate_pk_insights(self, df: pd.DataFrame, trend_direction: str) -> List[str]:
        """Generate insights from PK trend data."""
        insights = []

        avg_yield = df['avg_yield'].mean()

        if avg_yield < self.optimal_range['min']:
            insights.append(f"Average PK yield ({avg_yield:.2%}) below optimal range ({self.optimal_range['min']:.2%}-{self.optimal_range['max']:.2%})")
        elif avg_yield > self.optimal_range['max']:
            insights.append(f"Average PK yield ({avg_yield:.2%}) above optimal range - verify quality")

        if trend_direction == 'improving':
            insights.append("PK yield trend is improving over time")
        elif trend_direction == 'declining':
            insights.append("PK yield trend is declining - requires attention")

        # Check for high variance
        if df['avg_yield'].std() > 0.005:
            insights.append("High yield variance detected - investigate kernel extraction process")

        return insights

    def _generate_pk_recommendations(self, delay_corr: Optional[float], moisture_corr: Optional[float],
                                    ripeness_stats: Dict) -> List[str]:
        """Generate recommendations based on correlation analysis."""
        recommendations = []

        if delay_corr and delay_corr < -0.2:
            recommendations.append("Reduce processing delays to improve PK yield")

        if moisture_corr and moisture_corr < -0.2:
            recommendations.append("Control moisture content for better kernel recovery")

        # Analyze ripeness impact
        if ripeness_stats:
            best_ripeness = max(ripeness_stats.items(), key=lambda x: x[1]['avg_yield'])
            worst_ripeness = min(ripeness_stats.items(), key=lambda x: x[1]['avg_yield'])

            if best_ripeness[1]['avg_yield'] - worst_ripeness[1]['avg_yield'] > 0.01:
                recommendations.append(
                    f"Harvest at optimal ripeness: {best_ripeness[0]} shows best yield ({best_ripeness[1]['avg_yield']:.2%})"
                )

        if not recommendations:
            recommendations.append("Maintain current practices - no strong correlations identified")
            recommendations.append("Continue monitoring for emerging patterns")

        return recommendations
