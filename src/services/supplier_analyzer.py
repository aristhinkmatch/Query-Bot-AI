"""
Supplier Analyzer Service - Task 4
Palm Plantation Intelligence System

This service provides comprehensive analysis of third-party supplier performance,
quality metrics, delivery reliability, and comparative analysis for TBS procurement.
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

class SupplierAnalyzer:
    """
    Service for analyzing third-party supplier performance and TBS sourcing.

    Provides comprehensive analysis of supplier quality, reliability, delivery
    performance, and comparative metrics to optimize procurement decisions.
    """

    def __init__(self, db: Optional[Session] = None):
        self.db = db or SessionLocal()

        # Performance thresholds
        self.performance_thresholds = {
            'excellent': 90,   # 90+ score
            'good': 80,        # 80-89 score
            'average': 65,     # 65-79 score
            'poor': 50,        # 50-64 score
            'critical': 0      # <50 score
        }

        # Risk thresholds
        self.risk_thresholds = {
            'low': 0.10,       # <10% dependency
            'medium': 0.25,    # 10-25% dependency
            'high': 0.40,      # 25-40% dependency
            'critical': 1.0    # >40% dependency
        }

    def get_supplier_performance_summary(self, start_date: datetime, end_date: datetime,
                                       supplier_name: Optional[str] = None,
                                       estate_id: Optional[int] = None) -> Dict:
        """
        Get comprehensive supplier performance summary for a period.

        Args:
            start_date: Start date for analysis
            end_date: End date for analysis
            supplier_name: Optional specific supplier to analyze
            estate_id: Optional specific estate to analyze

        Returns:
            Dictionary with supplier performance metrics
        """
        try:
            # Build query
            query = self.db.query(SupplierPerformance).filter(
                and_(
                    SupplierPerformance.production_date >= start_date,
                    SupplierPerformance.production_date <= end_date
                )
            )

            if supplier_name:
                query = query.filter(SupplierPerformance.supplier_name == supplier_name)

            if estate_id:
                query = query.filter(SupplierPerformance.estate_id == estate_id)

            records = query.all()

            if not records:
                return {
                    'status': 'no_data',
                    'message': 'No supplier performance data found for specified period'
                }

            # Calculate summary statistics
            total_deliveries = sum(r.tbs_delivered for r in records)
            total_ordered = sum(r.tbs_ordered for r in records)
            avg_cpo_yield = np.mean([r.cpo_yield for r in records if r.cpo_yield is not None])
            avg_pk_yield = np.mean([r.pk_yield for r in records if r.pk_yield is not None])
            avg_reliability = np.mean([r.reliability_score for r in records if r.reliability_score is not None])
            avg_quality_score = np.mean([r.quality_score for r in records if r.quality_score is not None])

            # Delivery compliance
            delivery_compliance = (total_deliveries / total_ordered * 100) if total_ordered > 0 else 0

            # Performance distribution
            excellent_count = sum(1 for r in records if r.performance_rating == 'excellent')
            good_count = sum(1 for r in records if r.performance_rating == 'good')
            average_count = sum(1 for r in records if r.performance_rating == 'average')
            poor_count = sum(1 for r in records if r.performance_rating == 'poor')
            critical_count = sum(1 for r in records if r.performance_rating == 'critical')

            # Risk assessment
            high_risk_count = sum(1 for r in records if r.risk_level in ['high', 'critical'])
            risk_percentage = (high_risk_count / len(records) * 100) if records else 0

            return {
                'period': {
                    'start_date': start_date.isoformat(),
                    'end_date': end_date.isoformat()
                },
                'supplier': supplier_name or 'All Suppliers',
                'summary': {
                    'total_records': len(records),
                    'total_tbs_delivered': round(total_deliveries, 2),
                    'total_tbs_ordered': round(total_ordered, 2),
                    'delivery_compliance': round(delivery_compliance, 2),
                    'average_cpo_yield': round(avg_cpo_yield, 4) if avg_cpo_yield else None,
                    'average_pk_yield': round(avg_pk_yield, 4) if avg_pk_yield else None,
                    'average_reliability_score': round(avg_reliability, 2) if avg_reliability else None,
                    'average_quality_score': round(avg_quality_score, 2) if avg_quality_score else None
                },
                'performance_distribution': {
                    'excellent': {
                        'count': excellent_count,
                        'percentage': round((excellent_count / len(records)) * 100, 2)
                    },
                    'good': {
                        'count': good_count,
                        'percentage': round((good_count / len(records)) * 100, 2)
                    },
                    'average': {
                        'count': average_count,
                        'percentage': round((average_count / len(records)) * 100, 2)
                    },
                    'poor': {
                        'count': poor_count,
                        'percentage': round((poor_count / len(records)) * 100, 2)
                    },
                    'critical': {
                        'count': critical_count,
                        'percentage': round((critical_count / len(records)) * 100, 2)
                    }
                },
                'risk_assessment': {
                    'high_risk_count': high_risk_count,
                    'risk_percentage': round(risk_percentage, 2),
                    'risk_level': 'high' if risk_percentage > 30 else 'medium' if risk_percentage > 15 else 'low'
                }
            }

        except Exception as e:
            logger.error(f"Error calculating supplier performance summary: {e}")
            return {'status': 'error', 'message': str(e)}

    def compare_suppliers(self, start_date: datetime, end_date: datetime,
                         supplier_list: List[str]) -> Dict:
        """
        Compare multiple suppliers side by side.

        Args:
            start_date: Start date for analysis
            end_date: End date for analysis
            supplier_list: List of supplier names to compare

        Returns:
            Dictionary with supplier comparison
        """
        try:
            comparison_results = {}

            for supplier in supplier_list:
                result = self.get_supplier_performance_summary(
                    start_date, end_date, supplier_name=supplier
                )
                if result.get('status') != 'no_data':
                    comparison_results[supplier] = result

            if not comparison_results:
                return {
                    'status': 'no_data',
                    'message': 'No data found for specified suppliers'
                }

            # Determine best performers
            suppliers_ranked = sorted(
                comparison_results.items(),
                key=lambda x: x[1]['summary'].get('average_reliability_score', 0),
                reverse=True
            )

            best_quality = max(
                comparison_results.items(),
                key=lambda x: x[1]['summary'].get('average_cpo_yield', 0)
            ) if any(r['summary'].get('average_cpo_yield') for r in comparison_results.values()) else None

            most_reliable = suppliers_ranked[0] if suppliers_ranked else None
            best_value = max(
                comparison_results.items(),
                key=lambda x: x[1]['summary'].get('delivery_compliance', 0)
            ) if any(r['summary'].get('delivery_compliance') for r in comparison_results.values()) else None

            return {
                'period': {
                    'start_date': start_date.isoformat(),
                    'end_date': end_date.isoformat()
                },
                'suppliers_compared': list(comparison_results.keys()),
                'supplier_details': comparison_results,
                'rankings': {
                    'best_quality': {
                        'supplier': best_quality[0] if best_quality else None,
                        'cpo_yield': best_quality[1]['summary'].get('average_cpo_yield') if best_quality else None
                    },
                    'most_reliable': {
                        'supplier': most_reliable[0] if most_reliable else None,
                        'reliability_score': most_reliable[1]['summary'].get('average_reliability_score') if most_reliable else None
                    },
                    'best_value': {
                        'supplier': best_value[0] if best_value else None,
                        'delivery_compliance': best_value[1]['summary'].get('delivery_compliance') if best_value else None
                    }
                },
                'recommendations': self._generate_supplier_recommendations(comparison_results)
            }

        except Exception as e:
            logger.error(f"Error comparing suppliers: {e}")
            return {'status': 'error', 'message': str(e)}

    def analyze_supplier_trends(self, supplier_name: str, days: int = 30) -> Dict:
        """
        Analyze supplier performance trends over time.

        Args:
            supplier_name: Name of supplier to analyze
            days: Number of days to analyze (default: 30)

        Returns:
            Dictionary with trend analysis
        """
        try:
            end_date = datetime.now()
            start_date = end_date - timedelta(days=days)

            records = self.db.query(SupplierPerformance).filter(
                and_(
                    SupplierPerformance.production_date >= start_date,
                    SupplierPerformance.production_date <= end_date,
                    SupplierPerformance.supplier_name == supplier_name
                )
            ).order_by(asc(SupplierPerformance.production_date)).all()

            if not records:
                return {
                    'status': 'no_data',
                    'message': f'No data found for supplier {supplier_name} in last {days} days'
                }

            # Prepare data for trend analysis
            dates = [r.production_date.date() for r in records]
            cpo_yields = [r.cpo_yield for r in records if r.cpo_yield is not None]
            reliability_scores = [r.reliability_score for r in records if r.reliability_score is not None]
            delivery_compliance = [
                (r.tbs_delivered / r.tbs_ordered * 100) if r.tbs_ordered > 0 else 0
                for r in records
            ]

            # Calculate trends
            if len(cpo_yields) >= 2:
                cpo_trend = 'improving' if cpo_yields[-1] > cpo_yields[0] else 'declining'
                cpo_change = ((cpo_yields[-1] - cpo_yields[0]) / cpo_yields[0] * 100) if cpo_yields[0] > 0 else 0
            else:
                cpo_trend = 'insufficient_data'
                cpo_change = 0

            if len(reliability_scores) >= 2:
                reliability_trend = 'improving' if reliability_scores[-1] > reliability_scores[0] else 'declining'
                reliability_change = reliability_scores[-1] - reliability_scores[0]
            else:
                reliability_trend = 'insufficient_data'
                reliability_change = 0

            # Calculate averages
            avg_cpo_yield = np.mean(cpo_yields) if cpo_yields else None
            avg_reliability = np.mean(reliability_scores) if reliability_scores else None
            avg_delivery = np.mean(delivery_compliance) if delivery_compliance else None

            return {
                'supplier': supplier_name,
                'period': {
                    'start_date': start_date.date().isoformat(),
                    'end_date': end_date.date().isoformat(),
                    'days': days
                },
                'trends': {
                    'cpo_yield': {
                        'trend': cpo_trend,
                        'change_percentage': round(cpo_change, 2),
                        'current': cpo_yields[-1] if cpo_yields else None,
                        'average': round(avg_cpo_yield, 4) if avg_cpo_yield else None
                    },
                    'reliability': {
                        'trend': reliability_trend,
                        'change': round(reliability_change, 2),
                        'current': reliability_scores[-1] if reliability_scores else None,
                        'average': round(avg_reliability, 2) if avg_reliability else None
                    },
                    'delivery': {
                        'average_compliance': round(avg_delivery, 2) if avg_delivery else None
                    }
                },
                'insights': self._generate_supplier_insights(records, cpo_trend, reliability_trend)
            }

        except Exception as e:
            logger.error(f"Error analyzing supplier trends: {e}")
            return {'status': 'error', 'message': str(e)}

    def get_supplier_risk_assessment(self, supplier_name: str) -> Dict:
        """
        Get comprehensive risk assessment for a supplier.

        Args:
            supplier_name: Name of supplier to assess

        Returns:
            Dictionary with risk assessment
        """
        try:
            # Get last 90 days of data
            end_date = datetime.now()
            start_date = end_date - timedelta(days=90)

            records = self.db.query(SupplierPerformance).filter(
                and_(
                    SupplierPerformance.production_date >= start_date,
                    SupplierPerformance.production_date <= end_date,
                    SupplierPerformance.supplier_name == supplier_name
                )
            ).all()

            if not records:
                return {
                    'status': 'no_data',
                    'message': f'No data found for supplier {supplier_name}'
                }

            # Calculate risk metrics
            total_deliveries = sum(r.tbs_delivered for r in records)
            total_ordered = sum(r.tbs_ordered for r in records)

            # Dependency risk
            dependency_pct = np.mean([r.dependency_percentage for r in records if r.dependency_percentage]) or 0

            # Quality risk
            quality_scores = [r.quality_score for r in records if r.quality_score]
            avg_quality = np.mean(quality_scores) if quality_scores else 0

            # Delivery risk
            missed_deliveries = sum(r.missed_deliveries for r in records)
            total_delivery_attempts = sum(r.deliveries_count for r in records)
            miss_rate = (missed_deliveries / total_delivery_attempts * 100) if total_delivery_attempts > 0 else 0

            # Disease risk
            disease_factors = [r.disease_factor for r in records if r.disease_factor]
            avg_disease = np.mean(disease_factors) if disease_factors else 0

            # Overall risk score
            risk_score = 0
            risk_factors = []

            if dependency_pct > 40:
                risk_score += 3
                risk_factors.append('High dependency (>40% of supply)')
            elif dependency_pct > 25:
                risk_score += 2
                risk_factors.append('Medium-high dependency (25-40%)')

            if avg_quality < 60:
                risk_score += 2
                risk_factors.append('Low quality score (<60)')
            elif avg_quality < 75:
                risk_score += 1
                risk_factors.append('Below-average quality (60-75)')

            if miss_rate > 20:
                risk_score += 3
                risk_factors.append('High delivery failure rate (>20%)')
            elif miss_rate > 10:
                risk_score += 2
                risk_factors.append('Elevated delivery failure rate (10-20%)')

            if avg_disease > 0.15:
                risk_score += 2
                risk_factors.append('High disease factor (>15%)')
            elif avg_disease > 0.1:
                risk_score += 1
                risk_factors.append('Elevated disease factor (10-15%)')

            # Determine risk level
            if risk_score >= 7:
                risk_level = 'critical'
            elif risk_score >= 5:
                risk_level = 'high'
            elif risk_score >= 3:
                risk_level = 'medium'
            else:
                risk_level = 'low'

            # Mitigation recommendations
            recommendations = []
            if dependency_pct > 30:
                recommendations.append('Reduce dependency by diversifying suppliers')
            if avg_quality < 70:
                recommendations.append('Implement stricter quality requirements')
            if miss_rate > 15:
                recommendations.append('Establish delivery performance penalties')
            if avg_disease > 0.1:
                recommendations.append('Require pre-delivery quality inspection')

            return {
                'supplier': supplier_name,
                'risk_assessment': {
                    'overall_risk_level': risk_level,
                    'risk_score': risk_score,
                    'risk_factors': risk_factors
                },
                'risk_metrics': {
                    'dependency_percentage': round(dependency_pct, 2),
                    'average_quality_score': round(avg_quality, 2),
                    'delivery_failure_rate': round(miss_rate, 2),
                    'average_disease_factor': round(avg_disease, 4),
                    'total_deliveries': total_deliveries,
                    'total_ordered': total_ordered
                },
                'recommendations': recommendations
            }

        except Exception as e:
            logger.error(f"Error assessing supplier risk: {e}")
            return {'status': 'error', 'message': str(e)}

    def get_supplier_alerts(self, threshold_days: int = 7) -> List[Dict]:
        """
        Get alerts for supplier performance issues.

        Args:
            threshold_days: Number of days to look back for alerts

        Returns:
            List of alert dictionaries
        """
        try:
            end_date = datetime.now()
            start_date = end_date - timedelta(days=threshold_days)

            alerts = []

            # Get recent records with performance issues
            records = self.db.query(SupplierPerformance).filter(
                and_(
                    SupplierPerformance.production_date >= start_date,
                    SupplierPerformance.reliability_score < 70
                )
            ).order_by(desc(SupplierPerformance.production_date)).all()

            for record in records:
                severity = "critical" if record.reliability_score < 50 else "warning"

                alert = {
                    'type': 'supplier_performance',
                    'severity': severity,
                    'date': record.production_date.isoformat(),
                    'supplier_name': record.supplier_name,
                    'estate_id': record.estate_id,
                    'reliability_score': record.reliability_score,
                    'quality_score': record.quality_score,
                    'message': f"Supplier {record.supplier_name} performance below threshold",
                    'potential_causes': []
                }

                # Add potential causes
                if record.quality_score and record.quality_score < 60:
                    alert['potential_causes'].append(f"Low quality score: {record.quality_score}")

                if record.disease_factor and record.disease_factor > 0.1:
                    alert['potential_causes'].append(f"High disease factor: {record.disease_factor:.2%}")

                if record.delivery_delay_hours and record.delivery_delay_hours > 24:
                    alert['potential_causes'].append(f"Delivery delay: {record.delivery_delay_hours:.1f}h")

                alerts.append(alert)

            return alerts

        except Exception as e:
            logger.error(f"Error getting supplier alerts: {e}")
            return []

    def _generate_supplier_recommendations(self, comparison_results: Dict) -> List[str]:
        """Generate recommendations based on supplier comparison."""
        recommendations = []

        # Find best performers
        best_reliability = max(
            comparison_results.items(),
            key=lambda x: x[1]['summary'].get('average_reliability_score', 0)
        )

        if best_reliability[1]['summary'].get('average_reliability_score', 0) > 85:
            recommendations.append(
                f"Consider increasing volume with {best_reliability[0]} (reliability: {best_reliability[1]['summary']['average_reliability_score']:.1f})"
            )

        # Identify underperformers
        underperformers = [
            name for name, data in comparison_results.items()
            if data['summary'].get('average_reliability_score', 0) < 70
        ]

        if underperformers:
            recommendations.append(
                f"Address performance issues with: {', '.join(underperformers)}"
            )

        # Risk warnings
        high_risk = [
            name for name, data in comparison_results.items()
            if data['risk_assessment']['risk_level'] in ['high', 'critical']
        ]

        if high_risk:
            recommendations.append(
                f"High risk suppliers identified: {', '.join(high_risk)} - review contracts"
            )

        return recommendations

    def _generate_supplier_insights(self, records: List[SupplierPerformance],
                                   cpo_trend: str, reliability_trend: str) -> List[str]:
        """Generate insights from supplier trend data."""
        insights = []

        if cpo_trend == 'improving':
            insights.append("CPO yield quality is improving over time")
        elif cpo_trend == 'declining':
            insights.append("CPO yield quality is declining - requires attention")

        if reliability_trend == 'improving':
            insights.append("Supplier reliability is improving")
        elif reliability_trend == 'declining':
            insights.append("Supplier reliability is declining - investigate causes")

        # Check for quality issues
        quality_issues = sum(1 for r in records if r.quality_score and r.quality_score < 60)
        if quality_issues > 0:
            insights.append(f"Quality issues detected in {quality_issues} deliveries")

        # Check for delivery issues
        delivery_issues = sum(1 for r in records if not r.on_time_delivery)
        if delivery_issues > len(records) * 0.3:
            insights.append("Frequent delivery delays - review logistics")

        return insights
