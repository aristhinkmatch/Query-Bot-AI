from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
from sqlalchemy.orm import Session
from sqlalchemy import and_, desc
import logging

try:
    from ..database import SessionLocal
    from ..domain_models.tbs_production import TBSProduction
    from .budget_analyzer import BudgetAnalyzer
except ImportError:
    from database import SessionLocal
    from domain_models.tbs_production import TBSProduction
    from budget_analyzer import BudgetAnalyzer

logger = logging.getLogger(__name__)

class VarianceAnalyzer:
    """
    Service for detailed variance analysis and root cause identification.

    Analyzes budget variances, identifies patterns, and provides
    recommendations for corrective actions.
    """
    def __init__(self, db: Optional[Session] = None):
        self.db = db or SessionLocal()
        self.budget_analyzer = BudgetAnalyzer(self.db)
        self.variance_threshold = 10.0  # 10% threshold for significant variance

    def detect_variance_anomalies(self, threshold: float = 10.0) -> List[Dict]:
        """
        Detect significant budget variances that exceed threshold.

        Args:
            threshold: Percentage threshold for variance detection (default: 10%)

        Returns:
            List of detected variances
        """
        try:
            # Get last 60 days of data for context
            end_date = datetime.now()
            start_date = end_date - timedelta(days=60)

            records = self.db.query(TBSProduction).filter(
                and_(
                    TBSProduction.production_date >= start_date,
                    TBSProduction.production_date <= end_date
                )
            ).order_by(TBSProduction.production_date).all()

            if len(records) < 2:
                return []

            anomalies = []

            # Check each record for significant variance
            for record in records:
                # FFB Variance
                if record.ffb_budget > 0:
                    ffb_variance_pct = ((record.ffb_process - record.ffb_budget) / record.ffb_budget) * 100
                    if abs(ffb_variance_pct) >= threshold:
                        anomalies.append({
                            'date': record.production_date.isoformat(),
                            'company_code': record.company_code,
                            'metric': 'FFB',
                            'budget': record.ffb_budget,
                            'actual': record.ffb_process,
                            'variance_percentage': round(ffb_variance_pct, 2),
                            'type': 'over_budget' if ffb_variance_pct > 0 else 'under_budget',
                            'severity': 'critical' if abs(ffb_variance_pct) >= 20 else 'warning',
                            'root_cause': self._analyze_variance_cause(record, 'FFB', ffb_variance_pct)
                        })

                # CPO Variance
                if record.cpo_budget > 0:
                    cpo_variance_pct = ((record.cpo_produce - record.cpo_budget) / record.cpo_budget) * 100
                    if abs(cpo_variance_pct) >= threshold:
                        anomalies.append({
                            'date': record.production_date.isoformat(),
                            'company_code': record.company_code,
                            'metric': 'CPO',
                            'budget': record.cpo_budget,
                            'actual': record.cpo_produce,
                            'variance_percentage': round(cpo_variance_pct, 2),
                            'type': 'over_budget' if cpo_variance_pct > 0 else 'under_budget',
                            'severity': 'critical' if abs(cpo_variance_pct) >= 20 else 'warning',
                            'root_cause': self._analyze_variance_cause(record, 'CPO', cpo_variance_pct)
                        })

                # PK Variance
                if record.pk_budget > 0:
                    pk_variance_pct = ((record.pk_produce - record.pk_budget) / record.pk_budget) * 100
                    if abs(pk_variance_pct) >= threshold:
                        anomalies.append({
                            'date': record.production_date.isoformat(),
                            'company_code': record.company_code,
                            'metric': 'PK',
                            'budget': record.pk_budget,
                            'actual': record.pk_produce,
                            'variance_percentage': round(pk_variance_pct, 2),
                            'type': 'over_budget' if pk_variance_pct > 0 else 'under_budget',
                            'severity': 'critical' if abs(pk_variance_pct) >= 20 else 'warning',
                            'root_cause': self._analyze_variance_cause(record, 'PK', pk_variance_pct)
                        })

            # Sort by date (most recent first)
            anomalies.sort(key=lambda x: x['date'], reverse=True)

            return anomalies

        except Exception as e:
            logger.error(f"Error detecting variance anomalies: {e}")
            return []

    def analyze_variance_root_causes(self, start_date: datetime, end_date: datetime) -> Dict:
        """
        Analyze root causes of budget variances over a period.

        Args:
            start_date: Start date for analysis
            end_date: End date for analysis

        Returns:
            Dictionary with root cause analysis
        """
        try:
            records = self.db.query(TBSProduction).filter(
                and_(
                    TBSProduction.production_date >= start_date,
                    TBSProduction.production_date <= end_date
                )
            ).all()

            if not records:
                return {'error': f'No data available between {start_date.date()} and {end_date.date()}'}

            # Analyze patterns
            root_causes = {
                'over_budget_causes': [],
                'under_budget_causes': [],
                'recommendations': []
            }

            # Check for consistent over/under budget patterns
            over_budget_days = 0
            under_budget_days = 0
            high_variance_days = 0

            for record in records:
                # FFB Analysis
                if record.ffb_budget > 0:
                    variance_pct = ((record.ffb_process - record.ffb_budget) / record.ffb_budget) * 100

                    if variance_pct > 10:
                        over_budget_days += 1
                        if variance_pct > 20:
                            high_variance_days += 1
                    elif variance_pct < -10:
                        under_budget_days += 1

            # Generate root cause analysis
            total_days = len(records)
            over_budget_pct = (over_budget_days / total_days) * 100
            under_budget_pct = (under_budget_days / total_days) * 100

            if over_budget_pct > 30:
                root_causes['over_budget_causes'].append({
                    'issue': 'Frequent FFB over-budget',
                    'frequency': f'{over_budget_pct:.1f}% of days',
                    'likely_causes': [
                        'Higher than expected TBS quality leading to increased FFB yield',
                        'Budget estimates too conservative',
                        'Improved processing efficiency',
                        'Third-party TBS sourcing at higher rates'
                    ]
                })

            if under_budget_pct > 30:
                root_causes['under_budget_causes'].append({
                    'issue': 'Frequent FFB under-budget',
                    'frequency': f'{under_budget_pct:.1f}% of days',
                    'likely_causes': [
                        'Lower TBS quality or volume',
                        'Processing bottlenecks or equipment issues',
                        'Weather impacts on harvest',
                        'Budget targets set too aggressively'
                    ]
                })

            # Generate recommendations
            if over_budget_pct > 30:
                root_causes['recommendations'].append({
                    'priority': 'high',
                    'category': 'budget_planning',
                    'recommendation': 'Review and adjust FFB budget targets upward by 5-10%',
                    'rationale': 'Consistent over-budget performance indicates targets are conservative'
                })

            if under_budget_pct > 30:
                root_causes['recommendations'].append({
                    'priority': 'high',
                    'category': 'operations',
                    'recommendation': 'Investigate processing bottlenecks and TBS supply constraints',
                    'rationale': 'Consistent under-budget performance requires operational review'
                })

            if high_variance_days > (total_days * 0.2):
                root_causes['recommendations'].append({
                    'priority': 'medium',
                    'category': 'forecasting',
                    'recommendation': 'Implement more frequent budget reviews (weekly vs monthly)',
                    'rationale': f'High variance observed in {high_variance_days} out of {total_days} days'
                })

            return {
                'period': {
                    'start_date': start_date.isoformat(),
                    'end_date': end_date.isoformat(),
                    'total_days': total_days
                },
                'variance_patterns': {
                    'over_budget_days': over_budget_days,
                    'under_budget_days': under_budget_days,
                    'high_variance_days': high_variance_days,
                    'over_budget_percentage': round(over_budget_pct, 2),
                    'under_budget_percentage': round(under_budget_pct, 2)
                },
                'root_causes': root_causes
            }

        except Exception as e:
            logger.error(f"Error analyzing variance root causes: {e}")
            return {'error': str(e)}

    def get_variance_trends(self, days: int = 30) -> Dict:
        """
        Analyze variance trends over time.

        Args:
            days: Number of days to analyze

        Returns:
            Dictionary with variance trend data
        """
        try:
            end_date = datetime.now()
            start_date = end_date - timedelta(days=days)

            records = self.db.query(TBSProduction).filter(
                and_(
                    TBSProduction.production_date >= start_date,
                    TBSProduction.production_date <= end_date
                )
            ).order_by(TBSProduction.production_date).all()

            if not records:
                return {'error': f'No data available for the last {days} days'}

            # Calculate daily variances
            daily_variances = []
            for record in records:
                ffb_variance_pct = 0
                cpo_variance_pct = 0
                pk_variance_pct = 0

                if record.ffb_budget > 0:
                    ffb_variance_pct = ((record.ffb_process - record.ffb_budget) / record.ffb_budget) * 100

                if record.cpo_budget > 0:
                    cpo_variance_pct = ((record.cpo_produce - record.cpo_budget) / record.cpo_budget) * 100

                if record.pk_budget > 0:
                    pk_variance_pct = ((record.pk_produce - record.pk_budget) / record.pk_budget) * 100

                daily_variances.append({
                    'date': record.production_date.isoformat(),
                    'ffb_variance_pct': round(ffb_variance_pct, 2),
                    'cpo_variance_pct': round(cpo_variance_pct, 2),
                    'pk_variance_pct': round(pk_variance_pct, 2)
                })

            # Calculate trend metrics
            ffb_variances = [v['ffb_variance_pct'] for v in daily_variances]
            cpo_variances = [v['cpo_variance_pct'] for v in daily_variances]
            pk_variances = [v['pk_variance_pct'] for v in daily_variances]

            # Calculate average variances
            avg_ffb_variance = sum(ffb_variances) / len(ffb_variances) if ffb_variances else 0
            avg_cpo_variance = sum(cpo_variances) / len(cpo_variances) if cpo_variances else 0
            avg_pk_variance = sum(pk_variances) / len(pk_variances) if pk_variances else 0

            # Determine overall trend
            def calculate_trend(values: List[float]) -> str:
                if len(values) < 2:
                    return 'insufficient_data'

                # Simple linear trend calculation
                n = len(values)
                sum_x = sum(range(n))
                sum_y = sum(values)
                sum_xy = sum(i * values[i] for i in range(n))
                sum_x2 = sum(i * i for i in range(n))

                slope = (n * sum_xy - sum_x * sum_y) / (n * sum_x2 - sum_x * sum_x) if (n * sum_x2 - sum_x * sum_x) != 0 else 0

                if slope > 0.5:
                    return 'worsening'  # Variance increasing (getting worse)
                elif slope < -0.5:
                    return 'improving'  # Variance decreasing (getting better)
                else:
                    return 'stable'

            return {
                'period': f'{days} days',
                'start_date': start_date.isoformat(),
                'end_date': end_date.isoformat(),
                'average_variances': {
                    'ffb': round(avg_ffb_variance, 2),
                    'cpo': round(avg_cpo_variance, 2),
                    'pk': round(avg_pk_variance, 2)
                },
                'trends': {
                    'ffb': calculate_trend(ffb_variances),
                    'cpo': calculate_trend(cpo_variances),
                    'pk': calculate_trend(pk_variances)
                },
                'daily_variances': daily_variances
            }

        except Exception as e:
            logger.error(f"Error getting variance trends: {e}")
            return {'error': str(e)}

    def _analyze_variance_cause(self, record: TBSProduction, metric: str, variance_pct: float) -> List[str]:
        """
        Analyze potential root causes of variance.

        Args:
            record: TBS production record
            metric: Metric name (FFB, CPO, PK)
            variance_pct: Variance percentage

        Returns:
            List of potential root causes
        """
        causes = []

        # TBS supply related
        if metric == 'FFB':
            if record.tbs_receive < record.ffb_budget * 0.9:
                causes.append('Lower TBS supply than expected')

            if variance_pct > 0:
                if record.tbs_third_party > (record.tbs_receive * 0.3):
                    causes.append('Higher third-party TBS sourcing costs')
                causes.append('Improved processing efficiency')
            else:
                causes.append('Potential processing bottlenecks')

        elif metric == 'CPO':
            if variance_pct > 0:
                causes.append('Higher CPO extraction rate')
                causes.append('Better FFB quality')
            else:
                causes.append('Lower CPO extraction rate')
                causes.append('Quality issues with FFB input')

        elif metric == 'PK':
            if variance_pct > 0:
                causes.append('Higher PK extraction rate')
            else:
                causes.append('Lower PK extraction rate')
                causes.append('Processing optimization needed')

        return causes

    def get_budget_alerts(self, threshold: float = 10.0) -> Dict:
        """
        Get budget variance alerts that require attention.

        Args:
            threshold: Variance threshold for alerts

        Returns:
            Dictionary with active alerts
        """
        try:
            anomalies = self.detect_variance_anomalies(threshold=threshold)

            # Group by severity
            critical_alerts = [a for a in anomalies if a['severity'] == 'critical']
            warning_alerts = [a for a in anomalies if a['severity'] == 'warning']

            return {
                'timestamp': datetime.now().isoformat(),
                'total_alerts': len(anomalies),
                'critical_alerts': {
                    'count': len(critical_alerts),
                    'alerts': critical_alerts[:5]  # Show top 5
                },
                'warning_alerts': {
                    'count': len(warning_alerts),
                    'alerts': warning_alerts[:5]  # Show top 5
                },
                'summary': {
                    'status': 'critical' if len(critical_alerts) > 0 else 'warning' if len(warning_alerts) > 0 else 'ok',
                    'top_variance_metric': max(anomalies, key=lambda x: abs(x['variance_percentage']))['metric'] if anomalies else None
                }
            }

        except Exception as e:
            logger.error(f"Error getting budget alerts: {e}")
            return {'error': str(e)}

    def close(self):
        """Close database connection"""
        if self.db:
            self.db.close()
