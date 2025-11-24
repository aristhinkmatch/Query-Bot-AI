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

class CPOAnalyzer:
    """
    Service for analyzing CPO (Crude Palm Oil) yield efficiency and extraction rates.

    Provides comprehensive analysis of CPO production performance, trend identification,
    and optimization recommendations based on yield data.
    """

    def __init__(self, db: Optional[Session] = None):
        self.db = db or SessionLocal()

        # CPO Yield Benchmarks (as per specification)
        self.benchmarks = {
            'excellent': 0.22,  # >22% is excellent
            'good': 0.20,       # 20-22% is good
            'average': 0.18,    # 18-20% is average
            'below_average': 0.16,  # 16-18% needs improvement
            'poor': 0.14        # <16% is poor
        }

        # Target range for optimal CPO yield
        self.optimal_range = {
            'min': 0.18,  # 18% minimum
            'max': 0.23   # 23% maximum
        }

    def calculate_cpo_yield(self, cpo_produce: float, ffb_process: float) -> float:
        """
        Calculate CPO yield: CPO_Produce / FFB_Process ratio

        Args:
            cpo_produce: Amount of CPO produced (in kg)
            ffb_process: Amount of FFB processed (in kg)

        Returns:
            CPO yield as decimal (e.g., 0.20 for 20%)
        """
        if ffb_process <= 0:
            return 0.0
        return round(cpo_produce / ffb_process, 4)

    def get_cpo_yield_stats(self, start_date: datetime, end_date: datetime,
                           estate_id: Optional[int] = None) -> Dict:
        """
        Get comprehensive CPO yield statistics for a period.

        Args:
            start_date: Start date for analysis
            end_date: End date for analysis
            estate_id: Optional estate ID to filter by

        Returns:
            Dictionary with CPO yield statistics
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
                    'message': 'No CPO yield data found for specified period'
                }

            # Calculate statistics
            cpo_yields = [r.cpo_yield for r in records if r.cpo_yield is not None]

            if not cpo_yields:
                return {
                    'status': 'no_yield_data',
                    'message': 'No valid CPO yield values found'
                }

            # Basic statistics
            total_ffb = sum(r.ffb_process for r in records)
            total_cpo = sum(r.cpo_produce for r in records)
            avg_cpo_yield = np.mean(cpo_yields)
            median_cpo_yield = np.median(cpo_yields)
            std_cpo_yield = np.std(cpo_yields)
            min_cpo_yield = np.min(cpo_yields)
            max_cpo_yield = np.max(cpo_yields)

            # Calculate overall CPO yield
            overall_yield = (total_cpo / total_ffb) if total_ffb > 0 else 0.0

            # Performance distribution
            excellent_count = sum(1 for y in cpo_yields if y >= self.benchmarks['excellent'])
            good_count = sum(1 for y in cpo_yields if self.benchmarks['good'] <= y < self.benchmarks['excellent'])
            average_count = sum(1 for y in cpo_yields if self.benchmarks['average'] <= y < self.benchmarks['good'])
            below_average_count = sum(1 for y in cpo_yields if self.benchmarks['below_average'] <= y < self.benchmarks['average'])
            poor_count = sum(1 for y in cpo_yields if y < self.benchmarks['below_average'])

            return {
                'period': {
                    'start_date': start_date.isoformat(),
                    'end_date': end_date.isoformat()
                },
                'statistics': {
                    'count': len(cpo_yields),
                    'total_ffb_processed': total_ffb,
                    'total_cpo_produced': total_cpo,
                    'overall_yield': round(overall_yield, 4),
                    'average_yield': round(avg_cpo_yield, 4),
                    'median_yield': round(median_cpo_yield, 4),
                    'std_deviation': round(std_cpo_yield, 4),
                    'min_yield': round(min_cpo_yield, 4),
                    'max_yield': round(max_cpo_yield, 4)
                },
                'performance_distribution': {
                    'excellent': {
                        'count': excellent_count,
                        'percentage': round((excellent_count / len(cpo_yields)) * 100, 2),
                        'threshold': f">{self.benchmarks['excellent']:.1%}"
                    },
                    'good': {
                        'count': good_count,
                        'percentage': round((good_count / len(cpo_yields)) * 100, 2),
                        'threshold': f"{self.benchmarks['good']:.1%}-{self.benchmarks['excellent']:.1%}"
                    },
                    'average': {
                        'count': average_count,
                        'percentage': round((average_count / len(cpo_yields)) * 100, 2),
                        'threshold': f"{self.benchmarks['average']:.1%}-{self.benchmarks['good']:.1%}"
                    },
                    'below_average': {
                        'count': below_average_count,
                        'percentage': round((below_average_count / len(cpo_yields)) * 100, 2),
                        'threshold': f"{self.benchmarks['below_average']:.1%}-{self.benchmarks['average']:.1%}"
                    },
                    'poor': {
                        'count': poor_count,
                        'percentage': round((poor_count / len(cpo_yields)) * 100, 2),
                        'threshold': f"<{self.benchmarks['below_average']:.1%}"
                    }
                },
                'benchmark_comparison': {
                    'excellent_rate': round((excellent_count / len(cpo_yields)) * 100, 2),
                    'target_achievement': 'above_target' if avg_cpo_yield >= self.optimal_range['min'] else 'below_target',
                    'yield_status': self._get_yield_status(avg_cpo_yield)
                }
            }

        except Exception as e:
            logger.error(f"Error calculating CPO yield stats: {e}")
            return {'status': 'error', 'message': str(e)}

    def get_cpo_trend(self, days: int = 30, estate_id: Optional[int] = None) -> Dict:
        """
        Get CPO yield trend over a period of days.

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
                func.avg(YieldEfficiency.cpo_yield).label('avg_cpo_yield'),
                func.sum(YieldEfficiency.ffb_process).label('total_ffb'),
                func.sum(YieldEfficiency.cpo_produce).label('total_cpo'),
                func.count(YieldEfficiency.id).label('record_count')
            ).filter(
                and_(
                    YieldEfficiency.production_date >= start_date,
                    YieldEfficiency.production_date <= end_date,
                    YieldEfficiency.cpo_yield.isnot(None)
                )
            )

            if estate_id:
                query = query.filter(YieldEfficiency.estate_id == estate_id)

            query = query.group_by(YieldEfficiency.production_date).order_by(asc(YieldEfficiency.production_date))

            results = query.all()

            if not results:
                return {
                    'status': 'no_data',
                    'message': f'No CPO yield data found for last {days} days'
                }

            # Process data
            dates = [r.production_date.date() for r in results]
            avg_yields = [r.avg_cpo_yield or 0 for r in results]
            total_ffb = [r.total_ffb or 0 for r in results]
            total_cpo = [r.total_cpo or 0 for r in results]

            # Calculate 7-day moving average
            df = pd.DataFrame({
                'date': dates,
                'avg_yield': avg_yields,
                'total_ffb': total_ffb,
                'total_cpo': total_cpo
            })
            df['cpo_yield_ma7'] = df['avg_yield'].rolling(window=7, min_periods=1).mean()

            # Calculate trend
            if len(df) >= 2:
                x = np.arange(len(df))
                y = df['avg_yield'].values
                trend_slope = np.polyfit(x, y, 1)[0]
                trend_direction = 'improving' if trend_slope > 0.001 else 'declining' if trend_slope < -0.001 else 'stable'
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
                        'cpo_yield': round(row['avg_yield'], 4),
                        'cpo_yield_ma7': round(row['cpo_yield_ma7'], 4),
                        'total_ffb': row['total_ffb'],
                        'total_cpo': row['total_cpo']
                    }
                    for _, row in df.iterrows()
                ],
                'insights': self._generate_cpo_insights(df, trend_direction)
            }

        except Exception as e:
            logger.error(f"Error getting CPO trend: {e}")
            return {'status': 'error', 'message': str(e)}

    def analyze_cpo_variations(self, start_date: datetime, end_date: datetime,
                              estate_id: Optional[int] = None) -> Dict:
        """
        Analyze factors causing CPO yield variations.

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
                    YieldEfficiency.cpo_yield.isnot(None)
                )
            )

            if estate_id:
                query = query.filter(YieldEfficiency.estate_id == estate_id)

            records = query.all()

            if not records:
                return {'status': 'no_data', 'message': 'No data for variation analysis'}

            # Analyze by processing delay
            delays = [(r.processing_delay_hours or 0, r.cpo_yield) for r in records
                     if r.processing_delay_hours is not None]

            if delays:
                df_delays = pd.DataFrame(delays, columns=['delay', 'cpo_yield'])
                delay_correlation = df_delays.corr().iloc[0, 1]
            else:
                delay_correlation = None

            # Analyze by disease factor
            diseases = [(r.disease_factor or 0, r.cpo_yield) for r in records
                       if r.disease_factor is not None]

            if diseases:
                df_diseases = pd.DataFrame(diseases, columns=['disease', 'cpo_yield'])
                disease_correlation = df_diseases.corr().iloc[0, 1]
            else:
                disease_correlation = None

            # Analyze by TBS source
            source_analysis = []
            for record in records:
                if record.tbs_receive > 0:
                    home_pct = (record.tbs_home_ground / record.tbs_receive) * 100 if record.tbs_home_ground else 0
                    third_party_pct = (record.tbs_third_party / record.tbs_receive) * 100 if record.tbs_third_party else 0

                    source_analysis.append({
                        'cpo_yield': record.cpo_yield,
                        'home_ground_pct': home_pct,
                        'third_party_pct': third_party_pct
                    })

            if source_analysis:
                df_source = pd.DataFrame(source_analysis)
                home_correlation = df_source.corr().loc['cpo_yield', 'home_ground_pct'] if len(df_source) > 1 else 0
                third_party_correlation = df_source.corr().loc['cpo_yield', 'third_party_pct'] if len(df_source) > 1 else 0
            else:
                home_correlation = 0
                third_party_correlation = 0

            # Generate recommendations
            recommendations = self._generate_cpo_recommendations(
                delay_correlation, disease_correlation,
                home_correlation, third_party_correlation
            )

            return {
                'period': {
                    'start_date': start_date.isoformat(),
                    'end_date': end_date.isoformat()
                },
                'variation_factors': {
                    'processing_delay': {
                        'correlation': round(delay_correlation, 4) if delay_correlation is not None else None,
                        'impact': 'negative' if delay_correlation and delay_correlation < -0.3 else 'low'
                    },
                    'disease_factor': {
                        'correlation': round(disease_correlation, 4) if disease_correlation is not None else None,
                        'impact': 'negative' if disease_correlation and disease_correlation < -0.3 else 'low'
                    },
                    'tbs_source': {
                        'home_ground_correlation': round(home_correlation, 4),
                        'third_party_correlation': round(third_party_correlation, 4),
                        'insight': 'Home ground TBS shows positive correlation' if home_correlation > 0.2
                                  else 'Third-party TBS shows impact' if abs(third_party_correlation) > 0.2
                                  else 'No significant source correlation'
                    }
                },
                'recommendations': recommendations,
                'summary': {
                    'total_records': len(records),
                    'avg_cpo_yield': round(np.mean([r.cpo_yield for r in records]), 4),
                    'yield_variance': round(np.std([r.cpo_yield for r in records]), 4)
                }
            }

        except Exception as e:
            logger.error(f"Error analyzing CPO variations: {e}")
            return {'status': 'error', 'message': str(e)}

    def get_cpo_optimization_potential(self, target_improvement: float = 0.02) -> Dict:
        """
        Calculate potential CPO yield improvements.

        Args:
            target_improvement: Target improvement in yield (default: 2% or 0.02)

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
                    YieldEfficiency.cpo_yield.isnot(None)
                )
            ).all()

            if not records:
                return {'status': 'no_data', 'message': 'No recent data available'}

            # Calculate current performance
            current_yields = [r.cpo_yield for r in records]
            current_avg_yield = np.mean(current_yields)
            total_ffb = sum(r.ffb_process for r in records)

            # Calculate potential
            improved_yield = current_avg_yield * (1 + target_improvement)
            additional_cpo = (improved_yield - current_avg_yield) * total_ffb

            # Calculate financial impact (assuming CPO price)
            cpo_price_per_kg = 8000  # Assume 8000 IDR per kg (example price)
            financial_impact = additional_cpo * cpo_price_per_kg

            # Identify areas for improvement
            low_yield_records = [r for r in records if r.cpo_yield < self.optimal_range['min']]
            improvement_potential = len(low_yield_records) / len(records) * 100

            return {
                'current_performance': {
                    'average_cpo_yield': round(current_avg_yield, 4),
                    'total_ffb_processed': total_ffb,
                    'records_analyzed': len(records)
                },
                'optimization_target': {
                    'target_improvement': f"{target_improvement * 100}%",
                    'target_yield': round(improved_yield, 4),
                    'yield_gap': round(improved_yield - current_avg_yield, 4)
                },
                'potential_impact': {
                    'additional_cpo_production': round(additional_cpo, 2),
                    'estimated_value_idr': round(financial_impact, 2),
                    'improvement_opportunity': f"{improvement_potential:.1f}% of records below optimal"
                },
                'focus_areas': {
                    'low_yield_records': len(low_yield_records),
                    'records_below_optimal': f"{improvement_potential:.1f}%",
                    'priority': 'high' if improvement_potential > 30 else 'medium' if improvement_potential > 15 else 'low'
                },
                'recommendations': [
                    f"Focus on records with CPO yield < {self.optimal_range['min']:.1%}",
                    "Analyze processing delays for low-yield records",
                    "Review TBS quality from third-party suppliers",
                    f"Target: Increase average yield from {current_avg_yield:.2%} to {improved_yield:.2%}",
                    f"Potential additional CPO: {additional_cpo:.0f} kg"
                ]
            }

        except Exception as e:
            logger.error(f"Error calculating CPO optimization potential: {e}")
            return {'status': 'error', 'message': str(e)}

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

    def _generate_cpo_insights(self, df: pd.DataFrame, trend_direction: str) -> List[str]:
        """Generate insights from CPO trend data."""
        insights = []

        avg_yield = df['avg_yield'].mean()

        if avg_yield < self.optimal_range['min']:
            insights.append(f"Average CPO yield ({avg_yield:.2%}) below optimal range ({self.optimal_range['min']:.1%}-{self.optimal_range['max']:.1%})")
        elif avg_yield > self.optimal_range['max']:
            insights.append(f"Average CPO yield ({avg_yield:.2%}) above optimal range - verify quality")

        if trend_direction == 'improving':
            insights.append("CPO yield trend is improving over time")
        elif trend_direction == 'declining':
            insights.append("CPO yield trend is declining - requires attention")

        # Check for high variance
        if df['avg_yield'].std() > 0.02:
            insights.append("High yield variance detected - investigate root causes")

        return insights

    def _generate_cpo_recommendations(self, delay_corr: Optional[float], disease_corr: Optional[float],
                                     home_corr: float, third_party_corr: float) -> List[str]:
        """Generate recommendations based on correlation analysis."""
        recommendations = []

        if delay_corr and delay_corr < -0.3:
            recommendations.append("Reduce processing delays to improve CPO yield")

        if disease_corr and disease_corr < -0.3:
            recommendations.append("Implement disease control measures")

        if home_corr > 0.2:
            recommendations.append("Increase sourcing from home ground TBS (positive correlation)")

        if third_party_corr < -0.2:
            recommendations.append("Review third-party TBS quality and selection criteria")

        if not recommendations:
            recommendations.append("Maintain current practices - no strong correlations identified")
            recommendations.append("Continue monitoring for emerging patterns")

        return recommendations

    def get_cpo_alerts(self, threshold_days: int = 7) -> List[Dict]:
        """
        Get alerts for CPO yield performance.

        Args:
            threshold_days: Number of days to look back for alerts

        Returns:
            List of alert dictionaries
        """
        try:
            end_date = datetime.now()
            start_date = end_date - timedelta(days=threshold_days)

            alerts = []

            # Get recent records with low CPO yield
            records = self.db.query(YieldEfficiency).filter(
                and_(
                    YieldEfficiency.production_date >= start_date,
                    YieldEfficiency.cpo_yield < self.benchmarks['below_average']
                )
            ).order_by(desc(YieldEfficiency.production_date)).all()

            for record in records:
                severity = "critical" if record.cpo_yield < self.benchmarks['below_average'] - 0.02 else "warning"

                alert = {
                    'type': 'low_cpo_yield',
                    'severity': severity,
                    'date': record.production_date.isoformat(),
                    'estate_id': record.estate_id,
                    'cpo_yield': record.cpo_yield,
                    'threshold': self.benchmarks['below_average'],
                    'message': f"CPO yield {record.cpo_yield:.2%} below {self.benchmarks['below_average']:.1%} threshold",
                    'potential_causes': []
                }

                # Add potential causes
                if record.processing_delay_hours and record.processing_delay_hours > 8:
                    alert['potential_causes'].append(f"High processing delay: {record.processing_delay_hours:.1f}h")

                if record.disease_factor and record.disease_factor > 0.1:
                    alert['potential_causes'].append(f"High disease factor: {record.disease_factor:.1%}")

                alerts.append(alert)

            return alerts

        except Exception as e:
            logger.error(f"Error getting CPO alerts: {e}")
            return []
