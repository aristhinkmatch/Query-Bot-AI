"""
Budget vs Actual Analysis Agent - Task 2
Palm Plantation Intelligence System

This agent specializes in budget performance monitoring, variance analysis,
and financial efficiency tracking across all plantation operations.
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

class BudgetAnalysisAgent:
    """
    Specialized agent for budget vs actual analysis.

    Capabilities:
    - Budget achievement tracking (FFB, CPO, PK)
    - Variance analysis and reporting
    - Cost efficiency monitoring
    - Budget forecasting and planning
    - Performance alerts for budget deviations
    """

    def __init__(self, session: Session = None):
        self.session = session or SessionLocal()
        self.budget_thresholds = {
            'achievement_warning': 0.85,  # Below 85% achievement
            'achievement_critical': 0.70,  # Below 70% achievement
            'overspend_warning': 1.15,     # Above 115% of budget
            'variance_threshold': 0.20     # 20% variance threshold
        }

    def get_budget_performance_summary(self, start_date: datetime, end_date: datetime,
                                     estate_id: int = None) -> Dict:
        """
        Get comprehensive budget performance summary for a period.

        Args:
            start_date: Start date for analysis
            end_date: End date for analysis
            estate_id: Specific estate ID (default: all estates)

        Returns:
            Dict containing budget performance metrics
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
            total_budget_ffb = sum(r.ffb_budget for r in records)
            total_budget_cpo = sum(r.cpo_budget for r in records)
            total_budget_pk = sum(r.pk_budget for r in records)

            total_actual_ffb = sum(r.ffb_process for r in records)
            total_actual_cpo = sum(r.cpo_produce for r in records)
            total_actual_pk = sum(r.pk_produce for r in records)

            # Calculate achievement rates
            ffb_achievement = (total_actual_ffb / total_budget_ffb) if total_budget_ffb > 0 else 0
            cpo_achievement = (total_actual_cpo / total_budget_cpo) if total_budget_cpo > 0 else 0
            pk_achievement = (total_actual_pk / total_budget_pk) if total_budget_pk > 0 else 0

            # Calculate variances
            ffb_variance = total_actual_ffb - total_budget_ffb
            cpo_variance = total_actual_cpo - total_budget_cpo
            pk_variance = total_actual_pk - total_budget_pk

            # Calculate variance percentages
            ffb_variance_pct = (ffb_variance / total_budget_ffb * 100) if total_budget_ffb > 0 else 0
            cpo_variance_pct = (cpo_variance / total_budget_cpo * 100) if total_budget_cpo > 0 else 0
            pk_variance_pct = (pk_variance / total_budget_pk * 100) if total_budget_pk > 0 else 0

            # Estate breakdown
            estate_breakdown = self._get_estate_budget_breakdown(records, start_date, end_date)

            return {
                'status': 'success',
                'period': {
                    'start_date': start_date.date().isoformat(),
                    'end_date': end_date.date().isoformat(),
                    'days': (end_date - start_date).days + 1,
                    'records_analyzed': len(records)
                },
                'budget_performance': {
                    'ffb': {
                        'budget': round(total_budget_ffb, 2),
                        'actual': round(total_actual_ffb, 2),
                        'variance': round(ffb_variance, 2),
                        'variance_percentage': round(ffb_variance_pct, 2),
                        'achievement_rate': round(ffb_achievement, 4),
                        'status': self._assess_achievement_status(ffb_achievement)
                    },
                    'cpo': {
                        'budget': round(total_budget_cpo, 2),
                        'actual': round(total_actual_cpo, 2),
                        'variance': round(cpo_variance, 2),
                        'variance_percentage': round(cpo_variance_pct, 2),
                        'achievement_rate': round(cpo_achievement, 4),
                        'status': self._assess_achievement_status(cpo_achievement)
                    },
                    'pk': {
                        'budget': round(total_budget_pk, 2),
                        'actual': round(total_actual_pk, 2),
                        'variance': round(pk_variance, 2),
                        'variance_percentage': round(pk_variance_pct, 2),
                        'achievement_rate': round(pk_achievement, 4),
                        'status': self._assess_achievement_status(pk_achievement)
                    }
                },
                'overall_performance': self._calculate_overall_performance(
                    ffb_achievement, cpo_achievement, pk_achievement
                ),
                'estate_breakdown': estate_breakdown,
                'alerts': self._generate_budget_alerts(records),
                'insights': self._generate_budget_insights(records)
            }

        except Exception as e:
            logger.error(f"Error generating budget performance summary: {e}")
            return {
                'status': 'error',
                'message': str(e)
            }

    def get_budget_trend_analysis(self, period_months: int = 6, estate_id: int = None) -> Dict:
        """
        Analyze budget performance trends over specified months.

        Args:
            period_months: Number of months to analyze
            estate_id: Specific estate ID (default: all estates)

        Returns:
            Dict containing trend analysis
        """
        try:
            end_date = datetime.now(timezone.utc)
            start_date = end_date - timedelta(days=period_months * 30)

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
                    'ffb_budget': record.ffb_budget,
                    'ffb_actual': record.ffb_process,
                    'cpo_budget': record.cpo_budget,
                    'cpo_actual': record.cpo_produce,
                    'pk_budget': record.pk_budget,
                    'pk_actual': record.pk_produce,
                    'ffb_achievement': record.budget_achievement_ffb or 0,
                    'cpo_achievement': record.budget_achievement_cpo or 0,
                    'pk_achievement': record.budget_achievement_pk or 0
                })

            df = pd.DataFrame(data)

            # Group by month
            df['month'] = pd.to_datetime(df['date']).dt.to_period('M')
            monthly_data = df.groupby('month').agg({
                'ffb_budget': 'sum',
                'ffb_actual': 'sum',
                'cpo_budget': 'sum',
                'cpo_actual': 'sum',
                'pk_budget': 'sum',
                'pk_actual': 'sum'
            }).reset_index()

            # Calculate monthly achievement rates
            monthly_data['ffb_achievement'] = monthly_data['ffb_actual'] / monthly_data['ffb_budget']
            monthly_data['cpo_achievement'] = monthly_data['cpo_actual'] / monthly_data['cpo_budget']
            monthly_data['pk_achievement'] = monthly_data['pk_actual'] / monthly_data['pk_budget']

            # Calculate trends
            ffb_trend = self._calculate_trend(monthly_data['ffb_achievement'].values)
            cpo_trend = self._calculate_trend(monthly_data['cpo_achievement'].values)
            pk_trend = self._calculate_trend(monthly_data['pk_achievement'].values)

            return {
                'status': 'success',
                'period': {
                    'months_analyzed': period_months,
                    'start_date': start_date.date().isoformat(),
                    'end_date': end_date.date().isoformat(),
                    'data_points': len(monthly_data)
                },
                'monthly_performance': monthly_data.to_dict('records'),
                'trends': {
                    'ffb_trend': ffb_trend,
                    'cpo_trend': cpo_trend,
                    'pk_trend': pk_trend
                },
                'insights': self._analyze_budget_trends(monthly_data)
            }

        except Exception as e:
            logger.error(f"Error generating budget trend analysis: {e}")
            return {
                'status': 'error',
                'message': str(e)
            }

    def get_budget_forecasting(self, forecast_days: int = 30) -> Dict:
        """
        Generate budget forecasts based on historical performance.

        Args:
            forecast_days: Number of days to forecast

        Returns:
            Dict containing budget forecasts
        """
        try:
            end_date = datetime.now(timezone.utc)
            start_date = end_date - timedelta(days=90)  # Use last 90 days

            records = self.session.query(PlantationProduction).filter(
                and_(
                    PlantationProduction.production_date >= start_date,
                    PlantationProduction.production_date < end_date
                )
            ).all()

            if not records:
                return {
                    'status': 'no_data',
                    'message': 'Insufficient historical data for forecasting'
                }

            # Calculate daily averages and trends
            daily_data = {}
            for record in records:
                date_key = record.production_date.date().isoformat()
                if date_key not in daily_data:
                    daily_data[date_key] = {
                        'ffb_budget': 0,
                        'ffb_actual': 0,
                        'cpo_budget': 0,
                        'cpo_actual': 0,
                        'pk_budget': 0,
                        'pk_actual': 0
                    }
                daily_data[date_key]['ffb_budget'] += record.ffb_budget
                daily_data[date_key]['ffb_actual'] += record.ffb_process
                daily_data[date_key]['cpo_budget'] += record.cpo_budget
                daily_data[date_key]['cpo_actual'] += record.cpo_produce
                daily_data[date_key]['pk_budget'] += record.pk_budget
                daily_data[date_key]['pk_actual'] += record.pk_produce

            # Convert to time series
            dates = sorted(daily_data.keys())
            ffb_budget_series = [daily_data[d]['ffb_budget'] for d in dates]
            ffb_actual_series = [daily_data[d]['ffb_actual'] for d in dates]

            # Simple trend-based forecasting
            ffb_trend = np.polyfit(range(len(ffb_actual_series)), ffb_actual_series, 1)[0]
            cpo_trend = self._calculate_component_trend(dates, daily_data, 'cpo_actual')
            pk_trend = self._calculate_component_trend(dates, daily_data, 'pk_actual')

            # Generate forecasts
            forecasts = []
            last_date = datetime.strptime(dates[-1], '%Y-%m-%d')
            last_ffb_actual = ffb_actual_series[-1]
            last_cpo_actual = daily_data[dates[-1]]['cpo_actual']
            last_pk_actual = daily_data[dates[-1]]['pk_actual']

            for i in range(1, forecast_days + 1):
                forecast_date = last_date + timedelta(days=i)

                # Simple linear projection with trend
                ffb_forecast = max(0, last_ffb_actual + (ffb_trend * i))
                cpo_forecast = max(0, last_cpo_actual + (cpo_trend * i))
                pk_forecast = max(0, last_pk_actual + (pk_trend * i))

                # Calculate budget requirement (assume 5% growth target)
                ffb_budget_forecast = ffb_forecast * 1.05
                cpo_budget_forecast = cpo_forecast * 1.05
                pk_budget_forecast = pk_forecast * 1.05

                forecasts.append({
                    'date': forecast_date.date().isoformat(),
                    'ffb_forecast': round(ffb_forecast, 2),
                    'cpo_forecast': round(cpo_forecast, 2),
                    'pk_forecast': round(pk_forecast, 2),
                    'ffb_budget_required': round(ffb_budget_forecast, 2),
                    'cpo_budget_required': round(cpo_budget_forecast, 2),
                    'pk_budget_required': round(pk_budget_forecast, 2)
                })

            return {
                'status': 'success',
                'forecast_period': {
                    'days': forecast_days,
                    'start_date': (last_date + timedelta(days=1)).date().isoformat(),
                    'end_date': forecast_date.date().isoformat()
                },
                'historical_baseline': {
                    'avg_daily_ffb_actual': round(np.mean(ffb_actual_series), 2),
                    'avg_daily_cpo_actual': round(self._calculate_component_average(dates, daily_data, 'cpo_actual'), 2),
                    'avg_daily_pk_actual': round(self._calculate_component_average(dates, daily_data, 'pk_actual'), 2),
                    'trend': 'increasing' if ffb_trend > 0 else 'decreasing' if ffb_trend < 0 else 'stable'
                },
                'forecasts': forecasts,
                'recommendations': self._generate_budget_recommendations(forecasts)
            }

        except Exception as e:
            logger.error(f"Error generating budget forecast: {e}")
            return {
                'status': 'error',
                'message': str(e)
            }

    def _get_estate_budget_breakdown(self, records: List[PlantationProduction],
                                   start_date: datetime, end_date: datetime) -> List[Dict]:
        """Get budget performance breakdown by estate."""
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
                    'ffb_budget': 0,
                    'ffb_actual': 0,
                    'cpo_budget': 0,
                    'cpo_actual': 0,
                    'pk_budget': 0,
                    'pk_actual': 0
                }

            estate_data[estate_id]['ffb_budget'] += record.ffb_budget
            estate_data[estate_id]['ffb_actual'] += record.ffb_process
            estate_data[estate_id]['cpo_budget'] += record.cpo_budget
            estate_data[estate_id]['cpo_actual'] += record.cpo_produce
            estate_data[estate_id]['pk_budget'] += record.pk_budget
            estate_data[estate_id]['pk_actual'] += record.pk_produce

        # Calculate achievement rates
        for estate_id in estate_data:
            data = estate_data[estate_id]
            data['ffb_achievement'] = (data['ffb_actual'] / data['ffb_budget']) if data['ffb_budget'] > 0 else 0
            data['cpo_achievement'] = (data['cpo_actual'] / data['cpo_budget']) if data['cpo_budget'] > 0 else 0
            data['pk_achievement'] = (data['pk_actual'] / data['pk_budget']) if data['pk_budget'] > 0 else 0

        return list(estate_data.values())

    def _assess_achievement_status(self, achievement_rate: float) -> str:
        """Assess the status of budget achievement."""
        if achievement_rate >= 1.0:
            return 'excellent'
        elif achievement_rate >= 0.95:
            return 'good'
        elif achievement_rate >= self.budget_thresholds['achievement_warning']:
            return 'warning'
        else:
            return 'critical'

    def _calculate_overall_performance(self, ffb_rate: float, cpo_rate: float, pk_rate: float) -> Dict:
        """Calculate overall budget performance score."""
        # Weighted average (FFB 50%, CPO 30%, PK 20%)
        overall = (ffb_rate * 0.5) + (cpo_rate * 0.3) + (pk_rate * 0.2)

        return {
            'overall_achievement_rate': round(overall, 4),
            'performance_grade': self._get_performance_grade(overall),
            'status': self._assess_achievement_status(overall)
        }

    def _get_performance_grade(self, achievement_rate: float) -> str:
        """Get letter grade for performance."""
        if achievement_rate >= 0.95:
            return 'A'
        elif achievement_rate >= 0.90:
            return 'B'
        elif achievement_rate >= 0.85:
            return 'C'
        elif achievement_rate >= 0.75:
            return 'D'
        else:
            return 'F'

    def _calculate_trend(self, series: np.ndarray) -> str:
        """Calculate trend direction from a series."""
        if len(series) < 2:
            return 'insufficient_data'

        slope = np.polyfit(range(len(series)), series, 1)[0]

        if slope > 0.001:
            return 'improving'
        elif slope < -0.001:
            return 'declining'
        else:
            return 'stable'

    def _calculate_component_trend(self, dates: List[str], daily_data: Dict, component: str) -> float:
        """Calculate trend for a specific component."""
        values = [daily_data[d][component] for d in dates]
        return np.polyfit(range(len(values)), values, 1)[0]

    def _calculate_component_average(self, dates: List[str], daily_data: Dict, component: str) -> float:
        """Calculate average for a specific component."""
        values = [daily_data[d][component] for d in dates]
        return np.mean(values)

    def _generate_budget_alerts(self, records: List[PlantationProduction]) -> List[Dict]:
        """Generate budget-related alerts."""
        alerts = []

        for record in records:
            estate = self.session.query(PlantationEstate).filter(
                PlantationEstate.id == record.estate_id
            ).first()

            estate_name = estate.estate_name if estate else f"Estate {record.estate_id}"

            # Check FFB achievement
            if record.budget_achievement_ffb and record.budget_achievement_ffb < self.budget_thresholds['achievement_critical']:
                alerts.append({
                    'type': 'critical',
                    'category': 'budget_achievement',
                    'estate': estate_name,
                    'date': record.production_date.date().isoformat(),
                    'message': f'Critical FFB budget shortfall: {record.budget_achievement_ffb:.1%}',
                    'metric': 'FFB',
                    'value': record.budget_achievement_ffb,
                    'threshold': self.budget_thresholds['achievement_critical']
                })
            elif record.budget_achievement_ffb and record.budget_achievement_ffb < self.budget_thresholds['achievement_warning']:
                alerts.append({
                    'type': 'warning',
                    'category': 'budget_achievement',
                    'estate': estate_name,
                    'date': record.production_date.date().isoformat(),
                    'message': f'Low FFB budget achievement: {record.budget_achievement_ffb:.1%}',
                    'metric': 'FFB',
                    'value': record.budget_achievement_ffb,
                    'threshold': self.budget_thresholds['achievement_warning']
                })

        return alerts

    def _generate_budget_insights(self, records: List[PlantationProduction]) -> List[str]:
        """Generate budget insights."""
        insights = []

        # Calculate overall achievement
        avg_ffb_achievement = np.mean([r.budget_achievement_ffb or 0 for r in records if r.budget_achievement_ffb])
        avg_cpo_achievement = np.mean([r.budget_achievement_cpo or 0 for r in records if r.budget_achievement_cpo])
        avg_pk_achievement = np.mean([r.budget_achievement_pk or 0 for r in records if r.budget_achievement_pk])

        if avg_ffb_achievement >= 0.95:
            insights.append(f"Excellent FFB budget performance: {avg_ffb_achievement:.1%} average achievement")
        elif avg_ffb_achievement < 0.80:
            insights.append(f"FFB budget performance needs improvement: {avg_ffb_achievement:.1%} average")

        if avg_cpo_achievement >= 0.95:
            insights.append(f"CPO production exceeding budget targets: {avg_cpo_achievement:.1%}")

        if avg_pk_achievement >= 0.95:
            insights.append(f"PK production consistently meeting budget: {avg_pk_achievement:.1%}")

        return insights

    def _analyze_budget_trends(self, monthly_data: pd.DataFrame) -> List[str]:
        """Analyze budget trends and generate insights."""
        insights = []

        # Check for improving/declining trends
        ffb_trend = np.polyfit(range(len(monthly_data)), monthly_data['ffb_achievement'], 1)[0]
        cpo_trend = np.polyfit(range(len(monthly_data)), monthly_data['cpo_achievement'], 1)[0]

        if ffb_trend > 0.01:
            insights.append("FFB budget achievement showing consistent improvement")
        elif ffb_trend < -0.01:
            insights.append("FFB budget achievement declining - requires attention")

        if cpo_trend > 0.01:
            insights.append("CPO production exceeding budget targets more frequently")
        elif cpo_trend < -0.01:
            insights.append("CPO production trending below budget expectations")

        return insights

    def _generate_budget_recommendations(self, forecasts: List[Dict]) -> List[Dict]:
        """Generate budget recommendations based on forecasts."""
        recommendations = []

        # Analyze forecast trends
        ffb_trend = forecasts[-1]['ffb_forecast'] - forecasts[0]['ffb_forecast']
        cpo_trend = forecasts[-1]['cpo_forecast'] - forecasts[0]['cpo_forecast']

        if ffb_trend < 0:
            recommendations.append({
                'priority': 'high',
                'category': 'budget_planning',
                'title': 'Adjust FFB Budget Targets',
                'description': f'Forecast shows {abs(ffb_trend):.0f} kg decline. Consider reducing budget targets by 5-10%.'
            })

        if cpo_trend > 0:
            recommendations.append({
                'priority': 'medium',
                'category': 'budget_planning',
                'title': 'Increase CPO Budget Allocation',
                'description': 'CPO production forecast indicates 5-10% growth potential. Increase budget allocation accordingly.'
            })

        return recommendations


def get_budget_agent(session: Session = None) -> BudgetAnalysisAgent:
    """Factory function to get Budget Analysis Agent instance."""
    return BudgetAnalysisAgent(session)


if __name__ == "__main__":
    # Test the Budget Analysis Agent
    agent = BudgetAnalysisAgent()

    # Test budget performance summary
    print("Testing Budget Performance Summary...")
    end_date = datetime.now(timezone.utc)
    start_date = end_date - timedelta(days=30)
    summary = agent.get_budget_performance_summary(start_date, end_date)
    print(f"Summary Status: {summary.get('status')}")

    agent.session.close()
