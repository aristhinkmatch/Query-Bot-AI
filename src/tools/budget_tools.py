from datetime import datetime, timedelta
from typing import Dict, List, Optional
import logging

try:
    from ..services.budget_analyzer import BudgetAnalyzer
    from ..services.variance_analyzer import VarianceAnalyzer
except ImportError:
    from services.budget_analyzer import BudgetAnalyzer
    from services.variance_analyzer import VarianceAnalyzer

logger = logging.getLogger(__name__)

class BudgetTools:
    """
    Collection of tools for budget analysis and variance tracking.

    These tools provide a high-level interface for budget monitoring,
    variance analysis, and budget forecasting operations.
    """
    def __init__(self):
        self.budget_analyzer = BudgetAnalyzer()
        self.variance_analyzer = VarianceAnalyzer()

    def get_budget_vs_actual(self, start_date: str, end_date: str) -> Dict:
        """
        Get budget vs actual comparison for a date range.

        Args:
            start_date: Start date in YYYY-MM-DD format
            end_date: End date in YYYY-MM-DD format

        Returns:
            Dictionary with budget vs actual comparison
        """
        try:
            start = datetime.strptime(start_date, '%Y-%m-%d')
            end = datetime.strptime(end_date, '%Y-%m-%d')

            result = self.budget_analyzer.get_budget_performance(start, end)

            if 'error' in result:
                return result

            # Format response for easier consumption
            response = {
                'period': result['period'],
                'summary': {
                    'ffb': {
                        'budget': result['ffb']['budget'],
                        'actual': result['ffb']['actual'],
                        'variance': result['ffb']['variance']['variance_absolute'],
                        'variance_pct': result['ffb']['variance']['variance_percentage'],
                        'achievement': result['ffb']['achievement_percentage']
                    },
                    'cpo': {
                        'budget': result['cpo']['budget'],
                        'actual': result['cpo']['actual'],
                        'variance': result['cpo']['variance']['variance_absolute'],
                        'variance_pct': result['cpo']['variance']['variance_percentage'],
                        'achievement': result['cpo']['achievement_percentage']
                    },
                    'pk': {
                        'budget': result['pk']['budget'],
                        'actual': result['pk']['actual'],
                        'variance': result['pk']['variance']['variance_absolute'],
                        'variance_pct': result['pk']['variance']['variance_percentage'],
                        'achievement': result['pk']['achievement_percentage']
                    }
                },
                'overall_status': result['overall_performance']
            }

            return response

        except ValueError as e:
            return {'error': f'Invalid date format. Use YYYY-MM-DD: {e}'}
        except Exception as e:
            logger.error(f'Error in get_budget_vs_actual: {e}')
            return {'error': str(e)}

    def calculate_budget_variance(self, budget: float, actual: float) -> Dict:
        """
        Calculate budget variance and achievement percentage.

        Args:
            budget: Budgeted amount
            actual: Actual amount

        Returns:
            Dictionary with variance calculation
        """
        try:
            achievement = self.budget_analyzer.calculate_budget_achievement(budget, actual)
            variance = self.budget_analyzer.calculate_variance(budget, actual)

            return {
                'budget': budget,
                'actual': actual,
                'achievement_percentage': achievement,
                'variance': variance,
                'status': 'on_track' if 90 <= achievement <= 110 else 'under_budget' if achievement < 90 else 'over_budget'
            }
        except Exception as e:
            logger.error(f'Error calculating budget variance: {e}')
            return {'error': str(e)}

    def detect_budget_anomalies(self, threshold: float = 10.0) -> List[Dict]:
        """
        Detect significant budget variances.

        Args:
            threshold: Percentage threshold for anomaly detection

        Returns:
            List of detected anomalies
        """
        try:
            anomalies = self.variance_analyzer.detect_variance_anomalies(threshold=threshold)
            return anomalies
        except Exception as e:
            logger.error(f'Error detecting budget anomalies: {e}')
            return [{'error': str(e)}]

    def analyze_root_causes(self, start_date: str, end_date: str) -> Dict:
        """
        Analyze root causes of budget variances.

        Args:
            start_date: Start date in YYYY-MM-DD format
            end_date: End date in YYYY-MM-DD format

        Returns:
            Dictionary with root cause analysis
        """
        try:
            start = datetime.strptime(start_date, '%Y-%m-%d')
            end = datetime.strptime(end_date, '%Y-%m-%d')

            result = self.variance_analyzer.analyze_variance_root_causes(start, end)
            return result

        except ValueError as e:
            return {'error': f'Invalid date format. Use YYYY-MM-DD: {e}'}
        except Exception as e:
            logger.error(f'Error analyzing root causes: {e}')
            return {'error': str(e)}

    def get_budget_trends(self, days: int = 30) -> Dict:
        """
        Get budget performance trends.

        Args:
            days: Number of days to analyze

        Returns:
            Dictionary with trend data
        """
        try:
            result = self.budget_analyzer.get_budget_trends(days=days)
            return result
        except Exception as e:
            logger.error(f'Error getting budget trends: {e}')
            return {'error': str(e)}

    def get_variance_trends(self, days: int = 30) -> Dict:
        """
        Get variance trends over time.

        Args:
            days: Number of days to analyze

        Returns:
            Dictionary with variance trend data
        """
        try:
            result = self.variance_analyzer.get_variance_trends(days=days)
            return result
        except Exception as e:
            logger.error(f'Error getting variance trends: {e}')
            return {'error': str(e)}

    def forecast_budget(self, forecast_days: int = 30) -> Dict:
        """
        Generate budget forecasts.

        Args:
            forecast_days: Number of days to forecast

        Returns:
            Dictionary with forecast data
        """
        try:
            result = self.budget_analyzer.get_budget_forecasting(forecast_days=forecast_days)
            return result
        except Exception as e:
            logger.error(f'Error forecasting budget: {e}')
            return {'error': str(e)}

    def get_cost_efficiency(self, start_date: str, end_date: str) -> Dict:
        """
        Calculate cost efficiency metrics.

        Args:
            start_date: Start date in YYYY-MM-DD format
            end_date: End date in YYYY-MM-DD format

        Returns:
            Dictionary with cost efficiency metrics
        """
        try:
            start = datetime.strptime(start_date, '%Y-%m-%d')
            end = datetime.strptime(end_date, '%Y-%m-%d')

            result = self.budget_analyzer.get_cost_efficiency(start, end)
            return result

        except ValueError as e:
            return {'error': f'Invalid date format. Use YYYY-MM-DD: {e}'}
        except Exception as e:
            logger.error(f'Error calculating cost efficiency: {e}')
            return {'error': str(e)}

    def get_budget_alerts(self, threshold: float = 10.0) -> Dict:
        """
        Get active budget variance alerts.

        Args:
            threshold: Variance threshold for alerts

        Returns:
            Dictionary with active alerts
        """
        try:
            alerts = self.variance_analyzer.get_budget_alerts(threshold=threshold)
            return alerts
        except Exception as e:
            logger.error(f'Error getting budget alerts: {e}')
            return {'error': str(e)}

    def compare_periods(self, start_date1: str, end_date1: str, start_date2: str, end_date2: str) -> Dict:
        """
        Compare budget performance between two periods.

        Args:
            start_date1: First period start date
            end_date1: First period end date
            start_date2: Second period start date
            end_date2: Second period end date

        Returns:
            Dictionary with period comparison
        """
        try:
            start1 = datetime.strptime(start_date1, '%Y-%m-%d')
            end1 = datetime.strptime(end_date1, '%Y-%m-%d')
            start2 = datetime.strptime(start_date2, '%Y-%m-%d')
            end2 = datetime.strptime(end_date2, '%Y-%m-%d')

            period1 = self.budget_analyzer.get_budget_performance(start1, end1)
            period2 = self.budget_analyzer.get_budget_performance(start2, end2)

            if 'error' in period1 or 'error' in period2:
                return {'error': 'Error in one or both periods'}

            return {
                'period1': {
                    'start_date': start_date1,
                    'end_date': end_date1,
                    'ffb_achievement': period1['ffb']['achievement_percentage'],
                    'cpo_achievement': period1['cpo']['achievement_percentage'],
                    'pk_achievement': period1['pk']['achievement_percentage']
                },
                'period2': {
                    'start_date': start_date2,
                    'end_date': end_date2,
                    'ffb_achievement': period2['ffb']['achievement_percentage'],
                    'cpo_achievement': period2['cpo']['achievement_percentage'],
                    'pk_achievement': period2['pk']['achievement_percentage']
                },
                'comparison': {
                    'ffb_change': period2['ffb']['achievement_percentage'] - period1['ffb']['achievement_percentage'],
                    'cpo_change': period2['cpo']['achievement_percentage'] - period1['cpo']['achievement_percentage'],
                    'pk_change': period2['pk']['achievement_percentage'] - period1['pk']['achievement_percentage']
                }
            }

        except ValueError as e:
            return {'error': f'Invalid date format. Use YYYY-MM-DD: {e}'}
        except Exception as e:
            logger.error(f'Error comparing periods: {e}')
            return {'error': str(e)}

    def get_monthly_budget_summary(self, year: int, month: int) -> Dict:
        """
        Get budget summary for a specific month.

        Args:
            year: Year (e.g., 2024)
            month: Month (1-12)

        Returns:
            Dictionary with monthly budget summary
        """
        try:
            # Get first and last day of month
            if month == 12:
                start_date = datetime(year, month, 1)
                end_date = datetime(year + 1, 1, 1) - timedelta(days=1)
            else:
                start_date = datetime(year, month, 1)
                end_date = datetime(year, month + 1, 1) - timedelta(days=1)

            result = self.budget_analyzer.get_budget_performance(start_date, end_date)

            if 'error' in result:
                return result

            # Add month-specific formatting
            result['month'] = {
                'year': year,
                'month': month,
                'name': start_date.strftime('%B %Y')
            }

            return result

        except Exception as e:
            logger.error(f'Error getting monthly budget summary: {e}')
            return {'error': str(e)}

    def close(self):
        """Close all connections"""
        if self.budget_analyzer:
            self.budget_analyzer.close()
        if self.variance_analyzer:
            self.variance_analyzer.close()
