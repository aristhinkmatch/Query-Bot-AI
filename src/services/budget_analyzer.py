from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
from sqlalchemy.orm import Session
from sqlalchemy import and_, func, desc
import logging

try:
    from ..database import SessionLocal
    from ..domain_models.tbs_production import TBSProduction
except ImportError:
    from database import SessionLocal
    from domain_models.tbs_production import TBSProduction

logger = logging.getLogger(__name__)

class BudgetAnalyzer:
    """
    Service for analyzing budget vs actual performance.

    Provides budget achievement calculations, variance analysis,
    and budget efficiency metrics.
    """
    def __init__(self, db: Optional[Session] = None):
        self.db = db or SessionLocal()

    def calculate_budget_achievement(self, budget: float, actual: float) -> float:
        """
        Calculate budget achievement percentage: (Actual / Budget) * 100

        Args:
            budget: Budgeted amount
            actual: Actual amount achieved

        Returns:
            Achievement percentage as a float (e.g., 95.5 for 95.5%)
        """
        try:
            if budget <= 0:
                return 0.0

            achievement = (actual / budget) * 100
            return round(achievement, 2)
        except Exception as e:
            logger.error(f"Error calculating budget achievement: {e}")
            return 0.0

    def calculate_variance(self, budget: float, actual: float) -> Dict[str, float]:
        """
        Calculate budget variance (difference and percentage).

        Args:
            budget: Budgeted amount
            actual: Actual amount

        Returns:
            Dictionary with variance details
        """
        try:
            variance_absolute = actual - budget
            variance_percentage = (variance_absolute / budget * 100) if budget > 0 else 0

            return {
                'budget': budget,
                'actual': actual,
                'variance_absolute': round(variance_absolute, 2),
                'variance_percentage': round(variance_percentage, 2),
                'status': 'over_budget' if variance_absolute > 0 else 'under_budget' if variance_absolute < 0 else 'on_target'
            }
        except Exception as e:
            logger.error(f"Error calculating variance: {e}")
            return {'error': str(e)}

    def get_budget_performance(self, start_date: datetime, end_date: datetime) -> Dict:
        """
        Get comprehensive budget performance for a period.

        Args:
            start_date: Start date for analysis
            end_date: End date for analysis

        Returns:
            Dictionary with budget performance metrics
        """
        try:
            # Query data for the period
            records = self.db.query(TBSProduction).filter(
                and_(
                    TBSProduction.production_date >= start_date,
                    TBSProduction.production_date <= end_date
                )
            ).all()

            if not records:
                return {'error': f'No data available between {start_date.date()} and {end_date.date()}'}

            # Calculate totals
            total_ffb_budget = sum(r.ffb_budget for r in records)
            total_ffb_actual = sum(r.ffb_process for r in records)
            total_cpo_budget = sum(r.cpo_budget for r in records)
            total_cpo_actual = sum(r.cpo_produce for r in records)
            total_pk_budget = sum(r.pk_budget for r in records)
            total_pk_actual = sum(r.pk_produce for r in records)

            # Calculate achievements
            ffb_achievement = self.calculate_budget_achievement(total_ffb_budget, total_ffb_actual)
            cpo_achievement = self.calculate_budget_achievement(total_cpo_budget, total_cpo_actual)
            pk_achievement = self.calculate_budget_achievement(total_pk_budget, total_pk_actual)

            # Calculate variances
            ffb_variance = self.calculate_variance(total_ffb_budget, total_ffb_actual)
            cpo_variance = self.calculate_variance(total_cpo_budget, total_cpo_actual)
            pk_variance = self.calculate_variance(total_pk_budget, total_pk_actual)

            return {
                'period': {
                    'start_date': start_date.isoformat(),
                    'end_date': end_date.isoformat(),
                    'days': (end_date - start_date).days + 1,
                    'data_points': len(records)
                },
                'ffb': {
                    'budget': total_ffb_budget,
                    'actual': total_ffb_actual,
                    'achievement_percentage': ffb_achievement,
                    'variance': ffb_variance
                },
                'cpo': {
                    'budget': total_cpo_budget,
                    'actual': total_cpo_actual,
                    'achievement_percentage': cpo_achievement,
                    'variance': cpo_variance
                },
                'pk': {
                    'budget': total_pk_budget,
                    'actual': total_pk_actual,
                    'achievement_percentage': pk_achievement,
                    'variance': pk_variance
                },
                'overall_performance': self._calculate_overall_performance(
                    ffb_achievement, cpo_achievement, pk_achievement
                )
            }
        except Exception as e:
            logger.error(f"Error getting budget performance: {e}")
            return {'error': str(e)}

    def get_budget_trends(self, days: int = 30) -> Dict:
        """
        Get budget performance trends over a period.

        Args:
            days: Number of days to analyze

        Returns:
            Dictionary with trend data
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

            # Calculate daily performance
            daily_data = []
            for record in records:
                ffb_achievement = self.calculate_budget_achievement(
                    record.ffb_budget, record.ffb_process
                )
                cpo_achievement = self.calculate_budget_achievement(
                    record.cpo_budget, record.cpo_produce
                )
                pk_achievement = self.calculate_budget_achievement(
                    record.pk_budget, record.pk_produce
                )

                daily_data.append({
                    'date': record.production_date.isoformat(),
                    'ffb_budget': record.ffb_budget,
                    'ffb_actual': record.ffb_process,
                    'ffb_achievement': ffb_achievement,
                    'cpo_budget': record.cpo_budget,
                    'cpo_actual': record.cpo_produce,
                    'cpo_achievement': cpo_achievement,
                    'pk_budget': record.pk_budget,
                    'pk_actual': record.pk_produce,
                    'pk_achievement': pk_achievement
                })

            # Calculate trend metrics
            avg_ffb_achievement = sum(d['ffb_achievement'] for d in daily_data) / len(daily_data)
            avg_cpo_achievement = sum(d['cpo_achievement'] for d in daily_data) / len(daily_data)
            avg_pk_achievement = sum(d['pk_achievement'] for d in daily_data) / len(daily_data)

            return {
                'period': f'{days} days',
                'start_date': start_date.isoformat(),
                'end_date': end_date.isoformat(),
                'data_points': len(records),
                'averages': {
                    'ffb_achievement': round(avg_ffb_achievement, 2),
                    'cpo_achievement': round(avg_cpo_achievement, 2),
                    'pk_achievement': round(avg_pk_achievement, 2)
                },
                'daily_data': daily_data
            }
        except Exception as e:
            logger.error(f"Error getting budget trends: {e}")
            return {'error': str(e)}

    def get_cost_efficiency(self, start_date: datetime, end_date: datetime) -> Dict:
        """
        Calculate cost efficiency metrics (cost per kg production).

        Args:
            start_date: Start date for analysis
            end_date: End date for analysis

        Returns:
            Dictionary with cost efficiency metrics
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

            total_ffb = sum(r.ffb_process for r in records)
            total_cpo = sum(r.cpo_produce for r in records)
            total_pk = sum(r.pk_produce for r in records)
            total_tbs = sum(r.tbs_receive for r in records)

            # Assume cost per kg (in a real system, this would come from cost data)
            # For now, we'll use TBS cost as a proxy
            total_tbs_cost = total_tbs * 0.15  # Assume $0.15 per kg TBS

            return {
                'period': {
                    'start_date': start_date.isoformat(),
                    'end_date': end_date.isoformat()
                },
                'cost_per_kg': {
                    'tbs': round(total_tbs_cost / total_tbs, 4) if total_tbs > 0 else 0,
                    'ffb': round(total_tbs_cost / total_ffb, 4) if total_ffb > 0 else 0,
                    'cpo': round(total_tbs_cost / total_cpo, 4) if total_cpo > 0 else 0,
                    'pk': round(total_tbs_cost / total_pk, 4) if total_pk > 0 else 0
                },
                'production_efficiency': {
                    'total_tbs': total_tbs,
                    'total_ffb': total_ffb,
                    'total_cpo': total_cpo,
                    'total_pk': total_pk
                }
            }
        except Exception as e:
            logger.error(f"Error calculating cost efficiency: {e}")
            return {'error': str(e)}

    def get_budget_forecasting(self, forecast_days: int = 30) -> Dict:
        """
        Forecast budget needs based on historical data.

        Args:
            forecast_days: Number of days to forecast

        Returns:
            Dictionary with forecast data
        """
        try:
            end_date = datetime.now()
            start_date = end_date - timedelta(days=90)  # Use 90 days of history

            records = self.db.query(TBSProduction).filter(
                and_(
                    TBSProduction.production_date >= start_date,
                    TBSProduction.production_date < end_date
                )
            ).order_by(TBSProduction.production_date).all()

            if len(records) < 7:
                return {'error': 'Insufficient historical data for forecasting (need at least 7 days)'}

            # Calculate average daily production
            total_ffb_budget = sum(r.ffb_budget for r in records)
            total_cpo_budget = sum(r.cpo_budget for r in records)
            total_pk_budget = sum(r.pk_budget for r in records)

            avg_daily_ffb_budget = total_ffb_budget / len(records)
            avg_daily_cpo_budget = total_cpo_budget / len(records)
            avg_daily_pk_budget = total_pk_budget / len(records)

            # Generate forecasts with 5% growth buffer
            forecasts = []
            for i in range(1, forecast_days + 1):
                forecast_date = end_date + timedelta(days=i)
                growth_factor = 1 + (0.05 * i / forecast_days)  # 5% growth over forecast period

                forecasts.append({
                    'date': forecast_date.isoformat(),
                    'ffb_budget': round(avg_daily_ffb_budget * growth_factor, 2),
                    'cpo_budget': round(avg_daily_cpo_budget * growth_factor, 2),
                    'pk_budget': round(avg_daily_pk_budget * growth_factor, 2)
                })

            return {
                'forecast_period': {
                    'days': forecast_days,
                    'start_date': end_date.isoformat(),
                    'end_date': (end_date + timedelta(days=forecast_days)).isoformat()
                },
                'historical_average': {
                    'daily_ffb_budget': round(avg_daily_ffb_budget, 2),
                    'daily_cpo_budget': round(avg_daily_cpo_budget, 2),
                    'daily_pk_budget': round(avg_daily_pk_budget, 2)
                },
                'forecasts': forecasts,
                'accuracy_estimate': '±10%'  # Estimated forecast accuracy
            }
        except Exception as e:
            logger.error(f"Error generating budget forecast: {e}")
            return {'error': str(e)}

    def _calculate_overall_performance(self, ffb_achievement: float, cpo_achievement: float,
                                      pk_achievement: float) -> Dict:
        """Calculate overall budget performance score."""
        # Weighted average (FFB 50%, CPO 30%, PK 20%)
        overall = (ffb_achievement * 0.5) + (cpo_achievement * 0.3) + (pk_achievement * 0.2)

        status = 'excellent' if overall >= 95 else 'good' if overall >= 90 else 'warning' if overall >= 80 else 'critical'

        return {
            'overall_achievement': round(overall, 2),
            'status': status,
            'grade': 'A' if overall >= 95 else 'B' if overall >= 90 else 'C' if overall >= 80 else 'D'
        }

    def close(self):
        """Close database connection"""
        if self.db:
            self.db.close()
